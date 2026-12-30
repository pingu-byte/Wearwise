// App.jsx - remembers the conversation and the closet, and asks the Python server
import { useEffect, useState } from "react";
import { MessageCircle, Search as SearchIcon, Shirt, SquarePen } from "lucide-react";
import * as api from "./api.js";
import Chat from "./Chat.jsx";
import Closet from "./Closet.jsx";
import Search from "./Search.jsx";

const TABS = [
  { id: "chat", label: "Chat", Icon: MessageCircle },
  { id: "search", label: "Search", Icon: SearchIcon },
  { id: "closet", label: "Closet", Icon: Shirt },
];

export default function App() {
  const [page, setPage] = useState("chat"); // "chat", "search" or "closet"
  const [chatId, setChatId] = useState(""); // empty for a new chat
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState(""); // empty when nothing is happening
  const [closet, setCloset] = useState([]);
  const [problem, setProblem] = useState(""); // shown when the closet can't be saved
  const [style, setStyle] = useState(localStorage.getItem("style") ?? "Womenswear");

  // Runs once, when the page opens
  useEffect(() => {
    api.listCloset().then(setCloset).catch((e) => setProblem(e.message));
  }, []);

  function add(...newMessages) {
    setMessages((list) => [...list, ...newMessages]);
  }

  async function send(text) {
    add({ kind: "user", text });
    setStatus("Picking your outfit. This can take half a minute…");
    try {
      const reply = await api.sendMessage(chatId, text, style);
      setChatId(reply.chat_id);
      add(...reply.answers);
    } catch (e) {
      add({ kind: "error", text: e.message });
    }
    setStatus("");
  }

  function newChat() {
    setChatId("");
    setMessages([]);
    setPage("chat");
  }

  function changeStyle(newStyle) {
    setStyle(newStyle);
    localStorage.setItem("style", newStyle); // remembered after a refresh
  }

  async function own(product) {
    try {
      setCloset(await api.addToCloset(product));
      setProblem("");
    } catch (e) {
      setProblem(e.message);
    }
  }

  async function disown(id) {
    try {
      setCloset(await api.removeFromCloset(id));
      setProblem("");
    } catch (e) {
      setProblem(e.message);
    }
  }

  return (
    <div className="app">
      <header className="top">
        <span className="brand"><span className="logo">W</span> Wearwise</span>
        <nav className="tabs">
          {TABS.map(({ id, label, Icon }) => (
            <button
              key={id}
              className={page === id ? "tab active" : "tab"}
              aria-current={page === id ? "page" : undefined}
              onClick={() => setPage(id)}
            >
              <Icon size={20} /> {label}
            </button>
          ))}
        </nav>
        <select aria-label="I usually wear" value={style} onChange={(e) => changeStyle(e.target.value)}>
          <option>Womenswear</option>
          <option>Menswear</option>
          <option>A mix of both</option>
        </select>
        <button className="icon-button" aria-label="New chat" title="New chat" onClick={newChat} disabled={status !== ""}>
          <SquarePen size={20} />
        </button>
      </header>
      {problem && <p className="problem" role="alert">{problem}</p>}

      {page === "chat" && (
        <Chat messages={messages} status={status} onSend={send} closet={closet} onOwn={own} />
      )}
      {/* Only hidden, so your search results are still there when you come back */}
      <Search hidden={page !== "search"} style={style} closet={closet} onAdd={own} />
      {page === "closet" && (
        <Closet closet={closet} onRemove={disown} onFindMore={() => setPage("search")} />
      )}

      <footer className="footer">© 2026 Hannah Kim. All rights reserved.</footer>
    </div>
  );
}
