import { useRef, useState } from "react";
import { download, post } from "../api";
import { ErrorBox, Modal, Spinner, useToast } from "./ui";

type Action = "create" | "update" | "skip" | "error";
interface ImportRow {
  line: number;
  username: string;
  full_name: string;
  email: string | null;
  role: string;
  password_generated: boolean;
  action: Action;
  errors: string[];
  password: string | null;
}
interface ImportResult {
  dry_run: boolean;
  summary: Record<Action, number>;
  rows: ImportRow[];
}

const ACTION_PILL: Record<Action, [string, string]> = {
  create: ["success", "New"],
  update: ["info", "Update"],
  skip: ["neutral", "Exists · skip"],
  error: ["danger", "Error"],
};

const readBase64 = (file: File) =>
  new Promise<string>((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",", 2)[1] ?? "");
    r.onerror = () => reject(new Error("Could not read the file"));
    r.readAsDataURL(file);
  });

function credentialsCsv(rows: ImportRow[]) {
  const esc = (v: string) => (/[",\n;]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
  const lines = [["username", "full_name", "password", "email"].join(",")];
  for (const r of rows) lines.push([r.username, r.full_name, r.password ?? "", r.email ?? ""].map(esc).join(","));
  const blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `student-accounts-${new Date().toISOString().slice(0, 10)}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function ImportStudents({ onClose, onImported }: { onClose: () => void; onImported: () => void }) {
  const toast = useToast();
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<{ name: string; b64: string } | null>(null);
  const [onExisting, setOnExisting] = useState<"skip" | "update">("skip");
  const [preview, setPreview] = useState<ImportResult | null>(null);
  const [done, setDone] = useState<ImportResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [dragOver, setDragOver] = useState(false);

  const check = async (f: { name: string; b64: string }, mode: "skip" | "update") => {
    setBusy(true);
    setError(null);
    try {
      setPreview(await post<ImportResult>("/admin/users/import", { filename: f.name, content_base64: f.b64, on_existing: mode, dry_run: true }));
    } catch (e) {
      setPreview(null);
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const pick = async (f: File | undefined) => {
    if (!f) return;
    if (f.size > 2 * 1024 * 1024) return setError(new Error("The file is too large (maximum 2 MB)."));
    const loaded = { name: f.name, b64: await readBase64(f) };
    setFile(loaded);
    await check(loaded, onExisting);
  };

  const doImport = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const r = await post<ImportResult>("/admin/users/import", { filename: file.name, content_base64: file.b64, on_existing: onExisting, dry_run: false });
      setDone(r);
      onImported();
      toast(`${r.summary.create} account(s) created, ${r.summary.update} updated`, "success");
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  };

  const getTemplate = (format: "csv" | "xlsx") =>
    download(`/admin/users/import/template?format=${format}`, `students-template.${format}`).catch((e) => toast((e as Error).message, "error"));

  /* ------------------------------------------------------------ step 3: result */
  if (done) {
    const written = done.rows.filter((r) => r.password);
    return (
      <Modal title="Students imported" wide onClose={onClose} footer={<>
        <button className="btn" onClick={onClose}>Close</button>
        <button className="btn primary" onClick={() => credentialsCsv(written)}>Download credentials (CSV)</button>
      </>}>
        <div className="alert success">
          <b>{done.summary.create}</b> created, <b>{done.summary.update}</b> updated, <b>{done.summary.skip}</b> skipped.
        </div>
        <p className="muted small">
          Download the credentials now and hand them out to the students. This is the only time the passwords can be shown: the
          server keeps only a one-way hash. You can reset any password later from the accounts list.
        </p>
        <div className="table-wrap" style={{ maxHeight: "50vh" }}>
          <table className="table">
            <thead><tr><th>Username</th><th>Name</th><th>Password</th><th>Role</th></tr></thead>
            <tbody>
              {written.map((r) => (
                <tr key={r.line}>
                  <td className="mono">{r.username}</td>
                  <td>{r.full_name}</td>
                  <td className="mono">{r.password}</td>
                  <td>{r.role}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    );
  }

  /* ------------------------------------------------------------ steps 1-2: choose + preview */
  const s = preview?.summary;
  const toWrite = s ? s.create + s.update : 0;
  return (
    <Modal title="Import students" wide onClose={onClose} footer={<>
      <button className="btn" onClick={onClose}>Cancel</button>
      {preview && (
        <button className="btn primary" onClick={doImport} disabled={busy || !s || s.error > 0 || toWrite === 0}>
          {busy && <Spinner />} {s && s.error > 0 ? "Fix the errors to import" : `Import ${toWrite} account${toWrite === 1 ? "" : "s"}`}
        </button>
      )}
    </>}>
      <p className="muted" style={{ marginTop: 0 }}>
        Upload a <b>.csv</b> or Excel <b>.xlsx</b> file with one student per row. The first row must contain the column names.
      </p>
      <div className="table-wrap mb">
        <table className="table">
          <thead><tr><th>Column</th><th /><th>Notes</th></tr></thead>
          <tbody>
            <tr><td className="mono">username</td><td><span className="pill danger">Required</span></td><td className="small">3-64 characters: letters, digits, <code>.</code> <code>_</code> <code>-</code> (no spaces). Also accepted: <i>matricule, login, student_id</i></td></tr>
            <tr><td className="mono">full_name</td><td><span className="pill danger">Required</span></td><td className="small">Or two columns <code>first_name</code> + <code>last_name</code> (<i>prénom</i> + <i>nom</i>)</td></tr>
            <tr><td className="mono">password</td><td><span className="pill neutral">Optional</span></td><td className="small">At least 6 characters. Leave empty to generate one.</td></tr>
            <tr><td className="mono">email</td><td><span className="pill neutral">Optional</span></td><td className="small" /></tr>
            <tr><td className="mono">role</td><td><span className="pill neutral">Optional</span></td><td className="small"><code>student</code> (default) or <code>teacher</code></td></tr>
          </tbody>
        </table>
      </div>
      <div className="row wrap mb">
        <span className="small muted">Start from a template:</span>
        <button className="btn sm" onClick={() => getTemplate("xlsx")}>Excel template (.xlsx)</button>
        <button className="btn sm" onClick={() => getTemplate("csv")}>CSV template</button>
      </div>

      <label
        className={`dropzone${dragOver ? " over" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => { e.preventDefault(); setDragOver(false); pick(e.dataTransfer.files?.[0]); }}
      >
        <input ref={inputRef} type="file" accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" hidden
          onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
        {busy && !preview ? <span className="row"><Spinner /> Reading file…</span> : file ? (
          <span><b>{file.name}</b> · <span style={{ color: "var(--primary)" }}>choose another file</span></span>
        ) : (
          <span><b style={{ color: "var(--primary)" }}>Choose a file</b> or drag it here</span>
        )}
      </label>

      <ErrorBox error={error} />

      {preview && s && (
        <div className="mt">
          <div className="row wrap" style={{ marginBottom: ".6rem" }}>
            <b>{preview.rows.length} rows</b>
            <span className="pill success">{s.create} new</span>
            {s.update + s.skip > 0 && <span className="pill info">{s.update + s.skip} already exist</span>}
            {s.error > 0 && <span className="pill danger">{s.error} with errors</span>}
            <span className="spacer" />
            {s.update + s.skip > 0 && (
              <label className="small row" style={{ gap: ".5rem", fontWeight: 400 }}>
                Existing usernames:
                <select className="select" style={{ width: "auto", padding: ".3rem .5rem" }} value={onExisting}
                  onChange={(e) => { const m = e.target.value as "skip" | "update"; setOnExisting(m); if (file) check(file, m); }}>
                  <option value="skip">Skip them</option>
                  <option value="update">Update name, email & password</option>
                </select>
              </label>
            )}
          </div>
          <div className="table-wrap" style={{ maxHeight: "40vh", overflowY: "auto" }}>
            <table className="table">
              <thead><tr><th className="num">Line</th><th>Username</th><th>Name</th><th className="hide-sm">Email</th><th>Password</th><th>Status</th></tr></thead>
              <tbody>
                {[...preview.rows].sort((a, b) => Number(b.action === "error") - Number(a.action === "error") || a.line - b.line).map((r) => (
                  <tr key={r.line}>
                    <td className="num muted">{r.line}</td>
                    <td className="mono">{r.username || <span className="muted">—</span>}</td>
                    <td>{r.full_name || <span className="muted">—</span>}{r.role === "teacher" && <> <span className="pill info">teacher</span></>}</td>
                    <td className="hide-sm small">{r.email ?? ""}</td>
                    <td className="small muted">{r.password_generated ? "generated" : "from file"}</td>
                    <td>
                      <span className={`pill ${ACTION_PILL[r.action][0]}`}>{ACTION_PILL[r.action][1]}</span>
                      {r.errors.map((e) => <div key={e} className="small" style={{ color: "var(--danger)" }}>{e}</div>)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {s.error > 0 && <p className="small muted">Nothing is imported while a row has an error. Fix those lines in your file and choose it again.</p>}
        </div>
      )}
    </Modal>
  );
}
