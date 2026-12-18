import { useState } from "react";
import { Link, NavLink, Route, Routes } from "react-router-dom";
import { RequireAuth, useAuth } from "./auth";
import Admin from "./pages/Admin";
import Chat from "./pages/Chat";
import Diseases from "./pages/Diseases";
import History from "./pages/History";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Result from "./pages/Result";
import Scan from "./pages/Scan";

function Nav() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const link = ({ isActive }) =>
    `block rounded-lg px-3 py-2 text-sm font-medium ${
      isActive ? "bg-leaf-100 text-leaf-900" : "text-stone-600 hover:text-leaf-700"
    }`;
  const items = user
    ? [
        ["/scan", "Scan a leaf"],
        ["/history", "History"],
        ["/chat", "Plant Doctor"],
        ["/diseases", "Disease library"],
        ...(user.role === "admin" ? [["/admin", "Admin"]] : []),
      ]
    : [["/diseases", "Disease library"]];

  return (
    <header className="sticky top-0 z-10 border-b border-stone-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
        <Link to="/" className="flex items-center gap-2 text-lg font-bold text-leaf-700">
          <span aria-hidden>🌿</span> Plant Guard
        </Link>
        <button
          className="rounded-lg p-2 md:hidden"
          onClick={() => setOpen(!open)}
          aria-label="Menu"
        >
          ☰
        </button>
        <nav className={`${open ? "block" : "hidden"} absolute inset-x-0 top-full border-b
          border-stone-200 bg-white p-3 md:static md:flex md:items-center md:gap-1 md:border-0
          md:p-0`} onClick={() => setOpen(false)}>
          {items.map(([to, label]) => (
            <NavLink key={to} to={to} className={link}>{label}</NavLink>
          ))}
          {user ? (
            <button onClick={logout} className="block px-3 py-2 text-sm text-stone-500
              hover:text-red-600">
              Log out
            </button>
          ) : (
            <NavLink to="/login" className={link}>Log in</NavLink>
          )}
        </nav>
      </div>
    </header>
  );
}

export default function App() {
  return (
    <div className="min-h-screen">
      <Nav />
      <main className="mx-auto max-w-5xl px-4 py-8">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/diseases" element={<Diseases />} />
          <Route path="/scan" element={<RequireAuth><Scan /></RequireAuth>} />
          <Route path="/result/:id" element={<RequireAuth><Result /></RequireAuth>} />
          <Route path="/history" element={<RequireAuth><History /></RequireAuth>} />
          <Route path="/chat" element={<RequireAuth><Chat /></RequireAuth>} />
          <Route path="/admin" element={<RequireAuth admin><Admin /></RequireAuth>} />
          <Route path="*" element={<p className="text-center">Page not found.</p>} />
        </Routes>
      </main>
      <footer className="pb-8 text-center text-xs text-stone-500">
        Plant Guard gives a preliminary screening only. Confirm with an agricultural
        extension officer before treating crops.
      </footer>
    </div>
  );
}
