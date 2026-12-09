import { useNavigate, useSearchParams } from "react-router-dom";
import { get } from "../../api";
import { ErrorBox, PageLoader, StatusBadge, formatDate, statusLabel, useAsync } from "../../components/ui";
import type { ModuleInfo, SubmissionBrief } from "../../types";

type Item = SubmissionBrief & { user: { id: number; full_name: string; username: string }; exercise: { id: number; code: string; title: string } };
const STATUSES = ["accepted", "partial", "wrong_answer", "compile_error", "runtime_error", "timeout", "policy_violation"];
const PAGE = 50;

export default function TeacherSubmissions() {
  const [params, setParams] = useSearchParams();
  const nav = useNavigate();
  const page = Number(params.get("page") ?? 0);
  const query = new URLSearchParams();
  for (const k of ["exercise_id", "user_id", "status"]) if (params.get(k)) query.set(k, params.get(k)!);
  query.set("limit", String(PAGE));
  query.set("offset", String(page * PAGE));

  const subs = useAsync(() => get<{ total: number; items: Item[] }>(`/teacher/submissions?${query}`), [query.toString()]);
  const meta = useAsync(async () => {
    const [mods, students] = await Promise.all([
      get<{ modules: (ModuleInfo & { exercises: { id: number; code: string; title: string }[] })[] }>("/teacher/modules"),
      get<{ id: number; full_name: string }[]>("/teacher/students"),
    ]);
    return { exercises: mods.modules.flatMap((m) => m.exercises), students };
  }, []);

  const setFilter = (k: string, v: string) => {
    const p = new URLSearchParams(params);
    if (v) p.set(k, v);
    else p.delete(k);
    p.delete("page");
    setParams(p);
  };
  const total = subs.data?.total ?? 0;

  return (
    <div className="container">
      <section className="card">
      <div className="card-head"><h2>Submissions <span className="muted small" style={{ fontWeight: 400 }}>{total}</span></h2></div>
      <div className="toolbar">
        <select className="select" value={params.get("exercise_id") ?? ""} onChange={(e) => setFilter("exercise_id", e.target.value)} aria-label="Filter by exercise">
          <option value="">All exercises</option>
          {meta.data?.exercises.map((e) => <option key={e.id} value={e.id}>{e.code} · {e.title}</option>)}
        </select>
        <select className="select" value={params.get("user_id") ?? ""} onChange={(e) => setFilter("user_id", e.target.value)} aria-label="Filter by student">
          <option value="">All students</option>
          {meta.data?.students.map((s) => <option key={s.id} value={s.id}>{s.full_name}</option>)}
        </select>
        <select className="select" value={params.get("status") ?? ""} onChange={(e) => setFilter("status", e.target.value)} aria-label="Filter by status">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{statusLabel(s)}</option>)}
        </select>
      </div>
      <ErrorBox error={subs.error} />
      {subs.loading ? <PageLoader /> : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Date</th><th>Student</th><th>Exercise</th><th>Status</th><th className="num">Tests</th><th className="num">Score</th></tr></thead>
            <tbody>
              {subs.data?.items.map((s) => (
                <tr key={s.id} className="clickable" tabIndex={0} onClick={() => nav(`/teacher/submissions/${s.id}`)} onKeyDown={(e) => e.key === "Enter" && nav(`/teacher/submissions/${s.id}`)}>
                  <td className="muted">{formatDate(s.created_at)}</td>
                  <td>{s.user.full_name}</td>
                  <td><b>{s.exercise.title}</b><span className="sub">{s.exercise.code}</span></td>
                  <td><StatusBadge status={s.status} /></td>
                  <td className="num">{s.passed}/{s.total}</td>
                  <td className="num"><b>{s.score}%</b></td>
                </tr>
              ))}
              {subs.data?.items.length === 0 && <tr><td colSpan={6} className="muted" style={{ textAlign: "center" }}>No submissions match these filters.</td></tr>}
            </tbody>
          </table>
        </div>
      )}
      {total > PAGE && (
        <div className="row mt" style={{ justifyContent: "center" }}>
          <button className="btn sm" disabled={page === 0} onClick={() => { const p = new URLSearchParams(params); p.set("page", String(page - 1)); setParams(p); }}>← Newer</button>
          <span className="small muted">Page {page + 1} / {Math.ceil(total / PAGE)}</span>
          <button className="btn sm" disabled={(page + 1) * PAGE >= total} onClick={() => { const p = new URLSearchParams(params); p.set("page", String(page + 1)); setParams(p); }}>Older →</button>
        </div>
      )}
      </section>
    </div>
  );
}
