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
  jfetch(`/plan`, { method: "POST", body: JSON.stringify(payload) });

export const getSuggestions = (params) => {
  const q = new URLSearchParams(params).toString();
  return jfetch(`/suggestions?${q}`);
};

export const getWeather = ({ lat, lng, date }) =>
  jfetch(`/weather?lat=${lat}&lng=${lng}&date=${date}`);
