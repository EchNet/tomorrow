import React, { useEffect, useRef, useState } from "react";
import { getPlanMaybe, postPlan, reverseGeocode, getTimezone } from "../lib/api";
import LocationTypeahead from "./LocationTypeahead";

export default function PlannerBar({ userId = "demo", onPlanChange }) {
  const [date, setDate] = useState("");            // empty until tz known
  const [locLabel, setLocLabel] = useState("No location set");
  const [busy, setBusy] = useState(false);
  const hydratedRef = useRef(false);
  const coordsRef = useRef({ lat: null, lng: null });
  const tzRef = useRef(null);                      // IANA TZ, e.g., "America/New_York"

  const emit = (plan) => {
    setLocLabel(plan.label || "Your area");
    onPlanChange && onPlanChange(plan);
  };

  async function computeTomorrowYMD(lat, lng) {
    const tz = await getTimezone({ lat, lng });
    tzRef.current = tz.timeZoneId;
    return tz.tomorrow_ymd; // "YYYY-MM-DD"
  }

  async function ensureNonStaleDate(plan) {
    // Use server to compute today in plan's tz, and bump if needed
    const tz = await getTimezone({ lat: plan.lat, lng: plan.lng });
    tzRef.current = tz.timeZoneId;
    const today = tz.today_ymd;
    if (!plan.date || plan.date <= today) {
      // bump to tomorrow (that tz) and persist once
      const bumped = { ...plan, date: tz.tomorrow_ymd };
      const saved = await postPlan(bumped);
      setDate(saved.date);
      emit(saved);
      return saved;
    } else {
      setDate(plan.date);
      emit(plan);
      return plan;
    }
  }

  async function savePlanWithTz({ lat, lng, label }) {
    setBusy(true);
    try {
      const tomorrow = await computeTomorrowYMD(lat, lng);
      const payload = { user_id: userId, date: tomorrow, lat, lng, label };
      const saved = await postPlan(payload);
      coordsRef.current = { lat: saved.lat, lng: saved.lng };
      setDate(saved.date);
      emit(saved);
    } finally {
      setBusy(false);
    }
  }

  async function useBrowserLocation() {
    setBusy(true);
    try {
      const pos = await new Promise((res, rej) =>
        navigator.geolocation.getCurrentPosition(res, rej, { timeout: 8000 })
      );
      const lat = +pos.coords.latitude.toFixed(6);
      const lng = +pos.coords.longitude.toFixed(6);
      const { label } = await reverseGeocode({ lat, lng });
      await savePlanWithTz({ lat, lng, label });
    } finally {
      setBusy(false);
    }
  }

  // Hydrate once: do not auto-geo; handle "no plan" as normal case
  useEffect(() => {
    if (hydratedRef.current) return;
    hydratedRef.current = true;

    let canceled = false;
    (async () => {
      const p = await getPlanMaybe(userId); // 404 -> null
      if (canceled) return;

      if (p) {
        coordsRef.current = { lat: p.lat, lng: p.lng };
        setLocLabel(p.label || "Your area");
        await ensureNonStaleDate(p); // sets date and emits; may bump
      } else {
        setLocLabel("No location set");
        setDate(""); // no tz yet => no default date
      }
    })().catch((e) => {
      console.error("plan hydrate failed:", e);
      setLocLabel("No location set");
      setDate("");
    });

    return () => { canceled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex flex-wrap gap-3 items-center p-3 bg-white/70 rounded-2xl border">
      <div className="text-sm">
        <div className="font-medium">Plan for</div>
        <input
          type="date"
          className="border rounded px-2 py-1 disabled:opacity-50"
          value={date}
          onChange={(e) => setDate(e.target.value)}
          disabled={!tzRef.current}                      // no tz => no date editing
          placeholder="Select a location"
        />
      </div>

      <div className="text-sm">
        <div className="font-medium mb-1">Location</div>
        <div className="flex items-center gap-2">
          <LocationTypeahead
            biasLat={coordsRef.current.lat}
            biasLng={coordsRef.current.lng}
            onSelect={async (place) => {
              await savePlanWithTz({
                lat: place.lat,
                lng: place.lng,
                label: place.label || place.name,
              });
            }}
            placeholder="Search a place…"
          />
          <span className="text-xs px-2 py-1 rounded bg-gray-100">
            {locLabel}
          </span>
        </div>
      </div>

      <div className="ml-auto flex gap-2">
        <button
          onClick={useBrowserLocation}
          className="px-3 py-2 rounded-lg bg-gray-200 hover:bg-gray-300"
          disabled={busy}
        >
          Use my location
        </button>

        <button
          onClick={() => {
            const { lat, lng } = coordsRef.current;
            if (lat == null || lng == null || !date) return;
            // user changed date manually; persist as-is (tz already known)
            postPlan({ user_id: userId, date, lat, lng, label: locLabel }).then(emit);
          }}
          className="px-3 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50"
          disabled={busy || coordsRef.current.lat == null || !date}
        >
          {busy ? "Updating..." : "Update plan"}
        </button>
      </div>
    </div>
  );
}

