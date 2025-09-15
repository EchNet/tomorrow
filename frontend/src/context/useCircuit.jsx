import { useEffect, useMemo, useRef, useState } from "react";
import { useMessageContext } from "../context/MessageContext.jsx";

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
  // Accepts either { place: {lat,lng}, date } OR { lat, lng, date }.
  const start = async (params) => {
    setError(null);

    // Normalize params to the HTTP API shape
    const hasPlace = params?.place && typeof params.place.lat === "number" && typeof params.place.lng === "number";
    const body = hasPlace
      ? params
      : { date: params?.date, place: { lat: params?.lat, lng: params?.lng } };

    try {
      // cancel any active circuit first (local-only)
      if (idRef.current) {
        try { await cancel(idRef.current, /*localOnly=*/true); } catch {}
      }

      const r = await fetch("/circuits", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!r.ok) throw new Error(`start failed: ${r.status}`);
      const { circuit_id } = await r.json();

      setItems([]);
      setStatus("running");
      setCircuitId(circuit_id);
      return circuit_id;
    } catch (e) {
      setError(e);
      setStatus("error");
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

