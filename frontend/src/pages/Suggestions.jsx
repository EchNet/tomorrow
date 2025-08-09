// frontend/src/pages/Suggestions.jsx
import { useEffect, useState } from "react";
import PlannerBar from "../components/PlannerBar";
import { getSuggestions } from "../lib/api";
import SuggestionCard from "../components/SuggestionCard";

export default function Suggestions() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  async function loadInitial() {
    try {
      setLoading(true);
      // fallback: request with explicit coords if no plan saved yet
      const d = new Date(); d.setDate(d.getDate() + 1);
      const list = await getSuggestions({
        user_id: "demo",
        date: d.toISOString().slice(0,10),
        lat: 49.6116, lng: 6.1319
      });
      setItems(list);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { loadInitial(); }, []);

  return (
    <div className="max-w-3xl mx-auto p-4 space-y-4">
      <PlannerBar userId="demo" onSuggestions={setItems} />
      {loading ? <div>Loading…</div> : (
        <div className="grid gap-3">
          {items.map(it => (
            <SuggestionCard key={it.id} item={it} />
          ))}
        </div>
      )}
    </div>
  );
}

