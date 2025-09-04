import { useEffect, useMemo, useRef, useState } from "react";
import { useMessageContext, useMessageEvent } from "../context/MessageContext.jsx";

/**
 * useCircuit — start/subscribe to an async suggestions "circuit"
 * Server emits `message` with { type: "circuit.*", circuit_id, ... }
 * Events handled: circuit.start, circuit.result, circuit.progress, circuit.cancelled, circuit.done
 */
export default function useCircuit() {
  const { socket } = useMessageContext();

  const [circuitId, setCircuitId] = useState(null);
  const [status, setStatus] = useState("idle"); // idle|running|done|cancelled|error
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);

  const idRef = useRef(null);
  useEffect(() => { idRef.current = circuitId; }, [circuitId]);

  // Join/leave the room for current circuit
  useEffect(() => {
    if (!socket || !circuitId) return;
    console.log("[FE] circuit_join", circuitId);
    socket.emit("circuit_join", { circuit_id: circuitId });
    return () => {
      console.log("[FE] circuit_leave", circuitId);
      socket.emit("circuit_leave", { circuit_id: circuitId });
    };
  }, [socket, circuitId]);

  // Stream handlers
  useMessageEvent("circuit.start", (msg) => {
    console.log('circuit.start', msg);
    if (msg?.circuit_id !== idRef.current) return;
    setStatus("running");
  });

  useMessageEvent("circuit.result", (msg) => {
    console.log('circuit.results', msg);
    if (msg?.circuit_id !== idRef.current) return;
    setItems((xs) => xs.concat([{ provider: msg.provider, item: msg.item }]));
  });

  useMessageEvent("circuit.progress", (msg) => {
    console.log('circuit.progress', msg);
    if (msg?.circuit_id !== idRef.current) return;
    // optional: track per-provider progress in separate state if desired
  });

  useMessageEvent("circuit.cancelled", (msg) => {
    console.log('circuit.cancelled', msg);
    if (msg?.circuit_id !== idRef.current) return;
    setStatus("cancelled");
  });

  useMessageEvent("circuit.done", (msg) => {
    if (msg?.circuit_id !== idRef.current) return;
    setStatus("done");
    if (socket) socket.emit("circuit_leave", { circuit_id: idRef.current });
  });

  // API helpers
  const start = async (params) => {
    setError(null);
    try {
      // cancel any active circuit first
      if (idRef.current) {
        try { await cancel(idRef.current, /*localOnly=*/true); } catch {}
      }
      console.log('fetch circuits');
      const r = await fetch("/circuits", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(params || {}),
      });
      if (!r.ok) throw new Error(`start failed: ${r.status}`);
      const { circuit_id } = await r.json();
      console.log('circuit ID', circuit_id);
      setItems([]);
      setStatus("running");
      setCircuitId(circuit_id);
      return circuit_id;
    } catch (e) {
      setError(e); setStatus("error");
      throw e;
    }
  };

  const cancel = async (id = idRef.current, localOnly = false) => {
    if (!id) return;
    setError(null);
    try {
      if (!localOnly) {
        await fetch(`/circuits/${id}`, { method: "DELETE" });
      }
    } finally {
      if (socket) socket.emit("circuit_leave", { circuit_id: id });
      if (id === idRef.current) {
        setStatus("cancelled");
      }
    }
  };

  const reset = () => {
    setCircuitId(null);
    setStatus("idle");
    setItems([]);
    setError(null);
  };

  return useMemo(
    () => ({ circuitId, status, items, error, start, cancel, reset }),
    [circuitId, status, items, error]
  );
}

