import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";

export default function DevGate({ children }) {
  const { user, loading, login, logout } = useAuth();
  const [email, setEmail] = useState("dev@example.com");
  const [name, setName] = useState("Dev User");

  if (loading) return <div>Loading…</div>;

  if (!user) {
    return (
      <form
        onSubmit={async (e) => { e.preventDefault(); await login(email, name); }}
        style={{ display: "grid", gap: 8, maxWidth: 320 }}
      >
        <h3>Dev Login</h3>
        <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" />
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Name" />
        <button type="submit">Login</button>
      </form>
    );
  }

  return (
    <>
      <div style={{ fontSize: 12, opacity: 0.7, marginBottom: 8, background: "none", position: "absolute" }}>
        Signed in as {user.name} ({user.email}) ·{" "}
        <button onClick={logout}>Logout</button>
      </div>
      {children}
    </>
  );
}

