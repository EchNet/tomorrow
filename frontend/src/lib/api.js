// frontend/src/lib/api.js
const API_BASE = (import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/, "");

async function jfetch(path, opts = {}) {
  const allow404 = opts.allow404;
  if (allow404) delete opts.allow404;
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(opts.headers || {}) },
    ...opts,
  });
  if (allow404 && res.status === 404) return null;
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export const createCircuit = async ({ lat, lng, date }) => {
  const payload = { lat, lng, date };
  const { circuit_id } = jfetch("/circuit", { method: "POST", body: JSON.stringify(payload) });
  return circuit_id
};

export const cancelCircuit = async ({ circuitId }) => {
  return jfetch(`/circuit/${circuitId}`, { method: "DELETE" });
};

export const reverseGeocode = ({ lat, lng }) =>
  jfetch(`/geocode/reverse?lat=${encodeURIComponent(lat)}&lng=${encodeURIComponent(lng)}`);

export const searchPlaces = ({ input, lat, lng }) =>
  jfetch(`/places/autocomplete?input=${encodeURIComponent(input)}${lat!=null&&lng!=null?`&lat=${lat}&lng=${lng}`:""}`);

export const resolvePlace = (place_id) =>
  jfetch(`/places/resolve?place_id=${encodeURIComponent(place_id)}`);

export const getPlan = (user_id) =>
  jfetch(`/plan?user_id=${encodeURIComponent(user_id)}`);

export const getPlanMaybe = (user_id) =>
  jfetch(`/plan?user_id=${encodeURIComponent(user_id)}`, { allow404: 1 });

export const postPlan = (payload) =>
  jfetch(`/plan`, { method: "POST", body: JSON.stringify(payload) });

export const getTimezone = ({ lat, lng }) =>
  jfetch(`/timezone?lat=${encodeURIComponent(lat)}&lng=${encodeURIComponent(lng)}`);

export const getWeather = ({ lat, lng, date }) =>
  jfetch(`/weather?lat=${encodeURIComponent(lat)}&lng=${encodeURIComponent(lng)}&date=${encodeURIComponent(date || "")}`);
