# server.py - the web addresses that the website and the phone app talk to.
# On your Mac:  python -m uvicorn server:app --reload
# Online, the Dockerfile starts it. Then it also shows the website and asks for a password.
import base64
import os
import secrets
from pathlib import Path
from uuid import uuid4

import anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import closet
import stylist
from store import search_products

load_dotenv()  # reads your keys from backend/.env
app = FastAPI(title="Wearwise")

PASSWORD = os.getenv("SITE_PASSWORD", "")
if os.getenv("ONLINE") and not PASSWORD:
    raise RuntimeError("Add SITE_PASSWORD in your host's variables, so strangers can't spend your credit.")

chats = {}  # open chats, by id. They are forgotten when the server restarts.


class ChatMessage(BaseModel):
    chat_id: str = ""  # empty for a new chat
    text: str
    style: str = "Womenswear"


class Product(BaseModel):
    name: str
    store: str = ""
    price: str = ""
    image: str
    link: str = ""


# ---------- Password ----------
@app.middleware("http")
async def check_password(request: Request, call_next):
    """The browser asks for the password once, then sends it with every request."""
    if PASSWORD and not knows_password(request.headers.get("Authorization", "")):
        return Response("Wrong password.", 401, {"WWW-Authenticate": 'Basic realm="Wearwise", charset="UTF-8"'})
    return await call_next(request)


def knows_password(header):
    try:
        kind, code = header.split(" ", 1)
        _, typed = base64.b64decode(code).decode().split(":", 1)  # the user name can be anything
    except ValueError:  # nothing typed yet, or not a real password header
        return False
    return kind.lower() == "basic" and secrets.compare_digest(typed.encode(), PASSWORD.encode())


# ---------- Chat ----------
@app.post("/api/chat")
def chat(message: ChatMessage):
    chat_id = message.chat_id or uuid4().hex
    memory = chats.setdefault(chat_id, {"history": [], "products": {}})
    steps_before = len(memory["history"])
    try:
        answers = stylist.reply(memory["history"], memory["products"], message.text, message.style)
    except Exception as e:
        print(f"Stylist error: {e!r}")
        del memory["history"][steps_before:]  # forget the half-finished answer
        answers = [{"kind": "error", "text": friendly_error(e)}]
    return {"chat_id": chat_id, "answers": answers}


def friendly_error(e):
    if isinstance(e, anthropic.AuthenticationError) or "authentication" in str(e).lower():
        return "Claude needs a working ANTHROPIC_API_KEY in backend/.env. Add it, then restart the server."
    if isinstance(e, anthropic.RateLimitError):
        return "Too many requests right now. Wait a minute and try again."
    if isinstance(e, anthropic.APIStatusError):
        return f"Claude returned an error: {e.message}"
    if isinstance(e, anthropic.APIConnectionError):
        return "Couldn't reach Claude. Check your internet connection."
    return str(e)


# ---------- Clothes search and closet ----------
@app.get("/api/search")
def search(q: str, country: str = "US"):
    try:
        return search_products(q, country, limit=12)
    except RuntimeError as e:  # a message we wrote ourselves in store.py
        raise HTTPException(502, str(e))


@app.get("/api/closet")
def get_closet():
    return closet.list_items()


@app.post("/api/closet")
def add_to_closet(product: Product):
    closet.add_item(product.model_dump())
    return closet.list_items()


@app.delete("/api/closet/{item_id}")
def remove_from_closet(item_id: int):
    closet.remove_item(item_id)
    return closet.list_items()


# ---------- The website ----------
# Only online: there the finished website sits in website/dist. On your Mac, npm run dev shows it.
WEBSITE = Path(__file__).resolve().parent.parent / "website" / "dist"
if os.getenv("ONLINE"):
    app.mount("/", StaticFiles(directory=WEBSITE, html=True))
