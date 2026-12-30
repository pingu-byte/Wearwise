// Chat.jsx - draws the conversation and the box you type in
import { useEffect, useRef, useState } from "react";
import { ArrowUp, Plus, Sparkles } from "lucide-react";
import ProductCard from "./ProductCard.jsx";

const EXAMPLES = [
  "Can you recommend me a formal outfit for tomorrow in New York? I have a job interview.",
  "What should I wear to a casual dinner in Toronto this Friday?",
  "I need a warm outfit for walking around Chicago today.",
];

export default function Chat({ messages, status, onSend, closet, onOwn }) {
  const bottom = useRef(null);

  // Scroll down whenever something new appears
  useEffect(() => {
    bottom.current?.scrollIntoView();
  }, [messages, status]);

  // Nothing said yet: show the welcome screen
  if (messages.length === 0) {
    return (
      <main className="welcome">
        <span className="eyebrow"><Sparkles size={16} /> Your stylist</span>
        <h1>What are you dressing for?</h1>
        <MessageBox busy={false} onSend={onSend} />
        {EXAMPLES.map((text) => (
          <button key={text} className="example" onClick={() => onSend(text)}>
            {text}
          </button>
        ))}
      </main>
    );
  }

  return (
    <>
      <main className="scroll">
        <div className="conversation">
          {messages.map((message, i) =>
            message.kind === "outfit" ? (
              <Outfit key={i} outfit={message.outfit} closet={closet} onOwn={onOwn} />
            ) : (
              <p key={i} className={message.kind}>{message.text}</p>
            ),
          )}
          <p className="status" role="status">
            {status && <span className="dots"><i /><i /><i /></span>}
            {status}
          </p>
          <div ref={bottom} />
        </div>
      </main>
      <footer className="dock">
        <MessageBox busy={status !== ""} onSend={onSend} />
      </footer>
    </>
  );
}

// The outfit card: a title, the weather, the clothes and the reason
function Outfit({ outfit, closet, onOwn }) {
  return (
    <section className="outfit">
      <h2>{outfit.title}</h2>
      <p className="muted">{outfit.weather}</p>
      <div className="grid">
        {outfit.pieces.map((piece, i) => {
          const owned = closet.some((item) => item.image === piece.image);
          return (
            <ProductCard key={i} product={piece} owned={owned}>
              {!owned && (
                <button className="card-button" onClick={() => onOwn(piece)}>
                  <Plus size={16} /> I own this
                </button>
              )}
            </ProductCard>
          );
        })}
      </div>
      <p>{outfit.why}</p>
    </section>
  );
}

function MessageBox({ busy, onSend }) {
  const [text, setText] = useState("");

  function submit(event) {
    event.preventDefault(); // stops the browser from reloading the page
    if (busy || !text.trim()) return;
    onSend(text.trim());
    setText("");
  }

  function onKeyDown(event) {
    // Enter sends, Shift+Enter starts a new line.
    // isComposing is true while you are still building a Korean letter.
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      submit(event);
    }
  }

  return (
    <form className="message-box" onSubmit={submit}>
      <textarea
        rows={1}
        autoFocus
        aria-label="Message"
        placeholder="Where and when?"
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={onKeyDown}
      />
      <button className="send-button" aria-label="Send" disabled={busy || !text.trim()}>
        <ArrowUp size={20} />
      </button>
    </form>
  );
}
