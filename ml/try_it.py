# try_it.py - try your trained models on any photos.
# One piece:         python ml/try_it.py shirt.jpg
# A top and bottoms: python ml/try_it.py shirt.jpg jeans.jpg shorts.jpg
import sys

import torch

from shared import (CLOTHES_MODEL, COLORS, PAIRS_MODEL, STYLES, TYPES,
                    ClothesModel, PairModel, photos_to_numbers)


def load(model, path):
    if not path.exists():
        raise SystemExit(f"{path.name} isn't there yet. Run the training files first.")
    model.load_state_dict(torch.load(path))
    return model.eval()


def main():
    photos = sys.argv[1:]
    if not photos:
        raise SystemExit("Add a photo, like this:  python ml/try_it.py shirt.jpg")
    x = photos_to_numbers(photos)

    with torch.no_grad():
        types, colors, styles = load(ClothesModel(), CLOTHES_MODEL)(x)
        print()
        for i, photo in enumerate(photos):
            print(f"{photo}: {COLORS[colors[i].argmax()]} {TYPES[types[i].argmax()]}, "
                  f"{STYLES[styles[i].argmax()]}")

        if len(photos) > 1:  # the first photo is the top, the rest are bottoms
            tops = x[:1].expand(len(photos) - 1, -1)
            scores = torch.sigmoid(load(PairModel(), PAIRS_MODEL)(tops, x[1:]))
            print(f"\nBest match for {photos[0]}:")
            for i in scores.argsort(descending=True):
                print(f"  {scores[i]:.0%}  {photos[i + 1]}")


if __name__ == "__main__":
    main()
