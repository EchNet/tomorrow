// src/components/LoginButton.jsx
import React from "react";
import { useAuth } from "../context/AuthContext";

export const LoginButton = () => {
  const { login, user, loading } = useAuth();

  if (loading) return <button disabled>Loading...</button>;
  if (user) return null;

  return (
    <button onClick={login}>
      Sign in with Google
    </button>
  );
};
