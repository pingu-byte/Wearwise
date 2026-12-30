// Pills.jsx - the row of round category buttons, used on the search and closet pages
import { CATEGORIES } from "./categories.js";

export default function Pills({ chosen, onChoose }) {
  return (
    <div className="pills" role="group" aria-label="Category">
      {CATEGORIES.map((category) => (
        <button
          key={category}
          className={category === chosen ? "pill active" : "pill"}
          aria-pressed={category === chosen}
          onClick={() => onChoose(category)}
        >
          {category}
        </button>
      ))}
    </div>
  );
}
