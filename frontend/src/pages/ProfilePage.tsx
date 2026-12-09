import { useState, type FormEvent } from "react";
import { post } from "../api";
import { useAuth } from "../auth";
import { ErrorBox, ProgressBar, formatDate, useToast } from "../components/ui";

export default function ProfilePage() {
  const { user } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({ current_password: "", new_password: "", confirm: "" });
  const [error, setError] = useState<unknown>(null);
  if (!user) return null;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (form.new_password !== form.confirm) return setError(new Error("The two new passwords do not match"));
    try {
      await post("/auth/change-password", { current_password: form.current_password, new_password: form.new_password });
      toast("Password changed", "success");
      setForm({ current_password: "", new_password: "", confirm: "" });
    } catch (err) {
      setError(err);
    }
  };

  return (
    <div className="container" style={{ maxWidth: 760 }}>
      <div className="card mb">
        <div>
          <h1 style={{ marginBottom: ".2rem" }}>{user.full_name}</h1>
          <p className="muted" style={{ margin: 0 }}>@{user.username} · {user.role} · member since {formatDate(user.created_at).split(",")[0]}</p>
          <div className="row small mt">
            <b>Level {user.level}</b>
            <div style={{ flex: 1 }}><ProgressBar value={(100 * user.xp_into_level) / user.xp_for_next} label="Level progress" /></div>
            <span className="muted">{user.xp_into_level}/{user.xp_for_next} XP</span>
          </div>
        </div>
      </div>
      <form className="card stack" onSubmit={submit}>
        <h2 style={{ margin: 0 }}>Change password</h2>
        <div className="field"><label htmlFor="cur">Current password</label><input id="cur" type="password" className="input" required value={form.current_password} onChange={(e) => setForm({ ...form, current_password: e.target.value })} autoComplete="current-password" /></div>
        <div className="grid grid-2">
          <div className="field"><label htmlFor="np">New password</label><input id="np" type="password" className="input" required minLength={6} value={form.new_password} onChange={(e) => setForm({ ...form, new_password: e.target.value })} autoComplete="new-password" /></div>
          <div className="field"><label htmlFor="np2">Confirm new password</label><input id="np2" type="password" className="input" required minLength={6} value={form.confirm} onChange={(e) => setForm({ ...form, confirm: e.target.value })} autoComplete="new-password" /></div>
        </div>
        <ErrorBox error={error} />
        <div><button className="btn primary">Update password</button></div>
      </form>
    </div>
  );
}
