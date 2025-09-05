import React, { useEffect, useRef, useState } from "react";
import PlannerBar from "../components/PlannerBar";
import SuggestionCard from "../components/SuggestionCard";
import useCircuit from "../context/useCircuit";
import { getWeather } from "../lib/api";

export default function SuggestionsPage() {
  const { status, items, start, cancel } = useCircuit();
  const [plan, setPlan] = useState(null);
  const [wx, setWx] = useState(null);
  const prevPlanRef = useRef({ lat: null, lng: null, date: null });

  useEffect(() => {
    if (!plan?.lat || !plan?.lng || !plan?.date) return;

    const prev = prevPlanRef.current;
    const placeChanged = prev.lat !== plan.lat || prev.lng !== plan.lng;
    const dateChanged  = prev.date !== plan.date;

    // On place change, clear immediately so UI doesn’t show stale city
    if (placeChanged) {
      setWx(null);
      start({ date: plan.date, place: { lat: plan.lat, lng: plan.lng }, prefs: { where: "outdoors" }});
    }

    getWeather({ lat: plan.lat, lng: plan.lng, date: plan.date })
      .then(w => {
        if (w?.meta) {
          const { meta: { lat, lng, date } } = w;
          if (lat === plan.lat && lng === plan.lng && date === plan.date) {
            setWx(w);
          }
        }
      })
      .catch((e) => {
      })
      .finally(() => {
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
      {status === "ready" && (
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

      {/* Suggestions list */}
      <div className="grid gap-4 mt-4">
        {status !== "ready" && items.map((s) => <SuggestionCard key={s.id} item={s} />)}
      </div>
    </div>
  );
}
