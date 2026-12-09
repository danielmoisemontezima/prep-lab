import { useEffect, useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { get } from "../api";
import { useAuth } from "../auth";
import { ErrorBox, Spinner } from "../components/ui";
import { ThemeToggle } from "../components/Layout";

export default function LoginPage() {
  const { user, login, register } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [form, setForm] = useState({ username: "", password: "", full_name: "" });
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [allowRegistration, setAllowRegistration] = useState(true);

  useEffect(() => {
    get<{ allow_registration: boolean }>("/auth/config").then((c) => setAllowRegistration(c.allow_registration)).catch(() => undefined);
  }, []);

  if (user) return <Navigate to={(loc.state as { from?: string })?.from ?? "/"} replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") await login(form.username, form.password);
      else await register(form);
      nav((loc.state as { from?: string })?.from ?? "/");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <main className="auth-page">
      <div className="card auth-card">
        <div className="row between" style={{ marginBottom: ".5rem" }}>
          <span className="brand">
            <span className="brand-logo" aria-hidden>C</span>
            <span>PrepITD</span>
          </span>
          <ThemeToggle />
        </div>
        <h1>{mode === "login" ? "Sign in" : "Create your account"}</h1>
        <p className="muted tagline">C programming exercises for first-year students</p>
        <form onSubmit={submit}>
          {mode === "register" && (
            <div className="field">
              <label htmlFor="full_name">Full name</label>
              <input id="full_name" className="input" required minLength={2} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} autoComplete="name" />
            </div>
          )}
          <div className="field">
            <label htmlFor="username">Username</label>
            <input id="username" className="input" required value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} autoComplete="username" autoFocus />
          </div>
          <div className="field">
            <label htmlFor="password">Password</label>
            <input id="password" type="password" className="input" required minLength={mode === "register" ? 6 : 1} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete={mode === "login" ? "current-password" : "new-password"} />
          </div>
          <ErrorBox error={error} />
          <button className="btn primary block" disabled={busy}>
            {busy ? <Spinner /> : mode === "login" ? "Sign in" : "Create account"}
          </button>
        </form>
        {allowRegistration && (
          <p className="small muted auth-switch">
            {mode === "login" ? "New student? " : "Already registered? "}
            <button type="button" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}>
              {mode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
        )}
      </div>
    </main>
  );
}
