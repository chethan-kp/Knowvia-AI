import { useEffect, useState } from "react";
import { LogOut, Sparkles } from "lucide-react";

import Login from "./components/Login";
import Register from "./components/Register";
import Dashboard from "./Dashboard";
import { authAPI } from "./services/api";

export default function App() {
  const [page, setPage] = useState("login");
  const [user, setUser] = useState(null);
  const [checking, setChecking] = useState(true);
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;

    async function checkSession() {
      const token = sessionStorage.getItem("knowvia_access_token");

      if (!token) {
        if (active) setChecking(false);
        return;
      }

      try {
        const profile = await authAPI.getProfile();

        if (active) {
          setUser(profile);
          setPage("dashboard");
        }
      } catch {
        authAPI.logout();

        if (active) {
          setPage("login");
          setNotice("Your session expired. Please sign in again.");
        }
      } finally {
        if (active) setChecking(false);
      }
    }

    checkSession();

    return () => {
      active = false;
    };
  }, []);

  async function handleLogin() {
    const profile = await authAPI.getProfile();
    setUser(profile);
    setPage("dashboard");
    setNotice("");
  }

  function handleLogout() {
    authAPI.logout();
    setUser(null);
    setPage("login");
    setNotice("You have signed out successfully.");
  }

  if (checking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <Sparkles className="animate-pulse text-indigo-600" size={32} />
      </div>
    );
  }

  if (page === "register") {
    return (
      <Register
        onShowLogin={() => setPage("login")}
        onRegistered={() => {
          setPage("login");
          setNotice("Account created successfully. Please sign in.");
        }}
      />
    );
  }

  if (!user) {
    return (
      <div>
        {notice && (
          <p className="mx-auto mt-4 max-w-md rounded-lg bg-emerald-50 p-3 text-center text-sm text-emerald-700">
            {notice}
          </p>
        )}

        <Login
          onLogin={handleLogin}
          onShowRegister={() => {
            setNotice("");
            setPage("register");
          }}
        />
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center justify-between border-b bg-white px-5 py-3">
        <p className="text-sm text-slate-600">
          Signed in as <strong>{user.full_name}</strong>
        </p>

        <button
          onClick={handleLogout}
          className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold text-red-600 hover:bg-red-50"
        >
          <LogOut size={17} />
          Sign out
        </button>
      </div>

      <Dashboard />
    </div>
  );
}