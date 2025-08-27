// frontend/src/pages/Suggestions.jsx
import React, { useEffect, useRef, useState } from "react";
import PlannerBar from "../components/PlannerBar";
import SuggestionCard from "../components/SuggestionCard";
import { getSuggestions, getWeather } from "../lib/api";

export default function SuggestionsPage() {
  const [plan, setPlan] = useState(null);
  const [items, setItems] = useState([]);
  const [wx, setWx] = useState(null);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState("");
  const seqRef = useRef(0);

  useEffect(() => {
    if (!plan?.lat || !plan?.lng || !plan?.date) return;
    const mySeq = ++seqRef.current;
    setLoading(true); setErr("");

    // (optional) AbortController wiring
    const ac = new AbortController();
    Promise.all([
      getWeather({ lat: plan.lat, lng: plan.lng, date: plan.date }),
      getSuggestions({ user_id: plan.user_id || "demo", date: plan.date, lat: plan.lat, lng: plan.lng })
    ])
    .then(([w, s]) => {
      if (seqRef.current !== mySeq) return; // ignore stale
      setWx(w);
      setItems(Array.isArray(s) ? s : (s?.suggestions || []));
    })
    .catch((e) => { if (seqRef.current === mySeq) setErr(e.message || "Failed to load"); })
    .finally(() => { if (seqRef.current === mySeq) setLoading(false); });

    return () => ac.abort();
  }, [plan?.date, plan?.lat, plan?.lng]); // only refetch when plan really changes

  return (
    <div className="p-4">
      <PlannerBar userId="demo" onPlanChange={setPlan} />

    {wx && plan && (
      <div className="mt-3 pl-2">
        <div className="inline-flex items-center gap-2 text-sm px-3 py-1.5 rounded-xl bg-blue-50 text-blue-700">
          <span aria-hidden>🌦️</span>
          <span className="font-medium">{wx.summary ?? "Forecast"}</span>
          {typeof wx.temp_c === "number" && (
            <span>· {Math.round(wx.temp_c)}°C</span>
          )}
          <span className="opacity-80">
            · {plan.date} · {plan.label || "Your area"}
          </span>
        </div>
      </div>
    )}


      {loading && <div className="mt-4 text-sm opacity-70">Loading…</div>}
      {err && <div className="mt-4 text-sm text-red-600">{err}</div>}

      <div className="grid gap-4 mt-4">
        {items.map((s) => <SuggestionCard key={s.id} item={s} />)}
      </div>
    </div>
  );
}

