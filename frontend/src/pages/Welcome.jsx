// pages/Welcome.jsx
import React, { useEffect, useState } from "react";
import { useApi } from "../context/ApiContext";

export default function Welcome() {
  const { getUserProfile } = useApi();
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    (async () => {
      try {
        const data = await getUserProfile();
        setProfile(data);
      } catch (err) {
        console.error("Failed to fetch profile:", err);
        setError(err.message);
      }
    })();
  }, [getUserProfile]);

  if (error) {
    return (
      <div className="p-6 text-center text-red-600">
        Error loading profile: {error}
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="p-6 text-center text-gray-500">
        Loading your profile...
      </div>
    );
  }

  return (
    <div className="max-w-screen-md mx-auto p-6 text-center">
      <h2 className="text-2xl font-semibold mb-4">Welcome back!</h2>

      <div className="text-left inline-block bg-white shadow-md rounded-xl p-6">
        <p><strong>Name:</strong> {profile.name || "—"}</p>
        <p><strong>Email:</strong> {profile.email}</p>
        <p><strong>Preferences weight:</strong> {profile.pref_weight ?? 0}</p>

        {profile.preferences && (
          <div className="mt-4">
            <h3 className="text-lg font-medium mb-2">Preferences</h3>
            <pre className="text-sm bg-gray-50 p-3 rounded-md text-left overflow-x-auto">
              {JSON.stringify(profile.preferences, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}

