import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { currentUser, loginDev, logoutApi } from "../lib/auth.js";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);      // initial load
  const [error, setError] = useState(null);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const u = await currentUser();
        if (alive) setUser(u);
      } catch (e) {
        if (alive) setError(e);
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => { alive = false; };
  }, []);

  const login = async (email, name) => {
    setError(null);
    const u = await loginDev(email, name);
    setUser(u);
    return u;
  };

  const logout = async () => {
    setError(null);
    await logoutApi();
    setUser(null);
  };

  const value = useMemo(() => ({ user, loading, error, login, logout, setUser }), [user, loading, error]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}

