# 🧭 App Summary

**Name:** tomorrow  
**Goal:** Suggest interesting activities for the user to do tomorrow, based on their personal preferences and where they will be.

---

## 🔐 Authentication

- Use **Firebase Authentication** (Google login)
- Track user’s ID and preferred language in Firestore

---

## ☁️ Backend

- Use **Flask** (Python) as the backend framework
- Hosted on **Railway**
- Firestore will be used as the database
- Backend must expose the following endpoints:
  - POST /location: Store user’s location for tomorrow
  - GET /suggestions: Return activity suggestions (location + preferences)
  - POST /feedback: Like/dislike activity
  - GET /history: Return saved/liked activities

- Backend must:
  - Accept Accept-Language header or user profile language
  - Integrate with **Google Places API**, **OpenWeather API**, and optionally **Eventbrite**
  - Localize descriptions dynamically using **Google Translate API** or similar
  - Format date/time and currency using appropriate locale

---

## 🌐 Frontend

- Build as a **Progressive Web App (PWA)** using **React** (with Vite or Next.js)
- Fully supports **multi-language UI** with i18next
- Internationalization:
  - Support all major languages in the EU, North America, and South America
  - Localize static strings and dynamic content
  - Detect browser language or use profile setting
- Uses:
  - react-router for screen routing
  - useTranslation() hook for localized UI
  - Firebase SDK for Auth and Firestore

---

## 🧱 Firestore Schema

json
users: {
  userId: {
    email,
    preferred_language,
    last_location: { lat, lng, date }
  }
}

activities: {
  activityId: {
    source, title { en, es, fr, ... }, lat, lng, metadata
  }
}

suggestions: {
  userId: {
    [activityId]: { score, shown_at, feedback }
  }
}


---

## 📱 Screens and Components (PWA UI)

### 1. Welcome / Sign-In
- Sign in with Google
- App intro text

### 2. Onboarding (Account Settings View)
- Language selector
- Notification settings
- Interests checklist (used to seed preferences)

### 3. Suggestions Feed
- Location selector (manual or GPS)
- Timezone selector
- Swipeable suggestion cards
- Like/Dislike buttons (come up with a novel metaphor)
- Card shows title, time, category, cost, distance, weather

### 4. Activity Detail
- Full description
- Map / weather / save to history

### 5. Saved / History
- List of past liked activities

---

## 🧠 Additional Requirements

- Weather forecast for tomorrow must be shown for each activity
- App must be usable offline (cache last set of suggestions)
- Push notifications to remind user each evening (via Firebase Cloud Messaging)
- Must be installable as a home screen PWA
- Timezone-aware (user may be traveling)

---

## ✅ Goals

Please generate:
- The **backend Flask app** with Firestore integration
- The **frontend React PWA** with i18n setup
- Starter data
- Firebase config placeholders
- Deployment instructions for Railway

Do not omit the PWA manifest or service worker.

