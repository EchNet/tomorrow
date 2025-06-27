// frontend/src/pages/Saved.jsx
import React from 'react';
import { useTranslation } from 'react-i18next';

export default function Saved() {
  const { t } = useTranslation();
  const [saved, setSaved] = React.useState([]);

  React.useEffect(() => {
    // TODO: fetch GET /history?user_id=...
    setSaved(['Morning Run in Park', 'Live Jazz Café']);
  }, []);

  return (
    <div className="p-4">
      <h2 className="text-xl mb-4">{t('savedActivities')}</h2>
      <ul className="list-disc pl-5 space-y-1">
        {saved.map((act, i) => (
          <li key={i}>{act}</li>
        ))}
      </ul>
    </div>
  );
}

