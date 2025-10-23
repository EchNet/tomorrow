/// context/ApiContext.js
import React, { createContext, useCallback, useContext } from "react";
import { useAuth } from "./AuthContext";

const API_BASE = (import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/, "");

const ApiContext = createContext(null);

export const ApiProvider = ({ children }) => {
  const { idToken } = useAuth();

  const jfetch = useCallback(async (path, options = {}) => {
    const allow404 = options.allow404;
    if (allow404) delete options.allow404;

    const DEFAULT_HEADERS = { "Content-Type": "application/json" };
    let headers = { ...DEFAULT_HEADERS };
    if (options.headers) {
      headers = { ...headers, ...options.headers };
      delete options.headers;
    }

    const token = localStorage.getItem("idToken");
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

    if (allow404 && response.status === 404) return null;
    if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
    return response.json();
  }, [idToken]);

  const getUserProfile = useCallback(async () => {
    if (idToken) return await jfetch("/profile");
    return null;
  }, [idToken, jfetch]);

  const createCircuit = useCallback(async ({ lat, lng, date }) => {
    const payload = { lat, lng, date };
    const { circuit_id } = await jfetch("/circuit", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return circuit_id;
  }, [jfetch]);

  const cancelCircuit = useCallback(async ({ circuitId }) => {
    return jfetch(`/circuit/${circuitId}`, { method: "DELETE" });
  }, [jfetch]);

  const getNextQuestion = useCallback(async () => {
    try {
      return await jfetch("/questions/next", { allow404: true });
    } catch (err) {
      console.error("Error fetching next question:", err);
      return null;
    }
  }, [jfetch]);

  const submitAnswer = useCallback(async ({ question, answer }) => {
    const payload = {
      question_id: question.id,
      question_text: question.text,
      answer_id: answer.id,
      answer_text: answer.text
    };
    try {
      return await jfetch("/questions/answer", {
        method: "POST",
        body: JSON.stringify(payload),
      });
    } catch (err) {
      console.error("Error submitting answer:", err);
      throw err;
    }
  }, [jfetch]);

  return (
    <ApiContext.Provider
      value={{
        getUserProfile,
        createCircuit,
        cancelCircuit,
        getNextQuestion,
        submitAnswer,
      }}
    >
      {children}
    </ApiContext.Provider>
  );
};

export const useApi = () => useContext(ApiContext);
