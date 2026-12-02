
import { useEffect, useState } from "react";
import { LogOut, ShieldCheck } from "lucide-react";
import Dashboard from "./Dashboard";
import Login from "./Login";
import { getCurrentUser, logout, type CurrentUser } from "./api";

export default function App() {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [checkingSession, setCheckingSession] = useState(true);

  useEffect(() => {
    async function restoreSession() {
      const token = sessionStorage.getItem("careerpilot_token");

      if (!token) {
        setCheckingSession(false);
        return;
      }

      try {
        const currentUser = await getCurrentUser(token);
        setUser(currentUser);
      } catch {
        logout();
      } finally {
        setCheckingSession(false);
      }
    }

    void restoreSession();
  }, []);

  function handleLogout() {
    logout();
    setUser(null);
  }

  if (checkingSession) {
    return (
      <div className="auth-loading">
        <div className="auth-loading-mark">C</div>
        <p>Loading CareerPilot...</p>
      </div>
    );
  }

  if (!user) {
    return <Login onAuthenticated={setUser} />;
  }

  if (user.role === "reviewer") {
    return (
      <main className="reviewer-page">
        <header className="reviewer-header">
          <div className="login-brand">
            <div className="login-brand-icon">
              <ShieldCheck size={22} />
            </div>
            <span>CareerPilot</span>
          </div>
          <button className="reviewer-logout" onClick={handleLogout}>
            <LogOut size={17} />
            Sign out
          </button>
        </header>

        <section className="reviewer-welcome">
          <p className="eyebrow">REVIEWER WORKSPACE</p>
          <h1>Welcome back.</h1>
          <p>
            Signed in as <strong>{user.email}</strong>.
          </p>
          <div className="reviewer-notice">
            Your reviewer workspace will be added in Milestone 16.7.
            Your reviewer account is authenticated and ready.
          </div>
        </section>
      </main>
    );
  }

  return <Dashboard />;
}
