# make_pairs.py - writes down which tops and bottoms go together, as examples to learn from.
# Run it with:  python ml/make_pairs.py
import csv

from shared import PAIRS_CSV, TOPS, load_clothes

# Colors that go together. Change this list to your own taste, then run this file again.
# Each match counts both ways, so you only need to write it once.
MATCHES = {
    "black": "black white gray beige red burgundy pink denim blue green olive yellow orange purple teal",
    "white": "navy gray blue denim beige brown olive green red burgundy pink purple orange yellow teal",
    "gray": "navy blue denim pink burgundy purple red teal",
    "navy": "beige brown pink burgundy red olive blue",
    "beige": "blue denim brown olive green burgundy teal",
    "denim": "red burgundy pink navy brown green yellow orange olive",
    "brown": "blue olive",
    "olive": "orange yellow",
}
GOOD = {frozenset([a, b]) for a, others in MATCHES.items() for b in others.split()}


def goes_together(top, bottom):
    same_style = set(top["style"]) & set(bottom["style"])
    good_colors = frozenset([top["color"], bottom["color"]]) in GOOD
    return bool(same_style and good_colors)


def main():
    clothes = load_clothes()
    tops = [c for c in clothes if c["type"] in TOPS]
    bottoms = [c for c in clothes if c["type"] not in TOPS]

    pairs = [(t["photo"], b["photo"], int(goes_together(t, b))) for t in tops for b in bottoms]
    with open(PAIRS_CSV, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["top", "bottom", "good"])
        writer.writerows(pairs)

    good = sum(pair[2] for pair in pairs)
    print(f"{len(tops)} tops x {len(bottoms)} bottoms = {len(pairs)} pairs")
    print(f"{good} go together, {len(pairs) - good} don't")
    print(f"Saved {PAIRS_CSV}")


if __name__ == "__main__":
    main()
