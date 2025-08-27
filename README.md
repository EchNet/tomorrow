# tomorrow 

Find things to do tomorrow.  A recommendation service that matches user preferences with available
activities in a specific zone, at a specific time.

## Competition

1. *Google Maps* – Offers "Things to do" in the area with reviews, photos, and opening hours.
2. *Tripadvisor* – Great for finding attractions, tours, restaurants, and activities nearby.
3. *GetYourGuide* – Focuses on guided tours, tickets, and experiences.
4. *Atlas Obscura* – Ideal for discovering unusual or hidden places.
5. *Eventbrite* – Lists events and activities (concerts, workshops, etc.) happening around you.
6. *Culture Trip* – Suggests cultural and travel experiences tailored to your destination.
7. *Detour* (part of Apple Maps) – Audio walking tours in major cities.
8. *LikeALocal* – Recommends spots curated by locals.

## Project Structure

tomorrow/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── Procfile
│   ├── app.py
│   ├── firebase_config.py
│   └── routes/
│       ├── (various)
│   └── services/
│       └── (various)
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── manifest.webmanifest
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── i18n.js
│   │   ├── service-worker.js
│   │   └── locales/
│   │       ├── en.json
│   │       ├── es.json
│   │       └── fr.json
│
└── README.md

## Setup

### Backend
```bash
cd backend
cp .env.example .env
# Fill in FIREBASE_SERVICE_ACCOUNT_JSON and API keys
docker build -t tomorrow-backend .
railway up --dockerfile Dockerfile
```

### Frontend
```
cd frontend
cp .env.example .env
# Fill in VITE_FIREBASE_API_KEY etc.
npm install
npm run build
railway up --build
```

## Environment Variables (Railway)

* `PORT`

* `FIREBASE_SERVICE_ACCOUNT_JSON`

* `GOOGLE_MAPS_API_KEY`

* `OPENWEATHER_API_KEY`

* `EVENTBRITE_API_KEY` (optional)

* `VITE_FIREBASE_API_KEY`

* `VITE_FIREBASE_AUTH_DOMAIN`

* `VITE_FIREBASE_PROJECT_ID`

## Deployment on Railway

Create two services (backend & frontend).

Link to your GitHub repo.

Set the above ENV vars in Railway Settings.

Deploy — Railway will auto-detect Docker (backend) and Node (frontend).

## Dev TODOs

* Involve user profile (answers to AI-tuned questions) in scoring of activities.

* Implement caching of enriched activities: by Firestore index or Redis?

* Activity:Place is N:1.

* Let suggestions flow to the client asynchronously.

* Integrate Distance Matrix API for accurate travel time.

* Create background job to warm the cache for common locations.

* Log cache hits/misses and OpenAI token usage for cost control.

* Beautify the UI.
