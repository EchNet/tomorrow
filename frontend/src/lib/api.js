// frontend/src/lib/api.js
const BASE = import.meta.env.VITE_API_URL || "/";

async function jfetch(url, opts = {}) {
  const res = await fetch(`${BASE.replace(/\/$/, "")}${url}`, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export const postPlan = (payload) =>
  jfetch(`/api/plan`, { method: "POST", body: JSON.stringify(payload) });

// POST /api/suggestions with JSON -> returns { suggestions: [...] }
export const getSuggestions = async ({ date, lat, lng, user_id }) => {
  const body = { date, lat, lng };
  if (user_id) body.user_id = user_id;
  const data = await jfetch(`/api/suggestions`, {
    method: "POST",
    body: JSON.stringify(body),
  });
  return data?.suggestions || [];
};

// GET /weather?lat=&lng=&date=
export const getWeather = ({ lat, lng, date }) =>
  jfetch(`/api/weather?lat=${encodeURIComponent(lat)}&lng=${encodeURIComponent(lng)}&date=${encodeURIComponent(date || "")}`);
