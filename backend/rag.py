# rag.py - finds the right clothes for Claude. This is the "retrieval" in RAG:
#   1. FashionCLIP turns every piece in your closet into 512 numbers.
#   2. FAISS keeps those numbers and finds the closest ones to what Claude asks for.
#   3. Claude picks the outfit from what was found (that part is in stylist.py).
# It also uses your trained pair model to rank which tops and bottoms go together.
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from threading import RLock

os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")  # lets torch and FAISS run together on a Mac

BACKEND = Path(__file__).resolve().parent
sys.path.append(str(BACKEND.parent / "ml"))  # so we can use ml/shared.py

import numpy as np
import requests
import torch  # keep torch above faiss
import faiss
import open_clip

import closet
from shared import FASHION_CLIP, PAIRS_MODEL, SIZE, PairModel, open_photo

faiss.omp_set_num_threads(1)
INDEX_FILE = BACKEND / "data" / "closet.faiss"

lock = RLock()  # the models and the index answer one question at a time
loaded = {}     # FashionCLIP and the pair model, after their first use
photo_numbers = {}  # numbers of photos we've already seen, by link


# ---------- FashionCLIP: photos and words to numbers ----------
def fashion_clip():
    if "clip" not in loaded:
        print("Loading FashionCLIP...")
        device = "mps" if torch.backends.mps.is_available() else "cpu"
        model, _, prepare = open_clip.create_model_and_transforms(FASHION_CLIP)
        loaded["clip"] = model.to(device).eval(), prepare, open_clip.get_tokenizer(FASHION_CLIP), device
    return loaded["clip"]


def words_to_numbers(texts):
    with lock, torch.no_grad():
        model, _, tokenizer, device = fashion_clip()
        return model.encode_text(tokenizer(texts).to(device), normalize=True).cpu()


def download(link):
    try:
        resp = requests.get(link, timeout=10)
        resp.raise_for_status()
        return open_photo(BytesIO(resp.content))
    except Exception as e:  # one broken photo shouldn't stop the rest
        print(f"Couldn't open a photo: {type(e).__name__}")
        return None


def photos_to_numbers(links):
    """Returns {link: 512 numbers}. Photos that can't be opened are left out."""
    new = [link for link in dict.fromkeys(links) if link not in photo_numbers]
    with ThreadPoolExecutor(max_workers=8) as pool:
        photos = {link: photo for link, photo in zip(new, pool.map(download, new)) if photo}
    if photos:
        with lock, torch.no_grad():
            model, prepare, _, device = fashion_clip()
            batch = torch.stack([prepare(photo) for photo in photos.values()]).to(device)
            photo_numbers.update(zip(photos, model.encode_image(batch, normalize=True).cpu()))
    return {link: photo_numbers[link] for link in links if link in photo_numbers}


# ---------- FAISS: search the closet ----------
def load_index():
    if INDEX_FILE.exists():
        return faiss.read_index(str(INDEX_FILE))
    return faiss.IndexIDMap2(faiss.IndexFlatIP(SIZE))  # IP = a higher score is a closer match


def update_index(items):
    """Makes the index match the closet: adds new pieces and takes out removed ones."""
    index = load_index()
    in_index = set(faiss.vector_to_array(index.id_map).tolist())
    in_closet = {item["id"] for item in items}

    removed = in_index - in_closet
    if removed:
        index.remove_ids(np.array(list(removed), dtype="int64"))

    new = [item for item in items if item["id"] not in in_index]
    for start in range(0, len(new), 16):
        batch = new[start:start + 16]
        names = words_to_numbers([item["name"] for item in batch])
        photos = photos_to_numbers([item["image"] for item in batch])
        # Add the name and the photo together, so a search looks at both.
        # A piece without a working photo is found by its name alone.
        no_photo = torch.zeros(SIZE)
        both = torch.stack([name + photos.get(item["image"], no_photo) for item, name in zip(batch, names)])
        index.add_with_ids(both.numpy(), np.array([item["id"] for item in batch], dtype="int64"))

    if removed or new:
        INDEX_FILE.parent.mkdir(exist_ok=True)
        faiss.write_index(index, str(INDEX_FILE))
    return index


def search_closet(query, limit=6):
    """Returns the closet pieces that fit the words best, best first."""
    with lock:
        items = {item["id"]: item for item in closet.list_items()}
        if not items:
            return []
        index = update_index(list(items.values()))
        _, ids = index.search(words_to_numbers([query]).numpy(), min(limit, index.ntotal))
    return [items[i] for i in ids[0].tolist() if i in items]


# ---------- Your pair model: which tops and bottoms go together ----------
def rank_pairs(tops, bottoms, limit=8):
    """tops and bottoms are clothes by ref. Returns the best pairs, best first."""
    if not PAIRS_MODEL.exists():
        raise RuntimeError("The pair model isn't trained yet. Choose by color and style instead.")
    numbers = photos_to_numbers([c["image"] for c in [*tops.values(), *bottoms.values()]])
    pairs = [(t, b) for t in tops for b in bottoms
             if tops[t]["image"] in numbers and bottoms[b]["image"] in numbers]
    if not pairs:
        raise RuntimeError("Those photos couldn't be opened. Choose by color and style instead.")

    with lock, torch.no_grad():
        if "pairs" not in loaded:
            model = PairModel()
            model.load_state_dict(torch.load(PAIRS_MODEL, map_location="cpu"))
            loaded["pairs"] = model.eval()
        scores = loaded["pairs"](torch.stack([numbers[tops[t]["image"]] for t, _ in pairs]),
                                 torch.stack([numbers[bottoms[b]["image"]] for _, b in pairs]))
    best = scores.argsort(descending=True)[:limit].tolist()
    return [{"top": pairs[i][0], "bottom": pairs[i][1]} for i in best]
