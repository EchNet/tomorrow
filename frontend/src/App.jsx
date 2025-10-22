// App.jsx
import React, { useEffect, useState } from 'react'
import { Routes, Route, Link, useLocation } from 'react-router-dom'

import Welcome from './pages/Welcome'
import Onboarding from './pages/Onboarding'
import Suggestions from './pages/Suggestions'
import ActivityDetail from './pages/ActivityDetail'
import Saved from './pages/Saved'
import Settings from './pages/Settings'
import { LoginModal } from "./components/LoginModal";
import { ProfileMenu } from "./components/ProfileMenu";
import { useAuth } from "./context/AuthContext";


// --- Spinner overlay ---
function SpinnerOverlay() {
  return (
    <div className="fixed inset-0 flex items-center justify-center bg-black/40 backdrop-blur-sm z-50">
      <div className="h-12 w-12 border-4 border-white/70 border-t-transparent rounded-full animate-spin" />
    </div>
  );
}


function TomorrowHero() {
  return (
    <div className="tomorrow-hero text-center py-6 relative z-10">
      <h1 className="text-5xl font-bold tracking-tight bg-gradient-to-r
                     from-blue-500 via-purple-500 to-pink-500 bg-clip-text 
                     text-transparent animate-slow-pulse"
      >
        tomorrow
      </h1>
    </div>

  )
}

function NavTabs() {
  const { pathname } = useLocation()
  const tabs = [
    { name: 'Home', path: '/' },
    { name: 'Ideas', path: '/ideas' },
    { name: 'Saved', path: '/saved' },
    { name: 'Settings', path: '/settings' },
  ]
  return (
    <nav className="w-full bg-white/80 backdrop-blur border-b border-gray-200 relative z-10">
      <div className="max-w-screen-lg mx-auto px-4">
        <div className="flex justify-center gap-3 py-6 flex-wrap">
          {tabs.map(tab => {
            const isActive = pathname === tab.path
            return (
              <Link
                key={tab.name}
                to={tab.path}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-colors
                  ${isActive
                    ? 'bg-blue-600 text-white shadow'
                    : 'bg-gray-100 text-gray-700 hover:bg-blue-50 hover:text-blue-700'}`}
              >
                {tab.name}
              </Link>
            )
          })}
        </div>
      </div>
    </nav>
  )
}


export default function App() {
  const { user, loading } = useAuth();
  const [appReady, setAppReady] = useState(false);

  useEffect(() => {
    if (!loading) {
      const t = setTimeout(() => setAppReady(true), 300);
      return () => clearTimeout(t);
    }
  }, [loading]);

  const showSpinner = loading || !appReady;

  return (
    <>
      <LoginModal />
      <TomorrowHero />
      <ProfileMenu />
      <NavTabs />

      {showSpinner && <SpinnerOverlay />}

      {!showSpinner && !!user && (
        <Routes>
          <Route path="/" element={<Welcome />} />
          <Route path="/onboarding" element={<Onboarding />} />
          <Route path="/ideas" element={<Suggestions />} />
          <Route path="/activity/:id" element={<ActivityDetail />} />
          <Route path="/saved" element={<Saved />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Welcome />} />
        </Routes>
      )}
    </>
  )
}
