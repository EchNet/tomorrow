// frontend/src/pages/Onboarding.jsx
import React from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';

export default function Onboarding() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [step, setStep] = React.useState(1);

  const next = () => {
    if (step < 3) setStep(s => s + 1);
    else navigate('/');
  };

  return (
    <div className="h-screen p-4 flex flex-col">
      <h2 className="text-xl mb-4">{t('step')} {step} {t('of')} 3</h2>

      {step === 1 && (
        <div className="mb-6">
          <label className="block mb-2">{t('chooseLanguage')}</label>
          {/* TODO: Language selector dropdown */}
        </div>
      )}

      {step === 2 && (
        <div className="mb-6">
          <label className="block mb-2">{t('whereTomorrow')}</label>
          {/* TODO: Location input or GPS button */}
        </div>
      )}

      {step === 3 && (
        <div className="mb-6">
          <label className="block mb-2">{t('selectInterests')}</label>
          <div className="flex flex-wrap gap-2">
            {['nature','music','food','culture','fitness','art'].map(tag => (
              <button key={tag} className="px-3 py-1 border rounded">
                {t(tag)}
              </button>
            ))}
          </div>
        </div>
      )}

      <button
        className="mt-auto px-4 py-2 bg-green-500 text-white rounded self-end"
        onClick={next}
      >
        {step < 3 ? t('continue') + ' →' : t('finish')}
      </button>
    </div>
  );
}

