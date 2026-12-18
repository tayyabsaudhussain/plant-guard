import Markdown from "react-markdown";

export function Advice({ text }) {
  return (
    <div className="prose-advice text-[15px] leading-relaxed">
      <Markdown>{text}</Markdown>
    </div>
  );
}

export function Sources({ sources }) {
  if (!sources?.length) return null;
  return (
    <details className="mt-3 text-sm">
      <summary className="cursor-pointer font-medium text-leaf-700">
        Sources ({sources.length})
      </summary>
      <ol className="mt-2 space-y-2">
        {sources.map((s) => (
          <li key={s.n} className="rounded-lg bg-stone-50 p-2">
            <span className="font-medium">[{s.n}] {s.title}</span>
            {s.source && <span className="text-stone-500"> · {s.source}</span>}
            <p className="mt-1 text-stone-600">{s.excerpt}</p>
          </li>
        ))}
      </ol>
    </details>
  );
}

export function ConfidenceBar({ value }) {
  const pct = Math.round(value * 100);
  const color = pct >= 80 ? "bg-leaf-500" : pct >= 60 ? "bg-amber-500" : "bg-red-500";
  return (
    <div className="flex items-center gap-2">
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-stone-200">
        <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
      <span className="w-10 text-right text-sm tabular-nums">{pct}%</span>
    </div>
  );
}

export const STATUS_LABEL = {
  ok: ["Disease detected", "bg-red-100 text-red-800"],
  healthy: ["Healthy", "bg-leaf-100 text-leaf-900"],
  low_confidence: ["Not sure", "bg-amber-100 text-amber-800"],
};

export function StatusBadge({ status }) {
  const [label, cls] = STATUS_LABEL[status] || [status, "bg-stone-100"];
  return <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${cls}`}>{label}</span>;
}
