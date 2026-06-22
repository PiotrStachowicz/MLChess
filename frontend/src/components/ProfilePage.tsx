import { useState } from "react";

import { api } from "../api";
import type { ProfileSession } from "../types";

interface ProfilePageProps {
  onAuthenticated: (session: ProfileSession) => void;
}

export function ProfilePage({ onAuthenticated }: ProfilePageProps) {
  const [mode, setMode] = useState<"create" | "login">("create");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>): Promise<void> {
    event.preventDefault();
    setIsSubmitting(true);
    setError(null);

    try {
      const session =
        mode === "create"
          ? await api.createProfile(displayName, password)
          : await api.loginProfile(displayName, password);
      onAuthenticated(session);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not access profile.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="profile-page">
      <section className="profile-card">
        <a className="brand" href="/">
          ML<span>Chess</span>
        </a>
        <p className="eyebrow">Player profile</p>
        <h1>{mode === "create" ? "Choose your player name." : "Welcome back."}</h1>
        <p>Your profile keeps your match history and statistics in one place.</p>

        <form onSubmit={(event) => void submit(event)}>
          <label>
            Player name
            <input
              autoComplete="username"
              maxLength={24}
              minLength={3}
              onChange={(event) => setDisplayName(event.target.value)}
              required
              value={displayName}
            />
          </label>
          <label>
            Password
            <input
              autoComplete={mode === "create" ? "new-password" : "current-password"}
              minLength={8}
              onChange={(event) => setPassword(event.target.value)}
              required
              type="password"
              value={password}
            />
          </label>
          {error && <p className="notice">{error}</p>}
          <button className="button button-primary" disabled={isSubmitting} type="submit">
            {mode === "create" ? "Create profile" : "Log in"}
          </button>
        </form>

        <button
          className="text-button"
          onClick={() => setMode((currentMode) => (currentMode === "create" ? "login" : "create"))}
          type="button"
        >
          {mode === "create" ? "Already have a profile? Log in" : "Need a profile? Create one"}
        </button>
      </section>
    </main>
  );
}
