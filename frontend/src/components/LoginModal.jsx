import React from "react";
import { useAuth } from "../context/AuthContext";

export function LoginModal() {
  const { loginWithGoogle, loginWithFacebook, loginWithDev, user } = useAuth();

  if (user) return null;

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 shadow-lg max-w-sm w-full text-center">
        <h2 className="text-xl font-semibold mb-4">Sign in to continue</h2>
        <button
          onClick={loginWithGoogle}
          className="block w-full bg-red-500 text-white py-2 rounded mb-2"
        >
          Continue with Google
        </button>
        <button
          onClick={loginWithFacebook}
          className="block w-full bg-blue-600 text-white py-2 rounded mb-2"
        >
          Continue with Facebook
        </button>
        {import.meta.env.DEV && (
          <button
            onClick={loginWithDev}
            className="block w-full bg-gray-600 text-white py-2 rounded"
          >
            Dev login
          </button>
        )}
      </div>
    </div>
  );
}
