// frontend/src/components/SuggestionCard.jsx
import React from 'react';

export default function SuggestionCard({ activity, onLike, onDislike }) {
  return (
    <div className="border rounded-lg p-4 shadow-md mb-4">
      <h3 className="text-lg font-semibold mb-2">{activity.title}</h3>
      <p className="text-sm text-gray-600 mb-4">
        {activity.time} | {activity.cost} | {activity.category}
      </p>
      <div className="flex justify-between">
        <button
          onClick={() => onDislike(activity.id)}
          className="px-4 py-2 bg-red-500 text-white rounded"
        >
          👎
        </button>
        <button
          onClick={() => onLike(activity.id)}
          className="px-4 py-2 bg-green-500 text-white rounded"
        >
          ❤️
        </button>
      </div>
    </div>
  );
}
