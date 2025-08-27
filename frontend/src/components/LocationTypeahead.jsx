import React, { useEffect, useRef, useState } from "react";
import { searchPlaces, resolvePlace } from "../lib/api";

export default function LocationTypeahead({ biasLat, biasLng, onSelect, placeholder="Search a place…" }) {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [items, setItems] = useState([]);
  const boxRef = useRef(null);
  const timerRef = useRef(null);

  useEffect(() => {
    if (!q) { setItems([]); setOpen(false); return; }
    setLoading(true);
    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(async () => {
      try {
        const res = await searchPlaces({ input: q, lat: biasLat, lng: biasLng });
        setItems(res.predictions || []);
        setOpen(true);
      } catch { /* noop */ }
      finally { setLoading(false); }
    }, 250);
    return () => clearTimeout(timerRef.current);
  }, [q, biasLat, biasLng]);

  useEffect(() => {
    const onDoc = (e) => { if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("click", onDoc);
    return () => document.removeEventListener("click", onDoc);
  }, []);

  async function choose(pred) {
    try {
      const place = await resolvePlace(pred.place_id);
      onSelect && onSelect(place);   // { lat,lng,label,name,... }
      setQ(place.label || place.name || "");
      setOpen(false);
    } catch { /* noop */ }
  }

  return (
    <div className="relative" ref={boxRef}>
      <input
        value={q}
        onChange={e => setQ(e.target.value)}
        onFocus={() => items.length && setOpen(true)}
        className="border rounded px-3 py-2 w-72"
        placeholder={placeholder}
      />
      {open && (
        <div className="absolute z-20 mt-1 w-full bg-white border rounded shadow">
          {loading && <div className="px-3 py-2 text-sm text-gray-500">Searching…</div>}
          {!loading && items.length === 0 && <div className="px-3 py-2 text-sm text-gray-500">No matches</div>}
          {!loading && items.map((p, i) => (
            <button key={p.place_id || i} onClick={() => choose(p)}
              className="w-full text-left px-3 py-2 hover:bg-gray-100">
              <div className="font-medium">{p.primary}</div>
              {p.secondary && <div className="text-xs text-gray-600">{p.secondary}</div>}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

