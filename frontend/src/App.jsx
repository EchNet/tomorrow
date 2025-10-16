// frontend/src/App.jsx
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


function TomorrowHero() {
  return (
    <>
      <div className="tomorrow-hero">
        <h1 className="tomorrow-word">tomorrow</h1>
      </div>
    </>
  )
}

function NavTabs() {
  const { pathname } = useLocation()
  const tabs = [
    { name: 'Home',        path: '/' },
    { name: 'Ideas', path: '/ideas' },
    { name: 'Saved',       path: '/saved' },
    { name: 'Settings',    path: '/settings' },
  ]
  return (
    <nav className="w-full bg-white/80 backdrop-blur border-b border-gray-200">
      <div className="max-w-screen-lg mx-auto px-4">
        <div className="flex justify-center gap-2 py-5 flex-wrap">
          {tabs.map(tab => {
            const isActive = pathname === tab.path
            return (
              <Link
                key={tab.name}
                to={tab.path}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-colors
                  ${isActive ? 'bg-blue-600 text-white shadow'
                             : 'bg-gray-100 text-gray-700 hover:bg-gray-200'}`}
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
  const { user } = useAuth();
  
  return (
    <>
      <LoginModal/>
      <TomorrowHero/>
      <ProfileMenu/>
      <NavTabs/>
      { !!user && (
        <Routes>
          <Route path="/" element={<Welcome />} />
          <Route path="/onboarding" element={<Onboarding />} />
          <Route path="/ideas" element={<Suggestions />} />
          <Route path="/activity/:id" element={<ActivityDetail />} />
          <Route path="/saved" element={<Saved />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Welcome />} />
        </Routes>
      ) }
    </>
  )
}

