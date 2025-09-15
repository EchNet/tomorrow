import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import App from "./App.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import { MessageProvider } from "./context/MessageContext.jsx";
import { PrefsProvider } from "./context/PrefsContext.jsx";
import DevGate from "./components/DevGate.jsx";
import './index.css';

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <MessageProvider>
          <PrefsProvider>
            <DevGate>
              <App />
            </DevGate>
          </PrefsProvider>
        </MessageProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);
