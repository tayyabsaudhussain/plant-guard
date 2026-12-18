import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { Advice, Sources } from "../components";

const SUGGESTIONS = [
  "How do I stop late blight spreading to my other potatoes?",
  "What's the difference between early blight and target spot on tomato?",
  "Is it safe to eat tomatoes from a plant with leaf mould?",
];

export default function Chat() {
  const [sessions, setSessions] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const bottom = useRef(null);

  const loadSessions = () => api("/chat/sessions").then(setSessions).catch(() => {});
  useEffect(() => { loadSessions(); }, []);
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function open(id) {
    setSessionId(id);
    setMessages(id ? await api(`/chat/sessions/${id}`) : []);
  }

  async function ask(text) {
    const q = (text ?? question).trim();
    if (q.length < 2 || busy) return;
    setQuestion("");
    setError("");
    setBusy(true);
    setMessages((m) => [...m, { id: `tmp-${Date.now()}`, role: "user", content: q, sources: [] }]);
    try {
      const res = await api("/chat", { method: "POST", body: { question: q, session_id: sessionId } });
      setMessages((m) => [...m, res.answer]);
      if (!sessionId) {
        setSessionId(res.session_id);
        loadSessions();
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-5 md:grid-cols-[220px_1fr]">
      <aside className="space-y-2">
        <button className="btn w-full" onClick={() => open(null)}>New chat</button>
        <ul className="space-y-1 text-sm">
          {sessions.map((s) => (
            <li key={s.id}>
              <button onClick={() => open(s.id)}
                className={`w-full truncate rounded-lg px-3 py-2 text-left ${
                  s.id === sessionId ? "bg-leaf-100" : "hover:bg-white"}`}>
                {s.title}
              </button>
            </li>
          ))}
        </ul>
      </aside>

      <section className="card flex min-h-[60vh] flex-col">
        <h1 className="text-xl font-bold">Plant Doctor</h1>
        <p className="text-sm text-stone-500">
          Answers come from the Plant Guard knowledge base, with sources.
        </p>

        <div className="mt-4 flex-1 space-y-4 overflow-y-auto">
          {messages.length === 0 && (
            <div className="space-y-2">
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => ask(s)}
                  className="block w-full rounded-xl bg-leaf-50 p-3 text-left text-sm
                    hover:bg-leaf-100">
                  {s}
                </button>
              ))}
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} className={m.role === "user" ? "flex justify-end" : ""}>
              <div className={m.role === "user"
                ? "max-w-[80%] rounded-2xl bg-leaf-600 px-4 py-2 text-white"
                : "max-w-[95%]"}>
                {m.role === "user" ? m.content : <Advice text={m.content} />}
                {m.role === "assistant" && <Sources sources={m.sources} />}
              </div>
            </div>
          ))}
          {busy && <p className="text-sm text-stone-500">Thinking…</p>}
          <div ref={bottom} />
        </div>

        {error && <p className="text-sm text-red-600" role="alert">{error}</p>}
        <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(); }}>
          <input className="input" placeholder="Ask about a plant disease…" value={question}
            onChange={(e) => setQuestion(e.target.value)} maxLength={2000} />
          <button className="btn" disabled={busy || question.trim().length < 2}>Send</button>
        </form>
      </section>
    </div>
  );
}
