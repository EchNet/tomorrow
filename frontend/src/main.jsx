import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import DevGate from "./components/DevGate.jsx";

createRoot(document.getElementById("root")).render(
  <AuthProvider>
    <DevGate>
      <App />
    </DevGate>
  </AuthProvider>
);
