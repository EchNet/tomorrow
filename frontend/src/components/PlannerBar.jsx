import { useState } from "react";
import { postPlan, getSuggestions } from "../lib/api";

export default function PlannerBar({ userId = "demo", onSuggestions, onPlanChange, onUpdate }) {
  const [date, setDate] = useState(() => {
    const d = new Date(); d.setDate(d.getDate() + 1);
    return d.toISOString().slice(0, 10); // YYYY-MM-DD
  });
  const [lat, setLat] = useState(49.6116);   // Luxembourg City center
  const [lng, setLng] = useState(6.1319);
  const [prefs, setPrefs] = useState({
    indoor: true, outdoor: true, cost: "$$", time: "2-4h",
    tags: ["coffee","museum","park"]
  });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const toggleTag = (t) =>
    setPrefs(p => ({ ...p, tags: p.tags.includes(t) ? p.tags.filter(x=>x!==t) : [...p.tags, t] }));

  async function updatePlan() {
    setBusy(true); setErr("");
    const plan = { user_id: userId, date, lat: +lat, lng: +lng, prefs };
    try {
      await postPlan(plan);
      onPlanChange?.({ date, lat: +lat, lng: +lng, prefs });
      const list = await getSuggestions({ user_id: userId, date, lat: +lat, lng: +lng });
      onSuggestions(list);
      await onUpdate?.({ date, lat: +lat, lng: +lng, prefs });
    } catch (e) {
      setErr(e.message || "Failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="w-full rounded-2xl border bg-white shadow-sm p-4">
      <div className="flex flex-wrap gap-3 items-end">
        <label className="flex flex-col">
          <span className="text-xs text-gray-500">Date</span>
          <input type="date" className="border rounded px-2 py-1" value={date} onChange={e=>setDate(e.target.value)} />
        </label>

        <label className="flex flex-col">
          <span className="text-xs text-gray-500">Lat</span>
          <input className="border rounded px-2 py-1 w-32" value={lat} onChange={e=>setLat(e.target.value)} />
        </label>

        <label className="flex flex-col">
          <span className="text-xs text-gray-500">Lng</span>
          <input className="border rounded px-2 py-1 w-32" value={lng} onChange={e=>setLng(e.target.value)} />
        </label>

        <div className="flex gap-2 items-center">
          <label className="flex items-center gap-1 text-sm">
            <input type="checkbox" checked={prefs.indoor} onChange={e=>setPrefs(p=>({ ...p, indoor: e.target.checked }))} />
            Indoor
          </label>
          <label className="flex items-center gap-1 text-sm">
            <input type="checkbox" checked={prefs.outdoor} onChange={e=>setPrefs(p=>({ ...p, outdoor: e.target.checked }))} />
            Outdoor
          </label>
          <select className="border rounded px-2 py-1 text-sm" value={prefs.cost} onChange={e=>setPrefs(p=>({ ...p, cost: e.target.value }))}>
            <option>$</option><option>$$</option><option>$$$</option>
          </select>
          <select className="border rounded px-2 py-1 text-sm" value={prefs.time} onChange={e=>setPrefs(p=>({ ...p, time: e.target.value }))}>
            <option>≤2h</option><option>2-4h</option><option>4-6h</option>
          </select>
        </div>

        <div className="flex gap-2 flex-wrap">
          {["coffee","museum","park","art","books","music","scenic"].map(tag => (
            <button key={tag}
              className={`px-3 py-1 rounded-full border text-sm ${prefs.tags.includes(tag) ? "bg-black text-white" : "bg-white"}`}
              onClick={() => toggleTag(tag)}>
              {tag}
            </button>
          ))}
        </div>

        <button onClick={updatePlan} disabled={busy}
          className="ml-auto px-4 py-2 rounded-xl bg-black text-white disabled:opacity-50">
          {busy ? "Updating..." : "Update"}
        </button>
      </div>
      {err && <div className="text-red-600 text-sm mt-2">{err}</div>}
    </div>
  );
}
