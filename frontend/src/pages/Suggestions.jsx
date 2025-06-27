// frontend/src/pages/Suggestions.jsx
import React from 'react';
import { useTranslation } from 'react-i18next';
import SuggestionCard from '../components/SuggestionCard';

export default function Suggestions() {
  const { t } = useTranslation();
  const [activities, setActivities] = React.useState([]);
  const [index, setIndex] = React.useState(0);

  React.useEffect(() => {
    // TODO: fetch GET /suggestions?user_id=...
    setActivities([
      { id: '1', title: 'Sample Activity', time: '10am-12pm', cost: 'Free', category: 'Outdoors' }
    ]);
  }, []);

  const like = id => { /* TODO: POST /feedback */ };
  const dislike = id => { /* TODO: POST /feedback */ };
  const prev = () => setIndex(i => Math.max(0, i - 1));
  const next = () => setIndex(i => Math.min(activities.length - 1, i + 1));

  const current = activities[index];

  return (
    <div className="h-screen flex flex-col p-4">
      <header className="mb-4">
        <p>{t('yourPlans')}</p>
        {/* TODO: display location & weather */}
      </header>

      <div className="flex-1 overflow-auto">
        {current && (
          <SuggestionCard
            activity={current}
            onLike={() => like(current.id)}
            onDislike={() => dislike(current.id)}
          />
        )}
      </div>

      <footer className="flex justify-between mt-4">
        <button onClick={prev}>⟨ {t('prev')}</button>
        <button onClick={next}>{t('next')} ⟩</button>
      </footer>
    </div>
  );
}
