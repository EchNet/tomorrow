// components/QuestionForm.jsx
import React, { useState } from "react";

/**
 * Renders question text with {{ answer }} placeholders as clickable buttons.
 * If none exist, shows a text input instead.
 *
 * onAnswer receives an object:
 *   { id: number, text: string }
 */

export function QuestionForm({ text, onAnswer }) {
  const [freeText, setFreeText] = useState("");

  // Parse question text
  const parts = [];
  const regex = /{{(.*?)}}/g;
  let lastIndex = 0;
  let match;
  let answerCount = 0;

  while ((match = regex.exec(text)) !== null) {
    const [full, answerText] = match;
    const before = text.slice(lastIndex, match.index);
    if (before) parts.push({ type: "text", value: before });
    answerCount += 1;
    parts.push({ type: "answer", value: answerText.trim(), answerId: answerCount });
    lastIndex = regex.lastIndex;
  }
  if (lastIndex < text.length) {
    parts.push({ type: "text", value: text.slice(lastIndex) });
  }

  const hasAnswers = answerCount > 0;

  return (
    <div className="w-full flex flex-col items-center gap-4 text-lg leading-relaxed text-gray-800">
      {/* Question body */}
      <div className="flex flex-wrap justify-center gap-3 text-center">
        {parts.map((p, i) =>
          p.type === "text" ? (
            <span key={i}>{p.value}</span>
          ) : (
            <button
              key={i}
              onClick={() => onAnswer({ id: i + 1, text })}
              className="
                inline-block align-baseline
                mx-1 px-3 py-1
                rounded-full border border-blue-300
                bg-blue-50 text-blue-700
                hover:bg-blue-100 hover:border-blue-400
                transition-colors
                text-base font-medium
              "
            >
              {p.value}
            </button>
          ))}
      </div>

      {/* Free-text fallback */}
      {!hasAnswers && (
        <div className="flex items-center gap-2 mt-4">
          <input
            type="text"
            value={freeText}
            onChange={(e) => setFreeText(e.target.value)}
            placeholder="Type your answer..."
            className="px-4 py-2 border rounded-lg w-64 focus:outline-none focus:ring-2 focus:ring-blue-400"
          />
          <button
            onClick={() => {
              if (freeText.trim()) onAnswer({ id: 0, text: freeText.trim() });
            }}
            className="px-5 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-full shadow transition"
          >
            Submit
          </button>
        </div>
      )}
    </div>
  );
}

