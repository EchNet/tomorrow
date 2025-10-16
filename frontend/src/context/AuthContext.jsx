// context/AuthContext.jsx
import React, { createContext, useState, useEffect, useContext } from "react";
import {
  auth,
  googleProvider,
  facebookProvider,
  signInWithPopup,
  signOut,
} from "../firebase";
import { onAuthStateChanged } from "firebase/auth";

const AuthContext = createContext(null);

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);     // unified user object
  const [idToken, setIdToken] = useState(null);
  const [loading, setLoading] = useState(true);

  // --- Rehydrate from Firebase OR Dev localStorage ---
  useEffect(() => {
    const cachedToken = localStorage.getItem("idToken");
    const devUser = localStorage.getItem("dev_user");

    if (devUser && import.meta.env.DEV) {
      // restore dev session
      setUser({ email: devUser, name: "Developer" });
      setIdToken("dev-token");
      setLoading(false);
      return;
    }

    if (cachedToken) setIdToken(cachedToken);

    const unsub = onAuthStateChanged(auth, async (firebaseUser) => {
      setLoading(true);
      if (firebaseUser) {
        const token = await firebaseUser.getIdToken();
        setUser({
          email: firebaseUser.email,
          name: firebaseUser.displayName,
        });
        setIdToken(token);
        localStorage.setItem("idToken", token);
      } else {
        setUser(null);
        setIdToken(null);
        localStorage.removeItem("idToken");
      }
      setLoading(false);
    });
    return () => unsub();
  }, []);

  // --- Login functions ---
  const loginWithGoogle = async () => signInWithPopup(auth, googleProvider);
  const loginWithFacebook = async () => signInWithPopup(auth, facebookProvider);

  const loginWithDev = async () => {
    if (!import.meta.env.DEV) return;
    const email = "dev@example.com";
    setUser({ email, name: "Developer" });
    setIdToken("dev-token");
    localStorage.setItem("dev_user", email);
  };

  // --- Logout unified ---
  const logout = async () => {
    try {
      await signOut(auth);
    } catch (_) {}
    setUser(null);
    setIdToken(null);
    localStorage.removeItem("idToken");
    localStorage.removeItem("dev_user");
  };

  return (
    <AuthContext.Provider
      value={{
        user,          // unified user object (Firebase or dev)
        idToken,
        loginWithGoogle,
        loginWithFacebook,
        loginWithDev,
        logout,
        loading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);

