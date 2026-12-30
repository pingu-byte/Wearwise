# shared.py - things that the other ml files all use. You never run this file yourself.
import csv
import os
from pathlib import Path

import certifi

os.environ.setdefault("SSL_CERT_FILE", certifi.where())  # lets Python download safely on a Mac

import open_clip
import torch
from PIL import Image, ImageOps
from torch import nn

ML = Path(__file__).resolve().parent
DATA = ML / "data"
MODELS = ML / "models"
CLOTHES_CSV = DATA / "clothes.csv"
PAIRS_CSV = DATA / "pairs.csv"
CLOTHES_MODEL = MODELS / "clothes.pt"
PAIRS_MODEL = MODELS / "pairs.pt"

TYPES = ["shirts", "t-shirts", "pants", "shorts"]
TOPS = ["shirts", "t-shirts"]
STYLES = ["casual", "formal", "sporty"]
COLORS = ["black", "white", "gray", "navy", "blue", "denim", "beige", "brown", "olive",
          "green", "red", "burgundy", "pink", "purple", "orange", "yellow", "teal"]

# This closet is never used for learning until the test is over, so the test is honest.
TEST_OWNER = "hannah"

# FashionCLIP already knows a lot about clothes. We train small models on top of it.
FASHION_CLIP = "hf-hub:Marqo/marqo-fashionCLIP"
SIZE = 512  # FashionCLIP turns every photo into 512 numbers


def load_clothes():
    """Reads clothes.csv. Each row has photo, owner, type, color and style."""
    with open(CLOTHES_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["style"] = row["style"].split(";")  # "casual;formal" becomes a list
        if row["type"] not in TYPES or row["color"] not in COLORS or not set(row["style"]) <= set(STYLES):
            raise SystemExit(f"clothes.csv has a word that shared.py doesn't know, in this row: {row}")
    return rows


# ---------- Photos to numbers ----------
def open_photo(path):
    """Opens a photo and adds white edges to make it square, so clothes aren't cut off."""
    photo = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    side = max(photo.size)
    square = Image.new("RGB", (side, side), "white")
    square.paste(photo, ((side - photo.width) // 2, (side - photo.height) // 2))
    return square


def photos_to_numbers(paths):
    """Returns one row of 512 numbers for each photo."""
    device = "mps" if torch.backends.mps.is_available() else "cpu"  # mps = the Mac's graphics chip
    model, _, prepare = open_clip.create_model_and_transforms(FASHION_CLIP)
    model = model.to(device).eval()
    rows = []
    with torch.no_grad():
        for start in range(0, len(paths), 16):
            batch = torch.stack([prepare(open_photo(p)) for p in paths[start:start + 16]])
            rows.append(model.encode_image(batch.to(device), normalize=True).cpu())
            print(f"  read {min(start + 16, len(paths))} of {len(paths)} photos")
    return torch.cat(rows)


def clothes_to_numbers(clothes):
    """The same, for clothes.csv. Remembers the numbers, so only new photos take time."""
    saved_file = DATA / "numbers.pt"
    saved = torch.load(saved_file) if saved_file.exists() else {}
    keys = [f"{c['photo']} {(DATA / c['photo']).stat().st_mtime_ns}" for c in clothes]
    new = [i for i, key in enumerate(keys) if key not in saved]
    if new:
        for i, row in zip(new, photos_to_numbers([DATA / clothes[i]["photo"] for i in new])):
            saved[keys[i]] = row.clone()
        torch.save(saved, saved_file)
    return torch.stack([saved[key] for key in keys])


# ---------- The two models ----------
class ClothesModel(nn.Module):
    """Looks at one piece of clothing and guesses its type, color and style."""

    def __init__(self):
        super().__init__()
        self.body = nn.Sequential(nn.BatchNorm1d(SIZE), nn.Dropout(0.5))
        self.type_guess = nn.Linear(SIZE, len(TYPES))
        self.color_guess = nn.Linear(SIZE, len(COLORS))
        self.style_guess = nn.Linear(SIZE, len(STYLES))

    def forward(self, x):
        x = self.body(x)
        return self.type_guess(x), self.color_guess(x), self.style_guess(x)


class PairModel(nn.Module):
    """Puts tops and bottoms on the same map. Pieces that go together land close to each other."""

    def __init__(self):
        super().__init__()
        self.top = self.make_side()
        self.bottom = self.make_side()
        self.scale = nn.Parameter(torch.tensor(5.0))
        self.shift = nn.Parameter(torch.tensor(0.0))

    def make_side(self):
        return nn.Sequential(
            nn.BatchNorm1d(SIZE), nn.Dropout(0.3), nn.Linear(SIZE, 128),
            nn.ReLU(), nn.Dropout(0.3), nn.Linear(128, 32),
        )

    def forward(self, tops, bottoms):
        closeness = nn.functional.cosine_similarity(self.top(tops), self.bottom(bottoms))
        return closeness * self.scale + self.shift  # above 0 means "goes together"
