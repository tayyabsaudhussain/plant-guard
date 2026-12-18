import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await register(form.email, form.password, form.full_name);
      navigate("/scan", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="card mx-auto max-w-sm space-y-4">
      <h1 className="text-xl font-semibold">Create an account</h1>
      <label className="block text-sm">
        Name
        <input className="input mt-1" value={form.full_name} onChange={set("full_name")}
          autoComplete="name" />
      </label>
      <label className="block text-sm">
        Email
        <input className="input mt-1" type="email" required value={form.email}
          onChange={set("email")} autoComplete="email" />
      </label>
      <label className="block text-sm">
        Password <span className="text-stone-500">(at least 8 characters)</span>
        <input className="input mt-1" type="password" required minLength={8}
          value={form.password} onChange={set("password")} autoComplete="new-password" />
      </label>
      {error && <p className="text-sm text-red-600" role="alert">{error}</p>}
      <button className="btn w-full" disabled={busy}>
        {busy ? "Creating account…" : "Sign up"}
      </button>
      <p className="text-center text-sm text-stone-600">
        Already registered? <Link to="/login" className="text-leaf-700 underline">Log in</Link>
      </p>
    </form>
  );
}
