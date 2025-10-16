// src/components/LogoutButton.jsx
import React from "react";
import { useAuth } from "../context/AuthContext";

export const LogoutButton = () => {
  const { logout, user } = useAuth();

  if (!user) return null;

  return (
    <button onClick={logout}>
      Log out ({user.email})
    </button>
  );
};
