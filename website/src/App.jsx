// App.jsx - remembers the conversation and asks the Python server for answers
import { useState } from "react";
import Chat from "./Chat.jsx";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [status, setStatus] = useState(""); // empty when nothing is happening

  function add(role, text) {
    setMessages((list) => [...list, { role, text }]);
  }

  async function send(text) {
    add("user", text);
    setStatus("Checking the weather…");
    try {
      add("stylist", await askServer(text));
    } catch {
      add("stylist", "I can't reach the Python server. Is it running in the other terminal?");
    }
    setStatus("");
  }

  return (
    <div className="app">
      <header className="brand">Wearwise</header>
      <Chat messages={messages} status={status} onSend={send} />
    </div>
  );
}

// Sends your message to backend/server.py and gives back its answer
async function askServer(text) {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) throw new Error(`The server answered ${response.status}`);
  const data = await response.json();
  return data.text;
}