// frontend/src/components/SuggestionCard.jsx
import React from "react";

const iconFor = (type) => {
  const map = { map:"🗺️", safety:"⚠️", tickets:"🎟️", info:"ℹ️", food:"🍽️", parking:"🅿️", rules:"📜", trail:"🌲" };
  return map[type] || "🔗";
};

const fmtWhen = (iso) => { try { return new Date(iso).toLocaleString(); } catch { return iso || ""; } };

export default function SuggestionCard({ activity, item, onLike, onDislike }) {
  const a = item ?? activity;
  if (!a) return null;

  const title = typeof a.title === "string" ? a.title : a.title?.en || "Untitled";
  const desc  = a.description || "";
  const where = a.where?.name || a.name || "";
  const when = a.when || a.time || "";
  const score = typeof a.score === "number" ? a.score.toFixed(2) : a.score_explain?.score?.toFixed?.(2);
  const reasons = a.reasons || a.reason || [];
  const urls = Array.isArray(a.urls) ? a.urls : [];
  const distance = typeof a.distance_m === "number" ? `${(a.distance_m/1000).toFixed(1)} km` : null;

  return (
    <div className="bg-white rounded-xl shadow-md hover:shadow-lg transition-shadow duration-200 p-5 border border-gray-100">
      <h3 className="text-xl font-semibold text-gray-800 mb-2">{title}</h3>
      {!!desc && <p className="text-gray-700 text-sm mb-2">{desc}</p>}

      <div className="flex flex-wrap gap-3 text-sm text-gray-600 mb-3">
        {where && <span>📍 {where}</span>}
        {when && <span>• 🕒 {fmtWhen(when)}</span>}
        {distance && <span>• {distance}</span>}
        {score && <span className="ml-auto text-xs px-2 py-0.5 rounded bg-gray-100">score {score}</span>}
      </div>

      {Array.isArray(reasons) && reasons.length > 0 && (
        <ul className="mt-1 mb-3 text-sm list-disc pl-5">
          {reasons.map((r, i) => <li key={i}>{r}</li>)}
        </ul>
      )}

      {urls.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-2">
          {urls.map((u, i) => (
            <a key={i} href={u.href} target="_blank" rel="noreferrer"
               className="inline-flex items-center gap-1 text-sm px-2 py-1 rounded bg-gray-100 hover:bg-gray-200">
              <span>{iconFor(u.type)}</span>
              <span>{u.title || u.type}</span>
            </a>
          ))}
        </div>
      )}

      {(onLike || onDislike) && (
        <div className="mt-4 flex gap-2">
          {onDislike && (
            <button onClick={() => onDislike(a.id)}
              className="flex items-center gap-1 px-4 py-2 bg-red-500 hover:bg-red-600 text-white rounded-lg shadow-sm transition-colors">
              👎 <span className="hidden sm:inline">Skip</span>
            </button>
          )}
          {onLike && (
            <button onClick={() => onLike(a.id)}
              className="flex items-center gap-1 px-4 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg shadow-sm transition-colors">
              ❤️ <span className="hidden sm:inline">Like</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}
