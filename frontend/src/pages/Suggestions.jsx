import React, { useEffect, useRef, useState } from "react";
import { useLocation, useSearchParams } from "react-router-dom";

import PlannerBar from "../components/PlannerBar";
import SuggestionCard from "../components/SuggestionCard";
import useCircuit from "../context/useCircuit";
import { getWeather } from "../lib/api";
import { usePrefs } from "../context/PrefsContext.jsx";

export default function SuggestionsPage() {
  const { state } = useLocation();
  const [search] = useSearchParams();

  const { date, setDate, place, setPlace, label, setLabel } = usePrefs();
  const { status, items, start, cancel } = useCircuit();

  // "Plan" is the single source that drives circuit + weather.
  const [plan, setPlan] = useState(null);
  const prevPlanRef = useRef({ lat: null, lng: null, date: null });

  // ---------------- Hydrate date/place from router + prefs (run once) ----------------
  useEffect(() => {
    const dateQP = search.get("date");
    const latQP = search.get("lat");
    const lngQP = search.get("lng");

    // 1) date precedence: route state -> query param -> existing prefs
    if (state?.date && state.date !== date) setDate(state.date);
    else if (dateQP && dateQP !== date) setDate(dateQP);

    // 2) place precedence: route state -> query params -> existing prefs
    if (state?.place && (!place || state.place.lat !== place.lat || state.place.lng !== place.lng)) {
      setPlace(state.place);
      if (state?.label) setLabel(state.label);
    } else if (latQP && lngQP && (!place || +latQP !== place.lat || +lngQP !== place.lng)) {
      setPlace({ lat: +latQP, lng: +lngQP });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---------------- Keep plan in sync with prefs ----------------
  useEffect(() => {
    if (!date) return; // wait for a date
    // Build a normalized plan object
    const next = {
      date,
      lat: place?.lat ?? null,
      lng: place?.lng ?? null,
      label: label || null,
    };
    // Only set if different to avoid loops
    setPlan((cur) => {
      if (
        !cur ||
        cur.date !== next.date ||
        cur.lat !== next.lat ||
        cur.lng !== next.lng ||
        cur.label !== next.label
      ) {
        return next;
      }
      return cur;
    });
  }, [date, place?.lat, place?.lng, label]);

  // ---------------- React to plan changes: cancel+start and fetch weather ----------------
  const [wx, setWx] = useState(null);

  useEffect(() => {
    if (!plan?.date) return; // require a date
    // You may allow no-place searches; if you require place, also check lat/lng
    const havePlace = typeof plan.lat === "number" && typeof plan.lng === "number";

    const prev = prevPlanRef.current;
    const placeChanged = prev.lat !== plan.lat || prev.lng !== plan.lng;
    const dateChanged  = prev.date !== plan.date;

    // If nothing material changed, skip work
    if (!placeChanged && !dateChanged) return;

    // ---- Circuit management ----
    (async () => {
      try {
        // Cancel the previous circuit (local-only: we don't care if server doesn’t have it)
        await cancel(prev.circuitId, /*localOnly=*/true);
      } catch { /* ignore */ }

      // Clear weather when place changes to avoid stale city/temps
      if (placeChanged) setWx(null);

      // Start a new circuit (allow place-less searches if desired)
      const startParams = havePlace
        ? { date: plan.date, place: { lat: plan.lat, lng: plan.lng } }
        : { date: plan.date };

      await start(startParams);
    })();

    // ---- Weather fetch w/ race protection ----
    if (havePlace) {
      getWeather({ lat: plan.lat, lng: plan.lng, date: plan.date })
        .then((w) => {
          // Only set if response matches current plan (prevents races)
          const meta = w?.meta;
          if (meta && meta.lat === plan.lat && meta.lng === plan.lng && meta.date === plan.date) {
            setWx(w);
          }
        })
        .catch(() => { /* silent */ })
        .finally(() => {
          // Track the last plan we acted on
          prevPlanRef.current = { lat: plan.lat, lng: plan.lng, date: plan.date };
        });
    } else {
      // No place → still advance the prev tracker so date changes don’t loop
      prevPlanRef.current = { lat: plan.lat, lng: plan.lng, date: plan.date };
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [plan?.date, plan?.lat, plan?.lng]);

  // ---------------- Render ----------------
  return (
    <div className="p-4">
      {/* Planner drives plan; pass current plan + callback */}
      <PlannerBar
        userId="demo"
        date={plan?.date}
        place={plan?.lat && plan?.lng ? { lat: plan.lat, lng: plan.lng } : null}
        label={plan?.label || ""}
        onPlanChange={(next) => {
          // next is expected to be { date, place?:{lat,lng}, label? }
          if (next?.date && next.date !== date) setDate(next.date);
          if (next?.place) {
            const { lat, lng } = next.place;
            if (!place || place.lat !== lat || place.lng !== lng) setPlace({ lat, lng });
          }
          if (typeof next?.label === "string" && next.label !== label) setLabel(next.label);
          // setPlan happens via prefs-sync effect above
        }}
        // If you set state.chooseLocation=true when navigating here, open the picker:
        openPickerOnMount={state?.chooseLocation === true}
      />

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
      {status === "running" && (  /* ← was 'ready'; useCircuit reports 'running' */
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
        {items.map((s) => <SuggestionCard key={s.id} item={s} />)}
      </div>
    </div>
  );
}

