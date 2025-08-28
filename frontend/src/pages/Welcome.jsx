// frontend/src/pages/Welcome.jsx
import React from 'react'
import { Link } from 'react-router-dom'

export default function Welcome() {
  const [useLocation, setUseLocation] = React.useState(false)
  const [date, setDate] = React.useState(() => {
    const d = new Date(); d.setDate(d.getDate() + 1)
    return d.toISOString().slice(0,10) // YYYY-MM-DD
  })

  const onUseLocation = () => {
    setUseLocation(true)
    if (navigator.geolocation) navigator.geolocation.getCurrentPosition(() => {}, () => {})
  }

  return (
    <div className="max-w-screen-lg mx-auto px-4">
      <div className="py-6 text-center">
        <h2 className="text-2xl font-semibold mb-2">Don't stop thinking about tomorrow</h2>
        <p className="text-gray-600 mb-4">Our ideas get better the more we get to know you.</p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mb-5">
          <button
            onClick={onUseLocation}
            className={`px-4 py-2 rounded-full border ${
              useLocation ? 'bg-gray-200 text-gray-800' : 'bg-white hover:bg-gray-50'
            }`}
            title="Use current device location"
          >
            {useLocation ? 'Location enabled' : 'Use current location'}
          </button>

          <input
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="px-3 py-2 rounded-full border"
          />

          <Link
            to="/ideas"
            state={{ useLocation, date }}
            className="px-5 py-2 rounded-full bg-blue-600 text-white font-medium hover:bg-blue-700"
          >
            Get ideas!
          </Link>
        </div>

        {/* tiny preview row */}
        <div className="text-sm text-gray-600">
          <span className="mr-2">Recently saved:</span>
          <Link to="/saved" className="underline">see your list</Link>
        </div>
      </div>
    </div>
  )
}

