import { useState, type FormEvent } from "react";
import { del, get, post, put } from "../api";
import { useAuth } from "../auth";
import ImportStudents from "../components/ImportStudents";
import { ErrorBox, Modal, PageLoader, timeAgo, useAsync, useToast } from "../components/ui";
import type { Role, User } from "../types";

interface SystemInfo {
  python: string;
  platform: string;
  database: string;
  sandbox: { backend: string; time_limit_s: number; memory_limit_mb: number; max_output_bytes: number; max_parallel: number };
  languages: { key: string; name: string; available: boolean; version: string | null }[];
  counts: Record<string, number>;
}

export default function AdminPage() {
  const { user: me } = useAuth();
  const toast = useToast();
  const users = useAsync(() => get<User[]>("/admin/users"), []);
  const sys = useAsync(() => get<SystemInfo>("/admin/system"), []);
  const [q, setQ] = useState("");
  const [roleFilter, setRoleFilter] = useState<"" | Role>("");
  const [creating, setCreating] = useState(false);
  const [importing, setImporting] = useState(false);
  const [resetFor, setResetFor] = useState<User | null>(null);
  const [deleting, setDeleting] = useState<User | null>(null);

  const update = async (u: User, patch: Partial<User> & { password?: string }) => {
    try {
      const updated = await put<User>(`/admin/users/${u.id}`, patch);
      users.setData((list) => list?.map((x) => (x.id === u.id ? updated : x)) ?? null);
      toast(`Updated ${updated.full_name}`, "success");
    } catch (e) {
      toast((e as Error).message, "error");
    }
  };

  const list = (users.data ?? []).filter(
    (u) => (!roleFilter || u.role === roleFilter) && (u.full_name + u.username).toLowerCase().includes(q.toLowerCase()),
  );

  return (
    <div className="container">
      <div className="page-header">
        <div><h1>Administration</h1><p>Manage accounts and roles, and check the execution environment.</p></div>
        <div className="row">
          <button className="btn" onClick={() => setImporting(true)}>Import students (CSV / Excel)</button>
          <button className="btn primary" onClick={() => setCreating(true)}>+ New user</button>
        </div>
      </div>

      {sys.data && (
        <div className="grid grid-3 mb">
          <div className="card">
            <h3>Code runner</h3>
            <div className="small stack" style={{ gap: 4 }}>
              <span>Backend: <b>{sys.data.sandbox.backend}</b></span>
              <span>Limits: {sys.data.sandbox.time_limit_s}s · {sys.data.sandbox.memory_limit_mb} MB · {Math.round(sys.data.sandbox.max_output_bytes / 1024)} KB output</span>
              <span>Parallel runs: {sys.data.sandbox.max_parallel}</span>
            </div>
          </div>
          <div className="card">
            <h3>Languages</h3>
            <div className="small stack" style={{ gap: 4 }}>
              {sys.data.languages.map((l) => (
                <span key={l.key} title={l.version ?? "toolchain not installed"}>
                  <span className={`pill ${l.available ? "success" : "neutral"}`}>{l.available ? "ready" : "missing"}</span> {l.name} {l.version && <span className="muted xs">({l.version.slice(0, 48)})</span>}
                </span>
              ))}
            </div>
          </div>
          <div className="card">
            <h3>Data</h3>
            <div className="small stack" style={{ gap: 4 }}>
              <span className="mono xs" style={{ wordBreak: "break-all" }}>{sys.data.database}</span>
              <span>{Object.entries(sys.data.counts).map(([k, v]) => `${v} ${k}`).join(" · ")}</span>
              <span className="muted xs">Python {sys.data.python} · {sys.data.platform}</span>
            </div>
          </div>
        </div>
      )}

      <section className="card">
      <div className="card-head"><h2>Accounts <span className="muted small" style={{ fontWeight: 400 }}>{list.length}</span></h2></div>
      <div className="toolbar">
        <input className="input" placeholder="Search..." value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search users" />
        <select className="select" value={roleFilter} onChange={(e) => setRoleFilter(e.target.value as Role | "")} aria-label="Filter by role">
          <option value="">All roles</option><option value="student">Students</option><option value="teacher">Teachers</option><option value="admin">Administrators</option>
        </select>
      </div>
      {users.loading && <PageLoader />}
      <ErrorBox error={users.error} />
      {users.data && (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>User</th><th>Role</th><th className="num">XP</th><th>Last active</th><th>Active</th><th /></tr></thead>
            <tbody>
              {list.map((u) => (
                <tr key={u.id}>
                  <td><b>{u.full_name}</b><span className="sub mono">{u.username}{u.email ? ` · ${u.email}` : ""}</span></td>
                  <td>
                    <select className="select" style={{ width: 150, padding: ".3rem .5rem" }} value={u.role} disabled={u.id === me?.id} onChange={(e) => update(u, { role: e.target.value as Role })} aria-label={`Role of ${u.full_name}`}>
                      <option value="student">Student</option><option value="teacher">Teacher</option><option value="admin">Administrator</option>
                    </select>
                  </td>
                  <td className="num">{u.xp}</td>
                  <td className="small muted">{timeAgo(u.last_active_at)}</td>
                  <td><label className="check"><input type="checkbox" checked={u.is_active} disabled={u.id === me?.id} onChange={(e) => update(u, { is_active: e.target.checked })} /> {u.is_active ? "Yes" : "No"}</label></td>
                  <td style={{ whiteSpace: "nowrap" }}>
                    <button className="btn sm" onClick={() => setResetFor(u)}>Reset password</button>{" "}
                    <button className="btn sm ghost danger" disabled={u.id === me?.id} onClick={() => setDeleting(u)} aria-label={`Delete ${u.username}`} title="Delete">✕</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      </section>

      {importing && <ImportStudents onClose={() => setImporting(false)} onImported={users.reload} />}
      {creating && <CreateUser onClose={() => setCreating(false)} onCreated={(u) => { users.setData((l) => [...(l ?? []), u]); setCreating(false); toast(`Created ${u.username}`, "success"); }} />}
      {resetFor && <ResetPassword user={resetFor} onClose={() => setResetFor(null)} onSave={async (pw) => { await update(resetFor, { password: pw }); setResetFor(null); }} />}
      {deleting && (
        <Modal title="Delete user?" onClose={() => setDeleting(null)} footer={<>
          <button className="btn" onClick={() => setDeleting(null)}>Cancel</button>
          <button className="btn danger" onClick={async () => {
            try { await del(`/admin/users/${deleting.id}`); users.setData((l) => l?.filter((x) => x.id !== deleting.id) ?? null); toast("User deleted", "success"); }
            catch (e) { toast((e as Error).message, "error"); }
            setDeleting(null);
          }}>Delete permanently</button>
        </>}>
          <p>This permanently deletes <b>{deleting.full_name}</b> (@{deleting.username}) with all submissions, progress and badges. Consider disabling the account instead.</p>
        </Modal>
      )}
    </div>
  );
}

function CreateUser({ onClose, onCreated }: { onClose: () => void; onCreated: (u: User) => void }) {
  const [f, setF] = useState({ username: "", full_name: "", password: "", role: "student" as Role, email: "" });
  const [error, setError] = useState<unknown>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try { onCreated(await post<User>("/admin/users", { ...f, email: f.email || null })); } catch (err) { setError(err); }
  };
  return (
    <Modal title="New user" onClose={onClose}>
      <form className="stack" onSubmit={submit}>
        <div className="grid grid-2">
          <div className="field"><label htmlFor="nu-u">Username</label><input id="nu-u" className="input" required minLength={3} pattern="[A-Za-z0-9_.\-]+" value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></div>
          <div className="field"><label htmlFor="nu-n">Full name</label><input id="nu-n" className="input" required value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} /></div>
          <div className="field"><label htmlFor="nu-p">Initial password</label><input id="nu-p" className="input" required minLength={6} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></div>
          <div className="field"><label htmlFor="nu-r">Role</label><select id="nu-r" className="select" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value as Role })}><option value="student">Student</option><option value="teacher">Teacher</option><option value="admin">Administrator</option></select></div>
          <div className="field span-2" style={{ gridColumn: "1 / -1" }}><label htmlFor="nu-e">Email (optional)</label><input id="nu-e" type="email" className="input" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></div>
        </div>
        <ErrorBox error={error} />
        <div className="row" style={{ justifyContent: "flex-end" }}><button type="button" className="btn" onClick={onClose}>Cancel</button><button className="btn primary">Create</button></div>
      </form>
    </Modal>
  );
}

function ResetPassword({ user, onClose, onSave }: { user: User; onClose: () => void; onSave: (pw: string) => void }) {
  const [pw, setPw] = useState("");
  return (
    <Modal title={`Reset password · ${user.full_name}`} onClose={onClose}>
      <form className="stack" onSubmit={(e) => { e.preventDefault(); onSave(pw); }}>
        <div className="field"><label htmlFor="rp">New password</label><input id="rp" className="input" required minLength={6} value={pw} onChange={(e) => setPw(e.target.value)} autoFocus /></div>
        <div className="row" style={{ justifyContent: "flex-end" }}><button type="button" className="btn" onClick={onClose}>Cancel</button><button className="btn primary">Save</button></div>
      </form>
    </Modal>
  );
}
