
import { useState, type FormEvent } from "react";
import { ArrowRight, BriefcaseBusiness, LockKeyhole } from "lucide-react";
import { getCurrentUser, login, type CurrentUser } from "./api";

interface LoginProps {
  onAuthenticated: (user: CurrentUser) => void;
}

export default function Login({ onAuthenticated }: LoginProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const result = await login(email.trim(), password);

      sessionStorage.setItem("careerpilot_token", result.access_token);

      const user = await getCurrentUser(result.access_token);

      if (!user.is_active) {
        throw new Error("This account is inactive. Contact support.");
      }

      if (user.role !== "candidate" || user.candidate_id === null) {
        throw new Error("This account does not have access to the candidate workspace.");
      }

      onAuthenticated(user);
    } catch (err) {
      sessionStorage.removeItem("careerpilot_token");
      setError(
        err instanceof Error ? err.message : "Something went wrong.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-art">
        <div className="login-brand">
          <div className="login-brand-icon">
            <BriefcaseBusiness size={23} />
          </div>
          <span>CareerPilot</span>
        </div>

        <div className="login-message">
          <p className="eyebrow">YOUR NEXT CHAPTER STARTS HERE</p>
          <h1>
            Make your
            <br />
            next move
            <br />
            <span>count.</span>
          </h1>
          <p className="login-description">
            Discover opportunities, find your best matches, and manage
            your applications in one place.
          </p>
        </div>

        <div className="login-art-footer">
          <span>DISCOVER.</span>
          <span>PREPARE.</span>
          <span>PROGRESS.</span>
        </div>
      </section>

      <section className="login-panel">
        <div className="login-form-wrap">
          <p className="eyebrow">WELCOME BACK</p>
          <h2>Sign in.</h2>
          <p className="login-subtitle">
            Enter your account details to continue.
          </p>

          <form onSubmit={handleSubmit} className="login-form">
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              autoComplete="username"
              placeholder="you@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />

            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              placeholder="Enter your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />

            {error && <div className="login-error">{error}</div>}

            <button type="submit" disabled={loading}>
              {loading ? "Signing in..." : "Sign in"}
              {!loading && <ArrowRight size={18} />}
            </button>
          </form>

          <div className="login-security">
            <LockKeyhole size={16} />
            <span>Secure sign-in powered by CareerPilot authentication</span>
          </div>
        </div>

        <p className="login-copyright">
          CAREERPILOT AI · BUILT FOR YOUR NEXT MOVE
        </p>
      </section>
    </main>
  );
}
