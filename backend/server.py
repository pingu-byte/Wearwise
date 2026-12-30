# server.py - the web addresses that the website and the phone app talk to.
# Run it with:  uvicorn server:app --reload
from uuid import uuid4

import anthropic
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import closet
import stylist
from store import search_products

load_dotenv()  # reads your keys from backend/.env
app = FastAPI(title="Wearwise")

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
