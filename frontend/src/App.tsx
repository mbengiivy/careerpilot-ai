
import { useEffect, useState } from "react";
import { LogOut } from "lucide-react";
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

  if (user.role !== "candidate" || user.candidate_id === null) {
    return (
      <main className="reviewer-page">
        <section className="reviewer-welcome">
          <p className="eyebrow">RESTRICTED ACCOUNT</p>
          <h1>Candidate workspace only.</h1>
          <p>This account is reserved for private administration and cannot access the candidate workspace.</p>
          <button className="reviewer-logout" onClick={handleLogout}>
            <LogOut size={17} />
            Sign out
          </button>
        </section>
      </main>
    );
  }

  return <Dashboard candidateId={user.candidate_id} onLogout={handleLogout} />;
}
