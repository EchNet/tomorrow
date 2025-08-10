import React from 'react'
import { Routes, Route, Link, useLocation } from 'react-router-dom'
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
      <NavTabs/>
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

function NavTabs() {
  const location = useLocation();

  const tabs = [
    { name: 'Home', path: '/' },
    { name: 'Saved', path: '/saved' },
    { name: 'Settings', path: '/settings' }
  ];

  return (
    <nav className="flex space-x-2 mb-6">
      {tabs.map((tab) => {
        const isActive = location.pathname === tab.path;
        return (
          <Link
            key={tab.name}
            to={tab.path}
            className={`px-4 py-2 rounded-full text-sm font-medium transition-colors
              ${isActive
                ? 'bg-blue-600 text-white shadow'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
          >
            {tab.name}
          </Link>
        );
      })}
    </nav>
  );
}
