import { useEffect, useState } from "react";
import useCircuit from "../context/useCircuit";

export default function QuickCircuitTest() {
  const { status, items, start, cancel } = useCircuit();
  const [date, setDate] = useState("2025-09-05");
  const [place, setPlace] = useState({ lat: 42.361145, lng: -71.057083 })
  const [prefs, setPrefs] = useState({ category: "outdoors" });

  useEffect(() => { start({ date, place, prefs }); /* initial */ }, []);

  return (
    <div style={{border:"1px solid #ccc", padding:12, borderRadius:8}}>
      <h4>QuickCircuitTest</h4>
      <div style={{display:"grid", gap:8, maxWidth:420}}>
        <input value={date} onChange={e=>setDate(e.target.value)} />
        <button onClick={()=>start({ date, place, prefs })}>Start</button>
        {status==="running" && <button onClick={()=>cancel()}>Cancel</button>}
        <div>Status: <b>{status}</b></div>
      </div>
      <ul>{items.map((r,i)=>(
        <li key={i}><em>{r.provider}</em>: {r.item.id} (score {r.item.score})</li>
      ))}</ul>
      {status==="done" && <div>That’s all.</div>}
    </div>
  );
}
