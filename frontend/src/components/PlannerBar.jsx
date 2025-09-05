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
  const dateSaveSeq = useRef(0);
  const [saving, setSaving] = useState(false);

  const hasLoc = coordsRef.current.lat != null && coordsRef.current.lng != null;
  const typeaheadPlaceholder = hasLoc ? "New place" : "Search for a place…";

  const browserTZ = () => Intl.DateTimeFormat().resolvedOptions().timeZone;
  const ymd = (d) =>
    `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const tomorrowYMDInBrowserTZ = () => {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    return ymd(d); // local (browser) TZ
  };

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
    let dateSet = false;
    (async () => {
      const p = await getPlanMaybe(userId); // 404 -> null
      if (canceled) return;

      if (p) {
        coordsRef.current = { lat: p.lat, lng: p.lng };
        setLocLabel(p.label || "Your area");
        await ensureNonStaleDate(p); // sets date and emits; may bump
        dateSet = true;
      }
    })().catch((e) => {
      console.error("plan hydrate failed:", e);
    });
    if (!dateSet) {
      setLocLabel("No location set");
      const tz = browserTZ()
      tzRef.current = tz;
      setDate(tomorrowYMDInBrowserTZ());  // UI default; not persisted yet
    }
    return () => { canceled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="flex flex-wrap items-end gap-6 p-3 bg-white/70 rounded-2xl border">
      <div className="text-sm">
        <div className="font-medium">Plan for</div>
        <input
          type="date"
          className="border border-gray-300 rounded-lg px-3 h-10 text-sm"
          value={date}
          onChange={async (e) => {
            const next = e.target.value;
            setDate(next);

            const { lat, lng } = coordsRef.current;
            if (lat == null || lng == null) return; // no location yet → nothing to save

            setSaving(true);
            const my = ++dateSaveSeq.current;
            try {
              const saved = await postPlan({ user_id: userId, date: next, lat, lng, label: locLabel });
              if (dateSaveSeq.current === my) emit(saved); // page will refetch on plan change
            } finally {
              if (dateSaveSeq.current === my) setSaving(false);
            }
          }}
          disabled={!tzRef.current}
        />
      </div>
      <div className="text-sm">
        <div className="font-medium mb-1">Location</div>
        <div className="flex flex-wrap items-center gap-3">
          {/* location chip (left of input) */}
          <span
            className={
              "inline-flex items-center gap-1 h-10 px-3 rounded-lg border text-sm " +
              (hasLoc
                ? "bg-gray-100 text-gray-800 border-gray-200"
                : "bg-gray-50 text-gray-500 border-dashed border-gray-300")
            }
            title={hasLoc ? "Current location" : "No location set"}
          >
            <span aria-hidden>📍</span>
            <span className="whitespace-nowrap">
              {hasLoc ? (locLabel || "Your area") : "No location set"}
            </span>
          </span>

          {/* typeahead input */}
          <LocationTypeahead
            biasLat={coordsRef.current.lat}
            biasLng={coordsRef.current.lng}
            placeholder={typeaheadPlaceholder}
            inputClassName="w-80 md:w-[28rem]"  // consistent size, tweak as you like
            onSelect={async (place) => {
              await savePlanWithTz({
                lat: place.lat,
                lng: place.lng,
                label: place.label || place.name,
              });
            }}
          />

          {/* inline 'Use my location' */}
          <button
            onClick={useBrowserLocation}
            disabled={busy}
            className="h-10 px-3 rounded-lg bg-gray-200 hover:bg-gray-300 text-sm whitespace-nowrap disabled:opacity-50"
            title="Detect your current location"
          >
            Use my location
          </button>
        </div>
      </div>
    </div>
  );
}

