// context/ApiContext.js
import React, { createContext, useCallback, useContext } from "react";
import { useAuth } from "./AuthContext";

const API_BASE = (import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/, "");

const ApiContext = createContext(null);

export const ApiProvider = ({ children }) => {
  const { idToken } = useAuth();

  const jfetch = useCallback(async (path, options = {}) => {
    const allow404 = options.allow404;
    if (allow404) delete options.allow404;

    const DEFAULT_HEADERS = { "Content-Type": "application/json", }
    const headers = { ...DEFAULT_HEADERS };
    if (options.headers) {
      headers = { ...headers, headers: options.headers };
      delete options.headers;
    }

    const token = localStorage.getItem("idToken");
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

    if (allow404 && response.status === 404) {
      return null;
    }
    if (!response.ok) {
      throw new Error(`${response.status} ${response.statusText}`);
    }
    return response.json();
  }, [idToken]);

  const getUserProfile = useCallback(async () => {
    if (idToken) {
      return await jfetch("/api/auth/me");
    }
    else {
      return null;
    }
  }, [ idToken, jfetch ]);

  const createCircuit = useCallback(async ({ lat, lng, date }) => {
    const payload = { lat, lng, date };
    const { circuit_id } = await jfetch("/circuit", { method: "POST", body: JSON.stringify(payload) });
    return circuit_id
  }, [ jfetch ]);

  const cancelCircuit = useCallback(async ({ circuitId }) => {
    return jfetch(`/circuit/${circuitId}`, { method: "DELETE" });
  }, [ jfetch ]);

  return (
    <ApiContext.Provider
      value={{ getUserProfile, createCircuit, cancelCircuit }}
    >
      {children}
    </ApiContext.Provider>
  );
}

export const useApi = () => useContext(ApiContext);

/***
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
***/
