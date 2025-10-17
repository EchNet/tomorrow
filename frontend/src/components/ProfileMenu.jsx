import React, { useState, useRef, useEffect } from "react";
import { useAuth } from "../context/AuthContext";

export function ProfileMenu() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const menuRef = useRef();

  useEffect(() => {
    const onClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener("click", onClickOutside);
    return () => document.removeEventListener("click", onClickOutside);
  }, []);

  if (!user) return null;

  return (
    <div ref={menuRef} className="fixed top-4 right-4 z-50" >
      <button
        onClick={() => setOpen((o) => !o)}
        className="w-9 h-9 flex items-center justify-center rounded-full bg-blue-600 hover:bg-blue-700 text-white shadow transition"
      >
        <span role="img" aria-label="user">👤</span>
      </button>
      {open && (
        <div className="absolute right-0 mt-2 w-48 bg-white border shadow-lg rounded-md p-2 text-sm z-50">
          <div className="px-3 py-2 border-b">{user.email}</div>
          <button
            onClick={() => alert('Account settings')}
            className="block w-full text-left px-3 py-2 hover:bg-gray-100"
          >
            Account settings
          </button>
          <button
            onClick={logout}
            className="block w-full text-left px-3 py-2 hover:bg-gray-100 text-red-600"
          >
            Log out
          </button>
        </div>
      )}
    </div>
  );
}
