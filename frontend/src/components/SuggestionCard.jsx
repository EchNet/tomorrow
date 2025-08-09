// frontend/src/components/SuggestionCard.jsx
import React from "react";

export default function SuggestionCard({ activity, item, onLike, onDislike }) {
  const a = activity ?? item;                 // accept either prop
  if (!a) return null;

  const title = typeof a.title === "string" ? a.title : a.title?.en || "Untitled";
  const cost = a.cost ?? "-";
  const category = a.category ?? a.type ?? "-";
  const time = a.time ?? a.open?.window ?? (a.open?.open_now ? "Open now" : "");
  const distance =
    typeof a.distance_m === "number" ? `${(a.distance_m / 1000).toFixed(1)} km` : "";

  return (
    <div className="border rounded-lg p-4 shadow-md mb-4 bg-white">
      <h3 className="text-lg font-semibold mb-2">{title}</h3>
      <p className="text-sm text-gray-600 mb-2">
        {[time, cost, category, distance].filter(Boolean).join(" | ")}
      </p>

      {!!a.reason?.length && (
        <div className="flex flex-wrap gap-2 mb-3">
          {a.reason.map((r, i) => (
            <span key={i} className="text-xs bg-gray-100 rounded-full px-2 py-1">
              {r}
            </span>
          ))}
        </div>
      )}

      <div className="flex justify-between">
        <button
          onClick={() => onDislike?.(a.id)}
          className="px-4 py-2 bg-red-500 text-white rounded"
        >
          👎
        </button>
        <button
          onClick={() => onLike?.(a.id)}
          className="px-4 py-2 bg-green-500 text-white rounded"
        >
          ❤️
        </button>
      </div>
    </div>
  );
}

