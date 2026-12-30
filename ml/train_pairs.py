# train_pairs.py - teaches a model which tops and bottoms go together, just from the photos.
# Run make_pairs.py first. Then run this with:  python ml/train_pairs.py
import csv

import torch
from torch import nn

from shared import (MODELS, PAIRS_CSV, PAIRS_MODEL, TEST_OWNER,
                    PairModel, clothes_to_numbers, load_clothes)

ROUNDS = 8  # how many times the model sees all the pairs


def train(x, pairs):
    """pairs has three columns: the top's row number, the bottom's row number, and good (1 or 0)."""
    torch.manual_seed(0)
    model = PairModel()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    # Good pairs (1) are pulled together and bad pairs (0) are pushed apart
    how_wrong = nn.BCEWithLogitsLoss()

    for round_number in range(1, ROUNDS + 1):
        total = 0
        batches = torch.randperm(len(pairs)).split(64)  # mixed up, 64 pairs at a time
        for batch in batches:
            if len(batch) < 2:
                continue  # the model can't learn from one pair on its own
            top, bottom, good = pairs[batch].T
            loss = how_wrong(model(x[top], x[bottom]), good.float())
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item()
        print(f"  round {round_number} of {ROUNDS}, loss {total / len(batches):.3f}")
    return model.eval()


def ranking_score(scores, good):
    """Pick one good and one bad pair: how often does the good one score higher? 50% is guessing."""
    good_scores, bad_scores = scores[good == 1], scores[good == 0]
    return (good_scores[:, None] > bad_scores[None, :]).float().mean()


def main():
    if not PAIRS_CSV.exists():
        raise SystemExit("There is no pairs.csv yet. Run this first:  python ml/make_pairs.py")
    clothes = load_clothes()
    x = clothes_to_numbers(clothes)
    row_of = {c["photo"]: i for i, c in enumerate(clothes)}
    with open(PAIRS_CSV, newline="") as f:
        pairs = torch.tensor([[row_of[p["top"]], row_of[p["bottom"]], int(p["good"])]
                              for p in csv.DictReader(f)])

    # 1. Learn from pairs without any test clothes, then test on pairs of only test clothes
    is_test = torch.tensor([c["owner"] == TEST_OWNER for c in clothes])
    top_test, bottom_test = is_test[pairs[:, 0]], is_test[pairs[:, 1]]
    learn, test = pairs[~top_test & ~bottom_test], pairs[top_test & bottom_test]
    print(f"Learning from {len(learn)} pairs")
    model = train(x, learn)

    with torch.no_grad():
        scores = model(x[test[:, 0]], x[test[:, 1]])
    good = test[:, 2]
    right = ((scores > 0) == (good == 1)).float().mean()
    always_same = max(good.float().mean(), 1 - good.float().mean())
    print(f"\nTest on {len(test)} pairs of clothes the model has never seen:")
    print(f"  {right:.0%} right (always giving the same answer would get {always_same:.0%})")
    print(f"  {ranking_score(scores, good):.0%} of the time a good pair beats a bad one (guessing gets 50%)")

    # 2. The test is done, so the model we keep can learn from every pair
    print(f"\nLearning from all {len(pairs)} pairs")
    model = train(x, pairs)
    MODELS.mkdir(exist_ok=True)
    torch.save(model.state_dict(), PAIRS_MODEL)
    print(f"\nSaved {PAIRS_MODEL}")


if __name__ == "__main__":
    main()
