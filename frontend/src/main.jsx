import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import { MessageProvider } from "./context/MessageContext.jsx";
import DevGate from "./components/DevGate.jsx";

createRoot(document.getElementById("root")).render(
  <AuthProvider>
    <MessageProvider>
      <DevGate>
        <App />
      </DevGate>
    </MessageProvider>
  </AuthProvider>
);
