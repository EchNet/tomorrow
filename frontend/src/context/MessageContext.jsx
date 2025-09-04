// src/context/MessageContext.jsx
import React, { createContext, useContext, useEffect, useMemo } from 'react'
import { io } from 'socket.io-client'

const MessageContext = createContext()

export function MessageProvider({ children }) {
  const { socket, dispatcher } = useMemo(() => {
    const dispatcher = new EventTarget()
    let socket = null;
    try {
      // TODO: make environment work.
      const url = import.meta.env?.VITE_WS_URL ?? '';
      console.log("Websocket URL", url);
      socket = io(url, {
        path: '/socket.io',
        transports: ['websocket', 'polling'],
        // public: no auth token    auth: { token: 'dev-token-123' },
        reconnection: true,
        reconnectionAttempts: Infinity,
        reconnectionDelay: 1000,
        reconnectionDelayMax: 5000,
      })
      socket.on("ready", (payload) => console.log("ready", payload));
    } catch (e) {
      console.warn('Socket not initialized:', e)
    }
    return { socket, dispatcher }
  }, [])

  useEffect(() => {
    if (!socket) return;
    console.log("MessageProvider initializing.");
    const reemit = (type) => (payload) => dispatcher.dispatchEvent(new CustomEvent(type, { detail: payload }))

    socket.on('connect',  () => dispatcher.dispatchEvent(new CustomEvent('socket.connect')))
    socket.on('disconnect', () => dispatcher.dispatchEvent(new CustomEvent('socket.disconnect')))

    socket.on('connect_error', (err) => {
      console.error('socket connect_error:', err?.message || err);
      dispatcher.dispatchEvent(
        new CustomEvent('socket.connect_error', {
          detail: { message: err?.message || String(err), data: err?.data ?? null },
        })
      );
    });

    // Import flow
    socket.on('import.created', reemit('import.created'))
    socket.on('import.progress', reemit('import.progress'))
    socket.on('import.completed', reemit('import.completed'))

    // Generic channel: { type, ... }
    socket.on('app.message', (msg) => {
      console.log("WS app message:", msg);
      if (msg?.type) {
        dispatcher.dispatchEvent(new CustomEvent(msg.type, { detail: msg }))
      }
    })

    return () => {
      socket.off('connect');
      socket.off('disconnect')
      socket.off('connect_error')
      socket.off('import.created');
      socket.off('import.progress');
      socket.off('import.completed')
      socket.off('app.message')
    }
  }, [socket, dispatcher])

  const emitLocal = (type, detail) => dispatcher.dispatchEvent(new CustomEvent(type, { detail }))

  return <MessageContext.Provider value={{ socket, dispatcher, emitLocal }}>{children}</MessageContext.Provider>
}

export function useMessageContext() { return useContext(MessageContext) }

// Subscribe helper
export function useMessageEvent(type, handler) {
  const { dispatcher } = useMessageContext()
  useEffect(() => {
    if (!dispatcher) return
    const listener = (e) => handler(e.detail)
    dispatcher.addEventListener(type, listener)
    return () => dispatcher.removeEventListener(type, listener)
  }, [dispatcher, type, handler])
}

