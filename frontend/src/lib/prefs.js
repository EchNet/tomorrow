// src/lib/prefs.js
export const loadPrefs = () => {
  try { return JSON.parse(localStorage.getItem("tomorrow:prefs")) || {}; }
  catch { return {}; }
};
export const savePrefs = (prefs) => {
  try {
    const cur = loadPrefs();
    localStorage.setItem("tomorrow:prefs", JSON.stringify({ ...cur, ...prefs }));
  } catch {}
};

