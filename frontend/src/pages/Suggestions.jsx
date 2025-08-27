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
  const prevPlanRef = useRef({ lat: null, lng: null, date: null });

  useEffect(() => {
    if (!plan?.lat || !plan?.lng || !plan?.date) return;

    const prev = prevPlanRef.current;
    const placeChanged = prev.lat !== plan.lat || prev.lng !== plan.lng;
    const dateChanged  = prev.date !== plan.date;

    // On place change, clear immediately so UI doesn’t show stale city
    if (placeChanged) {
      setItems([]);
      setWx(null);
    }

    const mySeq = ++seqRef.current;
    setLoading(true);
    setErr("");

    Promise.all([
      getWeather({ lat: plan.lat, lng: plan.lng, date: plan.date }),
      getSuggestions({ user_id: plan.user_id || "demo", date: plan.date, lat: plan.lat, lng: plan.lng }),
    ])
      .then(([w, s]) => {
        if (seqRef.current !== mySeq) return; // ignore stale response
        setWx(w);
        setItems(Array.isArray(s) ? s : (s?.suggestions || []));
      })
      .catch((e) => {
        if (seqRef.current !== mySeq) return;
        setErr(e?.message || "Failed to load");
      })
      .finally(() => {
        if (seqRef.current !== mySeq) return;
        setLoading(false);
        prevPlanRef.current = { lat: plan.lat, lng: plan.lng, date: plan.date };
      });
  }, [plan?.date, plan?.lat, plan?.lng]);

  return (
    <div className="p-4">
      <PlannerBar userId="demo" onPlanChange={setPlan} />

      {/* Weather ribbon shows label, never coords */}
      {wx && plan && (
        <div className="mt-3 pl-2">
          <div className="inline-flex items-center gap-2 text-sm px-3 py-1.5 rounded-xl bg-blue-50 text-blue-700">
            <span aria-hidden>🌦️</span>
            <span className="font-medium">{wx.summary ?? "Forecast"}</span>
            {typeof wx.temp_c === "number" && <span>· {Math.round(wx.temp_c)}°C</span>}
            <span className="opacity-80">· {plan.date} · {plan.label || "Your area"}</span>
          </div>
        </div>
      )}

      {/* Loading indicator for suggestions */}
      {loading && (
        <div className="mt-4 pl-2">
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <span className="inline-block w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
            <span>Loading suggestions…</span>
          </div>
          {/* skeletons */}
          <div className="mt-3 grid gap-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="h-20 rounded-xl bg-gray-100 animate-pulse" />
            ))}
          </div>
        </div>
      )}

      {err && <div className="mt-4 text-sm text-red-600">{err}</div>}

      {/* Suggestions list */}
      <div className="grid gap-4 mt-4">
        {!loading && items.map((s) => <SuggestionCard key={s.id} item={s} />)}
      </div>
    </div>
  );
}

