import { useRef, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { del, get, post } from "../../api";
import { DifficultyPill, ErrorBox, Modal, PageLoader, downloadJson, useAsync, useToast } from "../../components/ui";
import type { Difficulty, ExerciseFull, ModuleInfo } from "../../types";

interface ExRow { id: number; code: string; title: string; difficulty: Difficulty; is_published: boolean; tests: number; hidden_tests: number; disabled_tests: number; submissions: number }
type ModRow = ModuleInfo & { exercises: ExRow[] };

export default function TeacherExercises() {
  const toast = useToast();
  const nav = useNavigate();
  const { data, error, loading, reload } = useAsync(() => get<{ modules: ModRow[] }>("/teacher/modules"), []);
  const [deleting, setDeleting] = useState<ExRow | null>(null);
  const [newModule, setNewModule] = useState(false);
  const [importing, setImporting] = useState<{ modules: unknown[]; count: number } | null>(null);
  const [overwrite, setOverwrite] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const exportAll = async (moduleId?: number) => {
    try {
      const data = await get<{ modules: unknown[] }>(`/teacher/export${moduleId ? `?module_id=${moduleId}` : ""}`);
      downloadJson(`prepitd-exercises${moduleId ? `-module${moduleId}` : ""}-${new Date().toISOString().slice(0, 10)}.json`, data);
    } catch (e) { toast((e as Error).message, "error"); }
  };

  const onFile = async (f: File | undefined) => {
    if (!f) return;
    try {
      const json = JSON.parse(await f.text());
      const modules = Array.isArray(json) ? json : json.modules;
      if (!Array.isArray(modules)) throw new Error("The file must contain a 'modules' array (use Export to see the format).");
      setImporting({ modules, count: modules.reduce((n: number, m: { exercises?: unknown[] }) => n + (m.exercises?.length ?? 0), 0) });
    } catch (e) { toast(`Invalid file: ${(e as Error).message}`, "error"); }
    if (fileRef.current) fileRef.current.value = "";
  };

  const doImport = async () => {
    if (!importing) return;
    try {
      const r = await post<{ created: string[]; updated: string[]; skipped: string[] }>("/teacher/import", { modules: importing.modules, overwrite });
      toast(`Imported: ${r.created.length} created, ${r.updated.length} updated, ${r.skipped.length} skipped`, "success");
      setImporting(null);
      reload();
    } catch (e) { toast((e as Error).message, "error"); }
  };

  const duplicate = async (e: ExRow) => {
    try {
      const copy = await post<ExerciseFull>(`/teacher/exercises/${e.id}/duplicate`);
      toast(`Duplicated as ${copy.code} (unpublished)`, "success");
      nav(`/teacher/exercises/${copy.id}`);
    } catch (err) { toast((err as Error).message, "error"); }
  };

  if (loading) return <PageLoader />;
  return (
    <div className="container">
      <ErrorBox error={error} />
      <section className="card">
        <div className="card-head">
          <h2>Exercises</h2>
          <span className="spacer" />
          <input ref={fileRef} type="file" accept="application/json,.json" hidden onChange={(e) => onFile(e.target.files?.[0])} />
          <button className="btn" onClick={() => fileRef.current?.click()}>Import</button>
          <button className="btn" onClick={() => exportAll()}>Export all</button>
          <button className="btn" onClick={() => setNewModule(true)}>+ Module</button>
          <Link className="btn primary" to="/teacher/exercises/new">+ New exercise</Link>
        </div>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Code</th><th>Title</th><th className="hide-sm">Level</th><th className="num hide-sm">Tests</th>
                <th>Status</th><th className="num hide-sm">Subs</th><th className="num">Actions</th>
              </tr>
            </thead>
            <tbody>
              {data?.modules.map((m) => (
                <ModuleRows key={m.id} m={m} onExport={() => exportAll(m.id)} onDuplicate={duplicate} onDelete={setDeleting} />
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {deleting && (
        <Modal title="Delete exercise?" onClose={() => setDeleting(null)} footer={<>
          <button className="btn" onClick={() => setDeleting(null)}>Cancel</button>
          <button className="btn danger" onClick={async () => {
            try { await del(`/teacher/exercises/${deleting.id}`); toast("Exercise deleted", "success"); reload(); } catch (e) { toast((e as Error).message, "error"); }
            setDeleting(null);
          }}>Delete</button>
        </>}>
          <p>Delete <b>{deleting.code} {deleting.title}</b>? Its {deleting.tests} tests and {deleting.submissions} student submissions will be removed too. Tip: unpublish it instead to hide it from students.</p>
        </Modal>
      )}
      {importing && (
        <Modal title="Import exercises" onClose={() => setImporting(null)} footer={<>
          <button className="btn" onClick={() => setImporting(null)}>Cancel</button>
          <button className="btn primary" onClick={doImport}>Import {importing.count} exercises</button>
        </>}>
          <p>The file contains <b>{importing.modules.length}</b> module(s) and <b>{importing.count}</b> exercise(s). Modules are matched by code and created if missing.</p>
          <label className="check"><input type="checkbox" checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)} /> Overwrite exercises that already exist (same code)</label>
        </Modal>
      )}
      {newModule && <NewModule onClose={() => setNewModule(false)} onDone={() => { setNewModule(false); reload(); }} />}
    </div>
  );
}

function ModuleRows({ m, onExport, onDuplicate, onDelete }: { m: ModRow; onExport: () => void; onDuplicate: (e: ExRow) => void; onDelete: (e: ExRow) => void }) {
  return (
    <>
      <tr className="group">
        <td colSpan={7}>
          <div className="row between">
            <span><b>{m.code} · {m.title}</b> <span className="muted small">{m.exercises.length} exercise{m.exercises.length === 1 ? "" : "s"}</span></span>
            <span className="row" style={{ gap: ".4rem" }}>
              <button className="btn sm ghost" onClick={onExport}>Export</button>
              <Link className="btn sm" to={`/teacher/exercises/new?module=${m.id}`}>+ Exercise</Link>
            </span>
          </div>
        </td>
      </tr>
      {m.exercises.length === 0 && (
        <tr><td colSpan={7} className="muted small">No exercises yet.</td></tr>
      )}
      {m.exercises.map((e) => (
        <tr key={e.id}>
          <td>{e.code}</td>
          <td><Link to={`/teacher/exercises/${e.id}`} style={{ color: "inherit" }}><b>{e.title}</b></Link><span className="sub">{m.title}</span></td>
          <td className="hide-sm"><DifficultyPill d={e.difficulty} /></td>
          <td className="num hide-sm" title={`${e.hidden_tests} hidden${e.disabled_tests ? `, ${e.disabled_tests} disabled` : ""}`}>{e.tests}</td>
          <td>{e.is_published ? <span className="pill success">Published</span> : <span className="pill warning">Draft</span>}</td>
          <td className="num hide-sm">{e.submissions}</td>
          <td className="num">
            <span className="row" style={{ gap: ".35rem", justifyContent: "flex-end" }}>
              <Link className="btn sm" to={`/teacher/exercises/${e.id}`}>Edit</Link>
              <button className="btn sm hide-sm" onClick={() => onDuplicate(e)}>Duplicate</button>
              <Link className="btn sm ghost hide-sm" to={`/exercise/${e.id}`}>Preview</Link>
              <button className="btn sm ghost danger" onClick={() => onDelete(e)} aria-label={`Delete ${e.title}`} title="Delete">✕</button>
            </span>
          </td>
        </tr>
      ))}
    </>
  );
}

function NewModule({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const [f, setF] = useState({ code: "", title: "", description: "", topics: "", icon: "" });
  const [error, setError] = useState<unknown>(null);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await post("/teacher/modules", { ...f, topics: f.topics.split(",").map((t) => t.trim()).filter(Boolean) });
      onDone();
    } catch (err) { setError(err); }
  };
  return (
    <Modal title="New module" onClose={onClose}>
      <form className="stack" onSubmit={submit}>
        <div className="grid grid-3">
          <div className="field"><label htmlFor="m-code">Code</label><input id="m-code" className="input" required placeholder="M11" value={f.code} onChange={(e) => setF({ ...f, code: e.target.value })} /></div>
        </div>
        <div className="field"><label htmlFor="m-title">Title</label><input id="m-title" className="input" required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></div>
        <div className="field"><label htmlFor="m-desc">Description</label><input id="m-desc" className="input" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></div>
        <div className="field"><label htmlFor="m-topics">Topics</label><input id="m-topics" className="input" placeholder="malloc, free, dynamic arrays" value={f.topics} onChange={(e) => setF({ ...f, topics: e.target.value })} /><span className="help">Comma separated</span></div>
        <ErrorBox error={error} />
        <div className="row" style={{ justifyContent: "flex-end" }}><button type="button" className="btn" onClick={onClose}>Cancel</button><button className="btn primary">Create module</button></div>
      </form>
    </Modal>
  );
}
