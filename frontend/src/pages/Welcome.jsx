import React from "react";
import { Link, useSearchParams } from "react-router-dom";
import { reverseGeocode } from "../lib/api";
import { usePrefs } from "../context/PrefsContext.jsx";

export default function Welcome() {
  const { date, setDate, place, setPlace, label, setLabel } = usePrefs();
  const [useLocation, setUseLocation] = React.useState(!!place);
  const [loadingLoc, setLoadingLoc] = React.useState(false);
  const [locError, setLocError] = React.useState(null);

  const coords = place;
  const canProceed = date && (!useLocation || !!coords);

  const onUseLocation = () => {
    setUseLocation(true);
    setLocError(null);
    if (!navigator.geolocation) { setLocError("Geolocation unavailable."); return; }
    setLoadingLoc(true);
    navigator.geolocation.getCurrentPosition(async (pos) => {
      try {
        const c = { lat: +pos.coords.latitude, lng: +pos.coords.longitude };
        setCoords(c);
        try {
          const res = await reverseGeocode(c);
          const name = typeof res === "string" ? res : (res?.label || "");
          setLabel(name || `${c.lat.toFixed(3)}, ${c.lng.toFixed(3)}`);
        } catch {
          setLabel(`${c.lat.toFixed(3)}, ${c.lng.toFixed(3)}`);
        }
      } finally { setLoadingLoc(false); }
    }, (err) => { setLoadingLoc(false); setLocError(err?.message || "Failed to get location."); },
    { enableHighAccuracy:false, maximumAge:60000, timeout:10000 });
  };

  const usingText =
    useLocation && coords ? `Using: ${label || `${coords.lat.toFixed(3)}, ${coords.lng.toFixed(3)}`}` :
    useLocation && loadingLoc ? "Locating…" :
    useLocation && locError ? `Location error: ${locError}` : "";

  // Build link state + URL query so Ideas can restore either way
  const linkState = useLocation && coords ? { date, place: coords } : { date };
  const query = new URLSearchParams({ date });
  if (coords) { query.set("lat", String(coords.lat)); query.set("lng", String(coords.lng)); }

  return (
    <div className="max-w-screen-lg mx-auto px-4">
      <div className="py-6 text-center">
        <h2 className="text-2xl font-semibold mb-2">Don't stop thinking about tomorrow</h2>
        <p className="text-gray-600 mt-4 mb-8">Our ideas get better the more we get to know you.</p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mb-5">

          <input type="date" value={date} onChange={(e) => setDate(e.target.value)}
                 className="px-3 py-2 rounded-full border" />

          <button
            onClick={onUseLocation}
            className={`px-4 py-2 rounded-full border ${useLocation ? "bg-gray-200 text-gray-800" : "bg-white hover:bg-gray-50"}`}
            type="button"
            title="Use current device location"
          >
            {useLocation ? (usingText || "Location enabled") : "Use current location"}
          </button>

          {/* Choose a different place path */}
          <Link to={`/ideas?${query.toString()}`} state={{ date, chooseLocation: true }}
                className="px-4 py-2 rounded-full border bg-white hover:bg-gray-50"
                title="Pick a different location">
            Choose location…
          </Link>

          {/* Start with current or no location */}
          <Link
            to={canProceed ? `/ideas?${query.toString()}` : "#"}
            onClick={(e) => { if (!canProceed) e.preventDefault(); }}
            className={`px-5 py-2 rounded-full font-medium text-white ${canProceed ? "bg-blue-600 hover:bg-blue-700" : "bg-blue-300 cursor-not-allowed"}`}
            title={canProceed ? "Get ideas" : "Select a date and/or allow location first"}
          >
            Get ideas!
          </Link>
        </div>

        <div className="text-sm text-gray-600">
          <span className="mr-2">Recently saved:</span>
          <Link to="/saved" className="underline">see your list</Link>
        </div>
      </div>
    </div>
  );
}

