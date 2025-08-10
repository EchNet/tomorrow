// frontend/src/pages/ActivityDetail.jsx
import React from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';

export default function ActivityDetail() {
  const { t } = useTranslation();
  const { id } = useParams();
  const navigate = useNavigate();
  const [activity, setActivity] = React.useState(null);

  React.useEffect(() => {
    // TODO: fetch GET /activity/:id
    setActivity({
      id,
      title: 'Sample Activity',
      description: 'Full details go here.',
      distance: '15 min walk',
      time: '10:00 AM - 12:00 PM',
      cost: 'Free',
      category: 'Culture'
    });
  }, [id]);

  if (!activity) return <div>{t('loading')}</div>;
  const title = typeof activity.title === "string" ? activity.title : activity.title?.en || "Untitled";

  return (
    <div className="p-4">
      <button className="mb-4 text-blue-500" onClick={() => navigate(-1)}>
        ⟨ {t('back')}
      </button>

      <h2 className="text-2xl font-bold mb-2">{title}</h2>
      <p className="text-sm text-gray-600 mb-4">
        {activity.distance} | {activity.time} | {activity.cost}
      </p>
      <p className="mb-6">{activity.description}</p>

      {/* TODO: Map & weather widget here */}

      <button className="px-4 py-2 bg-blue-500 text-white rounded">
        {t('saveActivity')}
      </button>
    </div>
  );
}

