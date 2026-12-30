# server.py - the web address that the page (and later the phone app) talks to.
# Run it with:  uvicorn server:app --reload
import re

import requests
from fastapi import FastAPI
from pydantic import BaseModel

from weather import get_forecast

app = FastAPI(title="Wearwise")


class ChatMessage(BaseModel):
    text: str


@app.post("/api/chat")
def chat(message: ChatMessage):
    try:
        return {"text": answer(message.text)}
    except ValueError as e:  # a message we wrote ourselves, such as "I couldn't find..."
        return {"text": str(e)}
    except requests.RequestException as e:
        print(f"Weather error: {e}")
        return {"text": "The weather service didn't answer. Please try again in a minute."}


def answer(text):
    """Only knows the weather for now. In step 4 Claude takes over this job."""
    # Looks for a city with capital letters after "in", "around" or "to"
    match = re.search(r"\b(?:in|around|to) ((?:[A-Z][\w.'-]*\s?)+)", text)
    if not match:
        return "Which city? Try something like: a formal outfit for tomorrow in New York."

    forecast = get_forecast(match.group(1).strip(" .?!,"))
    day = pick_day(text.lower(), forecast["days"])
    unit = forecast["unit"]
    return (
        f"{forecast['place']} on {day['weekday']}: {day['sky']}, "
        f"feels like {day['feels_low']}{unit} to {day['feels_high']}{unit}, "
        f"{day['rain_chance']}% chance of rain or snow. "
        "I can check the weather now, and I learn to pick outfits in step 4."
    )


def pick_day(text, days):
    if "tomorrow" in text:
        return days[1]
    for day in days:
        if day["weekday"].lower() in text:
            return day
    return days[0]  # no day mentioned, so today