import React from 'react'
import { Routes, Route, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import Welcome from './pages/Welcome'
import Onboarding from './pages/Onboarding'
import Suggestions from './pages/Suggestions'
import ActivityDetail from './pages/ActivityDetail'
import Saved from './pages/Saved'
import Settings from './pages/Settings'

export default function App(){
  const { t } = useTranslation()
  return (
    <>
      <nav>
        <Link to="/">{t('home')}</Link>
        <Link to="/saved">{t('saved')}</Link>
        <Link to="/settings">{t('settings')}</Link>
      </nav>
      <Routes>
        <Route path="/" element={<Suggestions />} />
        <Route path="/welcome" element={<Welcome />} />
        <Route path="/onboarding" element={<Onboarding />} />
        <Route path="/activity/:id" element={<ActivityDetail />} />
        <Route path="/saved" element={<Saved />} />
        <Route path="/settings" element={<Settings />} />
      </Routes>
    </>
  )
}

