// Search.jsx - find clothes in online stores and add the ones you own
import { useState } from "react";
import { Check, Plus, Search as SearchIcon, Sparkles } from "lucide-react";
import { searchClothes } from "./api.js";
import { filterClothes } from "./categories.js";
import Pills from "./Pills.jsx";
import ProductCard from "./ProductCard.jsx";

const IDEAS = ["White Oxford shirt", "Navy blazer", "Black straight jeans", "Leather loafers"];

// "white shirt" becomes "women's white shirt", unless you already typed men's or women's
function withStyle(text, style) {
  if (/\b(women|woman|men|man|ladies|girl|boy|kid|unisex)('?s)?\b/i.test(text)) return text;
  if (style === "Womenswear") return `women's ${text}`;
  if (style === "Menswear") return `men's ${text}`;
  return text; // "A mix of both"
}

export default function Search({ hidden, style, closet, onAdd }) {
  const [query, setQuery] = useState("");
  const [country, setCountry] = useState("US");
  const [results, setResults] = useState([]);
  const [category, setCategory] = useState("All");
  const [searching, setSearching] = useState(false);
  const [note, setNote] = useState("");

  async function search(text) {
    if (!text.trim() || searching) return;
    setQuery(text);
    setSearching(true);
    setNote("Searching stores…");
    try {
      const found = await searchClothes(withStyle(text.trim(), style), country);
      setResults(found);
      setCategory("All");
      setNote(found.length ? "" : "Nothing found. Try adding the brand or the color.");
    } catch (e) {
      setNote(e.message);
    }
    setSearching(false);
  }

  function onSubmit(event) {
    event.preventDefault(); // stops the browser from reloading the page
    search(query);
  }

  const shown = filterClothes(results, category);

  return (
    <main className="scroll" hidden={hidden}>
      <div className="page">
        <header className="page-title">
          <span className="eyebrow"><Sparkles size={16} /> Search stores</span>
          <h1>Find your clothes</h1>
          <p className="muted">Search for pieces you own and add them. No photos needed.</p>
        </header>

        <form className="search-bar" onSubmit={onSubmit}>
          <SearchIcon size={18} />
          <input
            type="search"
            aria-label="Search clothes"
            placeholder="Brand, color, type…"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
          <select aria-label="Stores in" value={country} onChange={(e) => setCountry(e.target.value)}>
            <option value="US">US</option>
            <option value="CA">Canada</option>
          </select>
          <button className="main-button" disabled={searching || !query.trim()}>Search</button>
        </form>

        {/* Before the first search: a few ideas to tap */}
        {results.length === 0 && !searching && (
          <div className="pills">
            {IDEAS.map((idea) => (
              <button key={idea} className="pill" onClick={() => search(idea)}>{idea}</button>
            ))}
          </div>
        )}

        {results.length > 0 && <Pills chosen={category} onChoose={setCategory} />}
        <p className="muted" role="status">
          {note || (results.length > 0 && `${shown.length} of ${results.length} results`)}
        </p>

        <div className={searching ? "grid faded" : "grid"}>
          {shown.map((product) => {
            const added = closet.some((item) => item.image === product.image);
            return (
              <ProductCard key={product.image} product={product} owned={added}>
                <button className="card-button" disabled={added} onClick={() => onAdd(product)}>
                  {added ? <Check size={16} /> : <Plus size={16} />}
                  {added ? "Added" : "Add to closet"}
                </button>
              </ProductCard>
            );
          })}
        </div>
      </div>
    </main>
  );
}
