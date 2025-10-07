import { useEffect, useMemo, useRef, useState } from "react";
import { useMessageContext } from "../context/MessageContext.jsx";
import { createCircuit, cancelCircuit } from "../lib/api.js";

/**
 * useCircuit — subscribe to async suggestions "circuit" over Socket.IO.
 * Server emits:
 *  - "app.message"     -> { type, ... }           (acks/errors)
 *  - "circuit.event"   -> { event, data }         (stream payloads)
 *
 * circuit.event types we handle:
 *  hello, provider_started, item, provider_done, provider_error, done, cancelled, heartbeat
 */
export default function useCircuit() {
  const { socket } = useMessageContext();

  const [circuitId, setCircuitId] = useState(null);
  const [status, setStatus] = useState("idle");     // idle|running|done|cancelled|error
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);

  const idRef = useRef(null);
  useEffect(() => { idRef.current = circuitId; }, [circuitId]);

  // Join/leave the room for current circuit
  useEffect(() => {
    if (!socket || !circuitId) return;
    socket.emit("circuit_join", { circuit_id: circuitId });
    return () => {
      socket.emit("circuit_leave", { circuit_id: circuitId });
    };
  }, [socket, circuitId]);

  // Wire Socket.IO listeners
  useEffect(() => {
    if (!socket) return;

    const onAppMessage = (msg) => {
      // optional: surface errors/acks if useful
      if (msg?.type === "circuit.error") {
        setError(new Error(msg.reason || "circuit error"));
        setStatus((s) => (s === "idle" ? "error" : s));
      }
    };

    const onCircuitEvent = (payload) => {
      if (!payload || !payload.event) return;
      const { event, data } = payload;

      switch (event) {
        case "hello": {
          // aggregator has started; data = { circuit_id, providers }
          if (!circuitId && data?.circuit_id) setCircuitId(data.circuit_id);
          setStatus("running");
          break;
        }
        case "provider_started": {
          // could update per-provider status if you track it
          setStatus((s) => (s === "idle" ? "running" : s));
          break;
        }
        case "item": {
          // data = activity object (already scored with _score)
          setItems((xs) => xs.concat([data]));
          setStatus("running");
          break;
        }
        case "provider_error": {
          // keep streaming from others; optionally surface
          break;
        }
        case "provider_done": {
          // ignore; final "done" will arrive
          break;
        }
        case "done": {
          setStatus("done");
          // leave room proactively
          socket.emit("circuit_leave", { circuit_id: idRef.current });
          break;
        }
        case "cancelled": {
          setStatus("cancelled");
          socket.emit("circuit_leave", { circuit_id: idRef.current });
          break;
        }
        case "heartbeat": {
          // no-op
          break;
        }
        default:
          break;
      }
    };

    socket.on("app.message", onAppMessage);
    socket.on("circuit.event", onCircuitEvent);

    return () => {
      socket.off("app.message", onAppMessage);
      socket.off("circuit.event", onCircuitEvent);
    };
  }, [socket, circuitId]);

  // --- API helpers ---

  // Start a circuit by POSTing to /circuits.
  // Parameters: { lat, lng, date }.
  const updatePlan = async (params) => {
    setError(null);

    // cancel any active circuit first
    if (idRef.current) {
      const oldCircuitId = idRef.current;
      try { await cancelCircuit({ circuit_id: oldCircuitId }); } catch {}
      if (socket) socket.emit("circuit_leave", { circuit_id: oldCircuitId });
      setStatus("cancelled");
    }

    const { lat, lng, date } = params; 
    if (lat == null || lng == null || date == null) {
      return;
    }

    try {
      const circuitId = await createCircuit({ lat, lng, date });
      setItems([]);
      setStatus("running");
      setCircuitId(circuitId);
      return circuitId;
    } catch (e) {
      setError(e);
      setStatus("error");
      throw e;
    }
  };

  const reset = () => {
    setCircuitId(null);
    setStatus("idle");
    setItems([]);
    setError(null);
  };

  return useMemo(
    () => ({ circuitId, status, items, error, updatePlan, reset }),
    [circuitId, status, items, error]
  );
}
