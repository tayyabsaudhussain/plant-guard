import { useEffect, useState } from "react";
import { api } from "../api";

const EMPTY = { label: "", crop: "", name: "", is_healthy: false, description: "",
  symptoms: "", prevention: "", treatment: "" };

function Stats() {
  const [s, setS] = useState(null);
  useEffect(() => { api("/admin/stats").then(setS).catch(() => {}); }, []);
  if (!s) return null;
  const tiles = [["Users", s.users], ["Scans", s.predictions], ["Diseases", s.diseases],
    ["KB documents", s.kb_documents], ["KB chunks", s.kb_chunks]];
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
      {tiles.map(([k, v]) => (
        <div key={k} className="card p-4">
          <p className="text-xs text-stone-500">{k}</p>
          <p className="text-2xl font-bold tabular-nums">{v}</p>
        </div>
      ))}
    </div>
  );
}

function DiseaseEditor() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState(null);
  const [msg, setMsg] = useState("");
  const load = () => api("/diseases").then(setItems);
  useEffect(() => { load(); }, []);
  const set = (k) => (e) =>
    setForm({ ...form, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value });

  async function save(e) {
    e.preventDefault();
    setMsg("");
    const { id, updated_at, ...body } = form; // eslint-disable-line no-unused-vars
    try {
      await api(id ? `/admin/diseases/${id}` : "/admin/diseases",
        { method: id ? "PUT" : "POST", body });
      setMsg("Saved. The knowledge base was updated too.");
      setForm(null);
      load();
    } catch (err) {
      setMsg(err.message);
    }
  }

  async function remove(d) {
    if (!confirm(`Delete "${d.crop}: ${d.name}"?`)) return;
    await api(`/admin/diseases/${d.id}`, { method: "DELETE" });
    load();
  }

  return (
    <section className="card space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Disease information</h2>
        <button className="btn-ghost" onClick={() => setForm(EMPTY)}>Add disease</button>
      </div>
      {msg && <p className="text-sm text-leaf-700">{msg}</p>}
      {form && (
        <form onSubmit={save} className="grid gap-3 rounded-xl bg-stone-50 p-4 sm:grid-cols-2">
          <input className="input" placeholder="Model label (e.g. Tomato___Leaf_Mold)" required
            value={form.label} onChange={set("label")} />
          <input className="input" placeholder="Crop" required value={form.crop} onChange={set("crop")} />
          <input className="input" placeholder="Name" required value={form.name} onChange={set("name")} />
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.is_healthy} onChange={set("is_healthy")} /> Healthy class
          </label>
          {["description", "symptoms", "treatment", "prevention"].map((k) => (
            <textarea key={k} className="input sm:col-span-2" rows={3} placeholder={k}
              value={form[k]} onChange={set(k)} />
          ))}
          <div className="flex gap-2 sm:col-span-2">
            <button className="btn">Save</button>
            <button type="button" className="btn-ghost" onClick={() => setForm(null)}>Cancel</button>
          </div>
        </form>
      )}
      <ul className="divide-y divide-stone-100 text-sm">
        {items.map((d) => (
          <li key={d.id} className="flex items-center justify-between py-2">
            <span>{d.crop}: <b>{d.name}</b> <span className="text-stone-400">{d.label}</span></span>
            <span className="flex gap-3">
              <button className="text-leaf-700" onClick={() => setForm(d)}>Edit</button>
              <button className="text-red-600" onClick={() => remove(d)}>Delete</button>
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function KnowledgeBase() {
  const [docs, setDocs] = useState([]);
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState("");
  const [source, setSource] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const load = () => api("/admin/kb/documents").then(setDocs);
  useEffect(() => { load(); }, []);

  async function upload(e) {
    e.preventDefault();
    setBusy(true);
    setMsg("");
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    form.append("source", source);
    try {
      const doc = await api("/admin/kb/documents", { method: "POST", form });
      setMsg(`Added "${doc.title}" (${doc.chunk_count} chunks embedded).`);
      setFile(null); setTitle(""); setSource("");
      e.target.reset();
      load();
    } catch (err) {
      setMsg(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function remove(d) {
    if (!confirm(`Remove "${d.title}" from the knowledge base?`)) return;
    await api(`/admin/kb/documents/${d.id}`, { method: "DELETE" });
    load();
  }

  return (
    <section className="card space-y-3">
      <h2 className="text-lg font-semibold">Knowledge base (RAG)</h2>
      <form onSubmit={upload} className="grid gap-3 sm:grid-cols-[1fr_1fr_1fr_auto]">
        <input type="file" accept=".pdf,.md,.txt" required className="text-sm"
          onChange={(e) => setFile(e.target.files[0])} />
        <input className="input" placeholder="Title" value={title}
          onChange={(e) => setTitle(e.target.value)} />
        <input className="input" placeholder="Source (URL or publisher)" value={source}
          onChange={(e) => setSource(e.target.value)} />
        <button className="btn" disabled={!file || busy}>{busy ? "Embedding…" : "Upload"}</button>
      </form>
      {msg && <p className="text-sm text-leaf-700">{msg}</p>}
      <ul className="divide-y divide-stone-100 text-sm">
        {docs.map((d) => (
          <li key={d.id} className="flex items-center justify-between py-2">
            <span>{d.title} <span className="text-stone-400">· {d.chunk_count} chunks</span></span>
            <button className="text-red-600" onClick={() => remove(d)}>Remove</button>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function Admin() {
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Admin</h1>
      <Stats />
      <DiseaseEditor />
      <KnowledgeBase />
    </div>
  );
}
