import { Link } from "react-router-dom";
import { useAuth } from "../auth";

const steps = [
  ["📷", "Take a photo", "One leaf, close up, in daylight."],
  ["🧠", "AI checks it", "A trained model compares it with 15 leaf conditions."],
  ["📋", "Get advice", "Symptoms, what to do now, and how to prevent it, with sources."],
];

export default function Home() {
  const { user } = useAuth();
  return (
    <div className="space-y-10">
      <section className="text-center">
        <h1 className="text-3xl font-bold text-leaf-900 sm:text-4xl">
          Spot plant diseases early
        </h1>
        <p className="mx-auto mt-3 max-w-xl text-stone-600">
          Upload a photo of a tomato, potato or bell pepper leaf. Plant Guard tells you if
          it looks healthy or which disease it may have, and what to do about it.
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Link to={user ? "/scan" : "/register"} className="btn">
            {user ? "Scan a leaf" : "Get started"}
          </Link>
          <Link to="/diseases" className="btn-ghost">Browse diseases</Link>
        </div>
      </section>
      <section className="grid gap-4 sm:grid-cols-3">
        {steps.map(([icon, title, text]) => (
          <div key={title} className="card text-center">
            <div className="text-3xl" aria-hidden>{icon}</div>
            <h2 className="mt-2 font-semibold">{title}</h2>
            <p className="mt-1 text-sm text-stone-600">{text}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
