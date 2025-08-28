import React, { useEffect, useRef, useState } from "react";
import { searchPlaces, resolvePlace } from "../lib/api";

export default function LocationTypeahead({
  biasLat, biasLng,
  onSelect,
  placeholder = "Search a place…",
  inputClassName = "w-80 md:w-96"
}) {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [items, setItems] = useState([]);
  const [focused, setFocused] = useState(false);

  const boxRef = useRef(null);
  const inputRef = useRef(null);
  const timerRef = useRef(null);
  const suppressRef = useRef(false);

  useEffect(() => {
    if (!focused) return;
    if (!q || q.trim().length < 2) { setItems([]); setOpen(false); return; }
    if (suppressRef.current) { suppressRef.current = false; return; }

    setLoading(true);
    clearTimeout(timerRef.current);
    timerRef.current = setTimeout(async () => {
      try {
        const res = await searchPlaces({ input: q, lat: biasLat, lng: biasLng });
        const preds = res?.predictions ?? [];
        setItems(preds);
        setOpen(preds.length > 0);
      } finally {
        setLoading(false);
      }
    }, 250);
    return () => clearTimeout(timerRef.current);
  }, [q, focused, biasLat, biasLng]);

  useEffect(() => {
    function onDoc(e) { if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false); }
    document.addEventListener("pointerdown", onDoc);
    return () => document.removeEventListener("pointerdown", onDoc);
  }, []);

  async function choose(pred) {
    try {
      const place = await resolvePlace(pred.place_id);
      onSelect && onSelect(place);
      suppressRef.current = true;
      setOpen(false);
      setItems([]);
      setQ(place.label || place.name || "");
      inputRef.current?.blur();
    } catch {
      setOpen(false);
    }
  }

  return (
    <div className="relative" ref={boxRef}>
      <input
        ref={inputRef}
        value={q}
        onChange={(e) => setQ(e.target.value)}
        onFocus={() => { setFocused(true); if (items.length) setOpen(true); }}
        onBlur={() => setFocused(false)}
        onKeyDown={(e) => { if (e.key === "Escape") { setOpen(false); inputRef.current?.blur(); } }}
        className={`border border-gray-300 rounded-lg px-3 h-10 text-sm ${inputClassName}`}
        placeholder={placeholder}
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={open}
      />
      {open && (
        <div className="absolute z-20 mt-1 w-full bg-white border rounded-lg shadow">
          {loading && <div className="px-3 py-2 text-sm text-gray-500">Searching…</div>}
          {!loading && items.length === 0 && <div className="px-3 py-2 text-sm text-gray-500">No matches</div>}
          {!loading && items.map((p, i) => (
            <button key={p.place_id || i} type="button"
              onClick={() => choose(p)}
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

