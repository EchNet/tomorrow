// pages/Welcome.jsx
import React, { useEffect, useState, useCallback } from "react";
import { useApi } from "../context/ApiContext";
import { QuestionForm } from "../components/QuestionForm";

export default function Welcome() {
  const { getNextQuestion, submitAnswer } = useApi();
  const [question, setQuestion] = useState(null);  // { id: integer, text: string }
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Unified fetch logic
  const loadNextQuestion = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const q = await getNextQuestion();
      setQuestion(q);
    } catch (err) {
      setError(err.message || "Failed to load profile");
    } finally {
      setLoading(false);
    }
  }, [getNextQuestion]);

  // Initial load
  useEffect(() => {
    loadNextQuestion();
  }, [loadNextQuestion]);

  // Answer handler
  const handleAnswer = async (answer) => {
    try {
      submitAnswer({ question, answer });
    } catch (err) {
      setError(err.message || "Failed to submit answer");
    }
    await loadNextQuestion();
  };

  if (error) {
    return (
      <div className="p-6 text-center text-red-600">
        Error loading profile: {error}
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64 text-gray-500">
        Loading…
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center justify-center text-center px-6 py-16 space-y-8">
      {/* Header */}
      <div className="max-w-2xl">
        <p className="text-gray-500 text-lg italic mb-3">
          The more we know about you, the better our ideas are.
        </p>

        {question ? (
          <div className="bg-white/60 backdrop-blur-md rounded-2xl shadow-sm p-8 border border-gray-100">
            <QuestionForm text={question.text} onAnswer={handleAnswer} />
          </div>
        ) : (
          <div className="bg-white/60 backdrop-blur-md rounded-2xl shadow-sm p-8 border border-gray-100">
            <p className="text-gray-700 text-lg mb-6">
              Thanks! We’ve learned enough about you for now.
            </p>
          </div>
        )}
      </div>

      {/* Get Ideas button (always visible) */}
      <button
        onClick={() => (window.location.href = "/ideas")}
        className="px-8 py-3 bg-blue-600 hover:bg-blue-700 text-white text-lg rounded-full shadow-md transition-transform hover:scale-105"
      >
        Get Ideas!
      </button>
    </div>
  );
}
