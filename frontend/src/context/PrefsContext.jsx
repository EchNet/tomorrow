// src/context/PrefsContext.jsx
import React from "react";

const KEY = "tomorrow:prefs";

function load() {
  try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; }
}
function save(next) {
  try { localStorage.setItem(KEY, JSON.stringify(next)); } catch {}
}

const PrefsContext = React.createContext(null);

export function PrefsProvider({ children }) {
  const initial = load();
  // date defaults to tomorrow if unset
  const tomorrow = (() => { const d = new Date(); d.setDate(d.getDate() + 1); return d.toISOString().slice(0,10); })();

  const [date, setDate]   = React.useState(initial.date || tomorrow);
  const [place, setPlace] = React.useState(initial.place || null); // {lat,lng} or null
  const [label, setLabel] = React.useState(initial.label || "");

  // persist on change
  React.useEffect(() => { save({ date, place, label }); }, [date, place, label]);

  const value = React.useMemo(() => ({
    date, setDate,
    place, setPlace,
    label, setLabel,
  }), [date, place, label]);

  return <PrefsContext.Provider value={value}>{children}</PrefsContext.Provider>;
}

export function usePrefs() {
  const ctx = React.useContext(PrefsContext);
  if (!ctx) throw new Error("usePrefs must be used within <PrefsProvider>");
  return ctx;
}

