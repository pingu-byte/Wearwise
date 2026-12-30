# weather.py - the next 14 days of weather for a city in the US or Canada.
# It uses Open-Meteo, which is free and needs no key.
from datetime import date

import requests

GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def describe_code(code):
    """Turns a weather code into a word."""
    if code <= 1:
        return "clear"
    if code <= 3:
        return "cloudy"
    if code <= 48:
        return "fog"
    if code <= 57:
        return "drizzle"
    if code <= 67:
        return "rain"
    if code <= 77:
        return "snow"
    if code <= 82:
        return "rain showers"
    if code <= 86:
        return "snow showers"
    return "thunderstorm"


def find_city(city):
    """Finds where a city is. Returns the best match in the US or Canada."""
    resp = requests.get(GEO_URL, params={"name": city, "count": 20}, timeout=10)
    resp.raise_for_status()
    for place in resp.json().get("results", []):
        if place.get("country_code") in ("US", "CA"):
            return place
    raise ValueError(f"I couldn't find {city} in the US or Canada.")


def get_forecast(city):
    """The first day is always today in that city, even when you ask from Seoul."""
    place = find_city(city)
    in_us = place["country_code"] == "US"
    resp = requests.get(
        FORECAST_URL,
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "daily": "apparent_temperature_max,apparent_temperature_min,"
                     "precipitation_probability_max,weather_code",
            "temperature_unit": "fahrenheit" if in_us else "celsius",
            "timezone": "auto",
            "forecast_days": 14,
        },
        timeout=10,
    )
    resp.raise_for_status()
    daily = resp.json()["daily"]

    days = []
    for i, day in enumerate(daily["time"]):
        low = daily["apparent_temperature_min"][i]
        high = daily["apparent_temperature_max"][i]
        code = daily["weather_code"][i]
        if low is None or high is None or code is None:
            continue  # the last days are sometimes missing
        days.append({
            "date": day,
            "weekday": date.fromisoformat(day).strftime("%A"),
            "sky": describe_code(code),
            "feels_low": round(low),
            "feels_high": round(high),
            "rain_chance": daily["precipitation_probability_max"][i] or 0,
        })
    return {"place": place["name"], "unit": "°F" if in_us else "°C", "days": days}