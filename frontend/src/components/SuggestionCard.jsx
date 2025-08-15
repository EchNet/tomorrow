// frontend/src/components/SuggestionCard.jsx
import React from "react";

import WeatherBadge from "./WeatherBadge";

export default function SuggestionCard({ activity, item, onLike, onDislike }) {
  const a = activity ?? item;
  if (!a) return null;

  const title = typeof a.title === "string" ? a.title : a.title?.en || "Untitled";
  const cost = a.cost ?? "-";
  const category = a.category ?? a.type ?? "-";
  const time = a.time ?? a.open?.window ?? (a.open?.open_now ? "Open now" : "");
  const distance =
    typeof a.distance_m === "number" ? `${(a.distance_m / 1000).toFixed(1)} km` : null;

  return (
    <div className="bg-white rounded-xl shadow-md hover:shadow-lg transition-shadow duration-200 p-5 border border-gray-100">
      {/* Title */}
      <h3 className="text-xl font-semibold text-gray-800 mb-3">
        {title}
      </h3>

      {/* Details row */}
      <div className="flex flex-wrap gap-3 text-sm text-gray-500 mb-4">
        {time && (
          <span className="px-2 py-1 bg-blue-50 text-blue-700 rounded-md">
            {time}
          </span>
        )}
        {cost && (
          <span className="px-2 py-1 bg-green-50 text-green-700 rounded-md">
            {cost}
          </span>
        )}
        {category && (
          <span className="px-2 py-1 bg-purple-50 text-purple-700 rounded-md">
            {category}
          </span>
        )}
        <WeatherBadge weather={item?.weather || activity?.weather} />
      </div>

      {/* Action buttons */}
      <div className="flex justify-end gap-3">
        <button
          onClick={() => onDislike(activity.id)}
          className="flex items-center gap-1 px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg shadow-sm transition-colors"
        >
          👎 <span className="hidden sm:inline">Skip</span>
        </button>
        <button
          onClick={() => onLike(activity.id)}
          className="flex items-center gap-1 px-4 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg shadow-sm transition-colors"
        >
          ❤️ <span className="hidden sm:inline">Like</span>
        </button>
      </div>
    </div>
  );
}
