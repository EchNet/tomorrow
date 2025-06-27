// frontend/src/pages/Welcome.jsx
import React from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'

export default function Welcome() {
  const { t } = useTranslation()
  const navigate = useNavigate()

  const handleSignIn = () => {
    // TODO: Firebase Google Sign-In logic
    navigate('/onboarding')
  }

  return (
    <div className="h-screen flex flex-col justify-center items-center p-4">
      <h1 className="text-3xl font-bold mb-6">tomorrow</h1>
      <p className="mb-8">{t('discoverWhatTomorrow')}</p>
      <button
        className="px-6 py-3 bg-blue-500 text-white rounded"
        onClick={handleSignIn}
      >
        {t('signInWithGoogle')}
      </button>
    </div>
  )
}

