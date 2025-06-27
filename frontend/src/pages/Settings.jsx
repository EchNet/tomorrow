// frontend/src/pages/Settings.jsx
import React from 'react';
import { useTranslation } from 'react-i18next';

export default function Settings() {
  const { t, i18n } = useTranslation();
  const [notify, setNotify] = React.useState(true);

  const changeLang = e => {
    i18n.changeLanguage(e.target.value);
  };

  return (
    <div className="p-4 space-y-4">
      <div className="flex items-center">
        <label className="mr-2">{t('language')}:</label>
        <select
          value={i18n.language}
          onChange={changeLang}
          className="border rounded px-2 py-1"
        >
          <option value="en">English</option>
          <option value="es">Español</option>
          <option value="fr">Français</option>
        </select>
      </div>

      <div className="flex items-center">
        <label className="mr-2">{t('notifications')}:</label>
        <input
          type="checkbox"
          checked={notify}
          onChange={() => setNotify(n => !n)}
        />
      </div>

      <button className="mt-6 px-4 py-2 bg-red-500 text-white rounded">
        {t('signOut')}
      </button>
    </div>
  );
}
