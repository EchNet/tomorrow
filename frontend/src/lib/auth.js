export async function currentUser() {
  const r = await fetch("/auth/me", { credentials: "include" });
  if (!r.ok) return null;
  return await r.json();
}

export async function loginDev(email, name) {
  const r = await fetch("/auth/dev-login", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, name }),
  });
  if (!r.ok) throw new Error("login failed");
  return await r.json();
}

export async function logoutApi() {
  await fetch("/auth/logout", { method: "POST", credentials: "include" });
}

