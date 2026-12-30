# train_clothes.py - teaches a model to see the type, color and style of clothes.
# Run it with:  python ml/train_clothes.py
import torch
from torch import nn

from shared import (CLOTHES_MODEL, COLORS, MODELS, STYLES, TEST_OWNER, TYPES,
                    ClothesModel, clothes_to_numbers, load_clothes)

ROUNDS = 200  # how many times the model sees all the photos


def train(x, types, colors, styles):
    torch.manual_seed(0)  # the same result every time you run it
    model = ClothesModel()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.1)
    pick_one = nn.CrossEntropyLoss(label_smoothing=0.05)  # one right answer: type and color
    pick_many = nn.BCEWithLogitsLoss()                    # maybe more than one: style

    for _ in range(ROUNDS):
        type_guess, color_guess, style_guess = model(x)
        # the loss is how wrong the guesses are: lower is better
        loss = (pick_one(type_guess, types) + pick_one(color_guess, colors)
                + 2 * pick_many(style_guess, styles))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return model.eval()


def main():
    clothes = load_clothes()
    x = clothes_to_numbers(clothes)
    types = torch.tensor([TYPES.index(c["type"]) for c in clothes])
    colors = torch.tensor([COLORS.index(c["color"]) for c in clothes])
    styles = torch.tensor([[float(s in c["style"]) for s in STYLES] for c in clothes])

    # 1. Learn from everyone else's clothes, then test on a closet the model has never seen
    test = torch.tensor([c["owner"] == TEST_OWNER for c in clothes])
    model = train(x[~test], types[~test], colors[~test], styles[~test])
    with torch.no_grad():
        type_guess, color_guess, style_guess = model(x[test])
    type_ok = type_guess.argmax(1) == types[test]
    color_ok = color_guess.argmax(1) == colors[test]
    # the style is right if the model's favorite style is one of the real ones
    style_ok = styles[test].gather(1, style_guess.argmax(1, keepdim=True))[:, 0] == 1

    print(f"\nTest on {int(test.sum())} clothes the model has never seen:")
    for name, ok in [("type", type_ok), ("color", color_ok), ("style", style_ok)]:
        print(f"  {name:5}  {ok.float().mean():.0%} right")

    # 2. The test is done, so the model we keep can learn from every photo
    model = train(x, types, colors, styles)
    MODELS.mkdir(exist_ok=True)
    torch.save(model.state_dict(), CLOTHES_MODEL)
    print(f"\nSaved {CLOTHES_MODEL}")


if __name__ == "__main__":
    main()
