// context/MessageContext.jsx
import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { io } from "socket.io-client";
import { useAuth } from "./AuthContext";

const MessageContext = createContext(null);

export function MessageProvider({ children }) {
  const { idToken, user } = useAuth();
  const [socket, setSocket] = useState(null);

  // --- Connect / disconnect based on auth ---
  useEffect(() => {
    if (!user) {
      // if user logs out
      if (socket) {
        socket.disconnect();
        setSocket(null);
      }
      return;
    }

    // Establish connection
    const url = import.meta.env?.VITE_WS_URL ?? "";
    const token = idToken || "dev-token";
    const s = io(url, {
      path: "/socket.io",
      transports: ["websocket"],
      auth: { token },
      reconnection: true,
    });

    s.on("connect", () => console.log("Socket connected"));
    s.on("disconnect", () => console.log("Socket disconnected"));
    s.on("connect_error", (err) => console.error("Socket connect error:", err?.message || err));

    setSocket(s);
    return () => {
      s.disconnect();
      setSocket(null);
    };
  }, [idToken, user]);

  // --- Simple message subscription helper ---
  const subscribe = useCallback(
    (event, handler) => {
      if (!socket) return () => {};
      socket.on(event, handler);
      return () => socket.off(event, handler);
    },
    [socket]
  );

  // --- Emit wrapper ---
  const emit = useCallback(
    (event, payload) => {
      if (!socket) return;
      socket.emit(event, payload);
    },
    [socket]
  );

  const value = { socket, emit, subscribe, connected: !!socket?.connected };
  return <MessageContext.Provider value={value}>{children}</MessageContext.Provider>;
}

export const useMessageContext = () => useContext(MessageContext);
