import { useEffect, useState } from "react";
import { api } from "../api";
import { Advice } from "../components";

export default function Diseases() {
  const [items, setItems] = useState(null);
  const [crop, setCrop] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/diseases${crop ? `?crop=${crop}` : ""}`).then(setItems).catch((e) => setError(e.message));
  }, [crop]);

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-2xl font-bold">Disease library</h1>
        <select className="input w-auto" value={crop} onChange={(e) => setCrop(e.target.value)}>
          <option value="">All crops</option>
          <option>Tomato</option>
          <option>Potato</option>
          <option>Pepper</option>
        </select>
      </div>
      {error && <p className="text-red-600">{error}</p>}
      {!items ? <p className="text-stone-500">Loading…</p> : (
        <div className="space-y-3">
          {items.map((d) => (
            <details key={d.id} className="card">
              <summary className="cursor-pointer">
                <span className="font-semibold">{d.name}</span>
                <span className="ml-2 text-sm text-stone-500">{d.crop}</span>
              </summary>
              <p className="mt-3 text-stone-700">{d.description}</p>
              {d.symptoms && <><h3 className="mt-3 font-semibold">Symptoms</h3><Advice text={d.symptoms} /></>}
              {d.treatment && <><h3 className="mt-3 font-semibold">What to do</h3><Advice text={d.treatment} /></>}
              {d.prevention && <><h3 className="mt-3 font-semibold">Prevention</h3><Advice text={d.prevention} /></>}
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
