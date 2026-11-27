
"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { register } from "@/lib/api";

export default function RegisterPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (password !== confirmPassword) {
      setError("Les mots de passe ne correspondent pas.");
      return;
    }

    if (password.length < 8) {
      setError("Le mot de passe doit contenir au moins 8 caractères.");
      return;
    }

    setLoading(true);

    try {
      await register(email, password);
      setSuccess("Votre compte a été créé avec succès. Vous pouvez maintenant vous connecter.");
      setEmail("");
      setPassword("");
      setConfirmPassword("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Une erreur est survenue pendant l'inscription."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-brand">
          <div className="brand-icon">B</div>
          <div>
            <h1>Aurore AI</h1>
            <p>BANKING INTELLIGENCE</p>
          </div>
        </div>

        <div className="login-heading">
          <span>BIENVENUE</span>
          <h2>Créer un compte</h2>
          <p>Rejoignez votre assistant bancaire intelligent.</p>
        </div>

        <form onSubmit={handleSubmit} className="login-form">
          <label htmlFor="email">Adresse email</label>
          <input
            id="email"
            type="email"
            placeholder="exemple@email.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
            autoComplete="email"
          />

          <label htmlFor="password">Mot de passe</label>
          <input
            id="password"
            type="password"
            placeholder="Minimum 8 caractères"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
          />

          <label htmlFor="confirmPassword">Confirmer le mot de passe</label>
          <input
            id="confirmPassword"
            type="password"
            placeholder="Confirmez votre mot de passe"
            value={confirmPassword}
            onChange={(event) => setConfirmPassword(event.target.value)}
            required
            maxLength={128}
            autoComplete="new-password"
          />

          {error && <p className="login-error">{error}</p>}

          {success && (
            <div className="register-success">
              <p>{success}</p>
              <Link href="/login">Se connecter →</Link>
            </div>
          )}

          <button type="submit" disabled={loading || !!success}>
            {loading ? "Création du compte..." : "Créer mon compte"}
            {!loading && !success && <span>→</span>}
          </button>
        </form>

        <div className="register-footer">
          Déjà un compte ? <Link href="/login">Se connecter</Link>
        </div>

        <div className="login-footer">
          <span className="status-dot" />
          Inscription sécurisée · Banking Knowledge Assistant
        </div>
      </section>
    </main>
  );
}
