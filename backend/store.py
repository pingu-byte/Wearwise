# store.py - searches real clothes in online stores (Google Shopping, through SerpApi)
import os

import requests

SEARCH_URL = "https://serpapi.com/search.json"


def search_products(query, country="US", limit=8):
    """Returns a list of clothes, each with name, store, price, image and link."""
    key = os.getenv("SERPAPI_KEY")
    if not key:
        raise RuntimeError("The clothes search needs SERPAPI_KEY in backend/.env.")

    try:
        resp = requests.get(
            SEARCH_URL,
            params={
                "engine": "google_shopping",
                "q": query,
                "gl": country.lower(),
                "hl": "en",
                "api_key": key,
            },
            timeout=30,
        )
    except requests.RequestException:  # don't show the details, they contain your key
        raise RuntimeError("The clothes search didn't answer. Please try again.") from None
    if resp.status_code == 401:
        raise RuntimeError("SerpApi didn't accept the SERPAPI_KEY in backend/.env.")
    if resp.status_code == 429:
        raise RuntimeError("You've used up your SerpApi searches for now.")
    if resp.status_code != 200:
        raise RuntimeError(f"The clothes search failed (error {resp.status_code}).")

    products = []
    for result in resp.json().get("shopping_results", []):
        image = result.get("thumbnail") or result.get("serpapi_thumbnail")
        if not image or not result.get("title"):
            continue  # an outfit needs a picture
        products.append({
            "name": result["title"],
            "store": result.get("source", ""),
            "price": result.get("price", ""),
            "image": image,
            "link": result.get("product_link", ""),
        })
        if len(products) == limit:
            break
    return products
