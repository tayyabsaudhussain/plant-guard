import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, assetUrl } from "../api";
import { Advice, ConfidenceBar, Sources, StatusBadge } from "../components";

export default function Result() {
  const { id } = useParams();
  const [p, setP] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api(`/history/${id}`).then(setP).catch((e) => setError(e.message));
  }, [id]);

  if (error) return <p className="text-red-600">{error}</p>;
  if (!p) return <p className="text-stone-500">Loading…</p>;

  const title = p.disease
    ? `${p.disease.crop}: ${p.disease.name}`
    : p.status === "low_confidence" ? "We couldn't tell for sure" : p.label;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <StatusBadge status={p.status} />
          <h1 className="mt-2 text-2xl font-bold">{title}</h1>
          <p className="text-sm text-stone-500">{new Date(p.created_at).toLocaleString()}</p>
        </div>
        <Link to="/scan" className="btn">Scan another leaf</Link>
      </div>

      <div className="grid gap-5 md:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
        <div className="space-y-5">
          <img src={assetUrl(p.image_url)} alt="Uploaded leaf"
            className="w-full rounded-2xl object-cover shadow-sm" />
          <div className="card space-y-3">
            <h2 className="font-semibold">Model predictions</h2>
            {p.top_k.map((c) => (
              <div key={c.label}>
                <p className="text-sm">{c.name}</p>
                <ConfidenceBar value={c.confidence} />
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-5">
          <div className="card">
            <Advice text={p.advice} />
            <Sources sources={p.sources} />
          </div>
          <details className="card text-sm">
            <summary className="cursor-pointer font-medium">
              How this result was made ({p.latency_ms} ms)
            </summary>
            <ol className="mt-3 space-y-1">
              {p.steps.map((s, i) => (
                <li key={i} className="flex justify-between gap-3">
                  <span><b className="font-mono">{s.step}</b> · {s.detail}</span>
                  <span className="tabular-nums text-stone-500">{s.ms} ms</span>
                </li>
              ))}
            </ol>
            <p className="mt-2 font-mono text-xs text-stone-400">trace {p.trace_id}</p>
          </details>
        </div>
      </div>
    </div>
  );
}
