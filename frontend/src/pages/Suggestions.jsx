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
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
      <header className="sticky top-0 z-20 bg-white/70 backdrop-blur border-b">
        <div className="max-w-4xl mx-auto px-4 py-3">
          <h1 className="text-xl font-semibold">Tomorrow</h1>
          <p className="text-xs text-slate-500">
            Pick a date & location — get smart suggestions
          </p>
        </div>
        <div className="max-w-4xl mx-auto px-4 pb-3">
          <PlannerBar userId="demo" onSuggestions={setItems} />
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-6">
        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <CardSkeleton /><CardSkeleton /><CardSkeleton /><CardSkeleton />
          </div>
        ) : items?.length ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {items.filter(Boolean).map((it) => (
              <SuggestionCard key={it.id} item={it} onLike={()=>{}} onDislike={()=>{}} />
            ))}
          </div>
        ) : (
          <EmptyState />
        )}
      </main>
    </div>
  );
}

function EmptyState() {
  return (
    <div className="flex flex-col items-center gap-2 text-slate-500 py-16">
      <div className="text-5xl">🧭</div>
      <div className="font-medium">No suggestions yet</div>
      <div className="text-sm">Adjust date/location or preferences and try again.</div>
    </div>
  );
}

function CardSkeleton() {
  return (
    <div className="rounded-2xl border bg-white shadow-sm p-4 animate-pulse">
      <div className="h-5 w-40 bg-slate-200 rounded mb-2" />
      <div className="h-4 w-24 bg-slate-200 rounded mb-4" />
      <div className="flex gap-2 mb-4">
        <div className="h-6 w-20 bg-slate-200 rounded-full" />
        <div className="h-6 w-16 bg-slate-200 rounded-full" />
      </div>
      <div className="h-9 bg-slate-200 rounded" />
    </div>
  );
}
