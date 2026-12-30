// categories.js - guesses what kind of clothing something is from its name.
// The first line that matches wins, so "dress shirt" is a top and not a dress.
const WORDS = {
  Bottoms: "pant trouser jean shorts skirt chino legging sweatpant jogger slack",
  Shoes: "shoe boot sneaker loafer heel sandal flat pump trainer mule",
  Layers: "jacket coat blazer cardigan sweater hoodie sweatshirt vest parka trench fleece puffer suit",
  Tops: "shirt tshirt tee top blouse polo tank turtleneck camisole bodysuit",
  Accessories: "bag belt hat cap beanie scarf tie glove sock watch sunglasses tote tights necklace",
  Dresses: "dress gown jumpsuit romper sundress",
};

export const CATEGORIES = ["All", "Tops", "Bottoms", "Dresses", "Layers", "Shoes", "Accessories"];

export function categoryOf(name) {
  // "Women's Wool-Blend Pants" becomes ["women's", "wool", "blend", "pants"]
  const words = name.toLowerCase().split(/[^a-z']+/);
  for (const [category, list] of Object.entries(WORDS)) {
    const known = list.split(" ");
    if (words.some((word) => known.includes(word) || known.includes(word.replace(/s$/, "")))) {
      return category;
    }
  }
  return "Other"; // only shown under "All"
}

export function filterClothes(clothes, category) {
  if (category === "All") return clothes;
  return clothes.filter((item) => categoryOf(item.name) === category);
}
