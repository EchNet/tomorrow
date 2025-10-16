import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import App from "./App.jsx";
import { ApiProvider } from "./context/ApiContext.jsx";
import { AuthProvider } from "./context/AuthContext.jsx";
import { MessageProvider } from "./context/MessageContext.jsx";
import { PrefsProvider } from "./context/PrefsContext.jsx";
import './index.css';

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <ApiProvider>
          <MessageProvider>
            <PrefsProvider>
              <App />
            </PrefsProvider>
          </MessageProvider>
        </ApiProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>
);
