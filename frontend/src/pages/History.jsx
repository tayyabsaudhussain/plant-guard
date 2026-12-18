import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, assetUrl } from "../api";
import { StatusBadge } from "../components";

export default function History() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api("/history").then(setItems).catch((e) => setError(e.message));
  }, []);

  async function remove(id) {
    if (!confirm("Delete this scan from your history?")) return;
    try {
      await api(`/history/${id}`, { method: "DELETE" });
      setItems(items.filter((i) => i.id !== id));
    } catch (e) {
      setError(e.message);
    }
  }

  if (error) return <p className="text-red-600">{error}</p>;
  if (!items) return <p className="text-stone-500">Loading…</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">Your scans</h1>
      {items.length === 0 && (
        <p className="text-stone-600">
          No scans yet. <Link to="/scan" className="text-leaf-700 underline">Scan a leaf</Link>
        </p>
      )}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {items.map((i) => (
          <li key={i.id} className="card flex flex-col gap-3 p-3">
            <Link to={`/result/${i.id}`}>
              <img src={assetUrl(i.image_url)} alt="" loading="lazy"
                className="aspect-square w-full rounded-xl object-cover" />
            </Link>
            <div className="flex items-start justify-between gap-2">
              <div>
                <Link to={`/result/${i.id}`} className="font-medium hover:underline">
                  {i.disease_name || "Uncertain"}
                </Link>
                <p className="text-xs text-stone-500">
                  {new Date(i.created_at).toLocaleDateString()} ·{" "}
                  {Math.round(i.confidence * 100)}%
                </p>
              </div>
              <StatusBadge status={i.status} />
            </div>
            <button onClick={() => remove(i.id)}
              className="self-start text-xs text-stone-500 hover:text-red-600">
              Delete
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
