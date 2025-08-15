export default function WeatherBadge({ weather }) {
  const sum = (weather?.summary || '').toLowerCase();
  const temp = Number.isFinite(weather?.temp_c) ? `${weather.temp_c}°C` : null;

  let emoji = '☀️', cls = 'bg-amber-50 text-amber-700', label = 'Clear';
  if (sum.includes('rain')) { emoji = '🌧️'; cls = 'bg-blue-50 text-blue-700'; label = 'Rain'; }
  else if (sum.includes('snow')) { emoji = '❄️'; cls = 'bg-cyan-50 text-cyan-700'; label = 'Snow'; }
  else if (sum.includes('cloud')) { emoji = '⛅'; cls = 'bg-slate-50 text-slate-700'; label = 'Clouds'; }

  return (
    <span className={`px-2 py-1 rounded-md text-sm inline-flex items-center gap-1 ${cls}`}>
      <span>{emoji}</span>
      <span>{label}{temp ? ` · ${temp}` : ''}</span>
    </span>
  );
}
