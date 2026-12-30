// Closet.jsx - the clothes you own, with a search box and categories
import { useState } from "react";
import { Plus, Search as SearchIcon, Trash2 } from "lucide-react";
import { filterClothes } from "./categories.js";
import Pills from "./Pills.jsx";
import ProductCard from "./ProductCard.jsx";

export default function Closet({ closet, onRemove, onFindMore }) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All");

  const shown = filterClothes(closet, category).filter((item) =>
    `${item.name} ${item.store}`.toLowerCase().includes(query.trim().toLowerCase()),
  );

  // Nothing saved yet
  if (closet.length === 0) {
    return (
      <main className="scroll">
        <div className="page empty">
          <h1>Your closet is empty</h1>
          <p className="muted">Add clothes you own and the stylist will use them first.</p>
          <button className="main-button" onClick={onFindMore}>Find your clothes</button>
        </div>
      </main>
    );
  }

  return (
    <main className="scroll">
      <div className="page">
        <header className="page-title">
          <h1>My closet</h1>
        </header>
        <div className="search-bar">
          <SearchIcon size={18} />
          <input
            type="search"
            aria-label="Search your closet"
            placeholder="Search your closet…"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <Pills chosen={category} onChoose={setCategory} />
        <p className="muted">{shown.length} {shown.length === 1 ? "item" : "items"}</p>

        <div className="grid">
          {shown.map((item) => (
            <ProductCard key={item.id} product={item}>
              <button className="card-button" onClick={() => onRemove(item.id)}>
                <Trash2 size={16} /> Remove
              </button>
            </ProductCard>
          ))}
        </div>
      </div>
      <button className="round-button" aria-label="Add clothes" onClick={onFindMore}>
        <Plus size={28} />
      </button>
    </main>
  );
}
