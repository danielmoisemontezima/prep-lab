import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { del, get, post, put } from "../../api";
import { HBars } from "../../components/Charts";
import CodeEditor from "../../components/CodeEditor";
import Markdown from "../../components/Markdown";
import { DifficultyPill, ErrorBox, Modal, PageLoader, Spinner, StatusBadge, statusLabel, useToast } from "../../components/ui";
import type { ExerciseAnalytics, ExerciseFull, GradeReport, ModuleInfo, TestCase } from "../../types";

type Tab = "content" | "code" | "tests" | "preview" | "analytics";
type TestDraft = Omit<TestCase, "id" | "order"> & { id?: number; order?: number };

const BLANK: ExerciseFull = {
  id: 0, module_id: 0, code: "", title: "", difficulty: "easy", order: 0, language: "c", is_published: false,
  statement: "", concept: "", objectives: [], examples: [], constraints: [], hints: [],
  starter_code: "#include <stdio.h>\n\nint main(void) {\n    /* your code here */\n\n    return 0;\n}\n",
  solution_code: "#include <stdio.h>\n\nint main(void) {\n\n    return 0;\n}\n", tests: [],
};
const NEW_TEST: TestDraft = { name: "", input: "", expected: "", hidden: true, enabled: true, compare_mode: "normalized", weight: 1, failure_hint: "" };

export default function ExerciseEditor() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const isNew = !id;
  const nav = useNavigate();
  const toast = useToast();
  const [ex, setEx] = useState<ExerciseFull | null>(null);
  const [modules, setModules] = useState<ModuleInfo[]>([]);
  const [languages, setLanguages] = useState<{ key: string; name: string; available: boolean }[]>([]);
  const [tab, setTab] = useState<Tab>("content");
  const [dirty, setDirty] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [editingTest, setEditingTest] = useState<TestDraft | null>(null);
  const [report, setReport] = useState<GradeReport | null>(null);
  const [validating, setValidating] = useState(false);

  useEffect(() => {
    get<{ modules: ModuleInfo[]; languages: { key: string; name: string; available: boolean }[] }>("/teacher/modules").then((r) => {
      setModules(r.modules);
      setLanguages(r.languages);
      if (isNew) setEx({ ...BLANK, module_id: Number(params.get("module")) || r.modules[0]?.id || 0 });
    }).catch(setError);
    if (!isNew) get<ExerciseFull>(`/teacher/exercises/${id}`).then(setEx).catch(setError);
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => { if (dirty) e.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  if (error && !ex) return <div className="container"><ErrorBox error={error} /></div>;
  if (!ex) return <PageLoader />;

  const set = <K extends keyof ExerciseFull>(k: K, v: ExerciseFull[K]) => { setEx({ ...ex, [k]: v }); setDirty(true); };

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      const { tests, id: _id, module: _m, created_at: _c, updated_at: _u, ...body } = ex;
      if (isNew) {
        const created = await post<ExerciseFull>("/teacher/exercises", { ...body, tests: tests.map(({ id: _t, ...t }) => t) });
        setDirty(false);
        toast(`Exercise ${created.code} created`, "success");
        nav(`/teacher/exercises/${created.id}`, { replace: true });
        setEx(created);
      } else {
        setEx(await put<ExerciseFull>(`/teacher/exercises/${ex.id}`, body));
        setDirty(false);
        toast("Saved", "success");
      }
    } catch (e) {
      setError(e);
      toast((e as Error).message, "error");
    } finally {
      setSaving(false);
    }
  };

  /* --------------------------------------------------------------- tests */
  const saveTest = async (t: TestDraft) => {
    try {
      if (isNew) {
        const tests = t.id !== undefined ? ex.tests.map((x) => (x.id === t.id ? { ...x, ...t } as TestCase : x)) : [...ex.tests, { ...t, id: -Date.now(), order: ex.tests.length + 1 } as TestCase];
        setEx({ ...ex, tests });
        setDirty(true);
      } else if (t.id !== undefined && t.id > 0) {
        const updated = await put<TestCase>(`/teacher/tests/${t.id}`, t);
        setEx({ ...ex, tests: ex.tests.map((x) => (x.id === t.id ? updated : x)) });
      } else {
        const created = await post<TestCase>(`/teacher/exercises/${ex.id}/tests`, t);
        setEx({ ...ex, tests: [...ex.tests, created] });
      }
      setEditingTest(null);
    } catch (e) { toast((e as Error).message, "error"); }
  };
  const patchTest = async (t: TestCase, patch: Partial<TestCase>) => saveTest({ ...t, ...patch });
  const removeTest = async (t: TestCase) => {
    if (!confirm(`Delete test "${t.name}"?`)) return;
    try {
      if (!isNew && t.id > 0) await del(`/teacher/tests/${t.id}`);
      setEx({ ...ex, tests: ex.tests.filter((x) => x.id !== t.id) });
    } catch (e) { toast((e as Error).message, "error"); }
  };
  const validate = async (fill: boolean) => {
    if (isNew || dirty) return toast("Save the exercise first (the saved reference solution is used).", "error");
    setValidating(true);
    try {
      const r = await post<GradeReport>(`/teacher/exercises/${ex.id}/validate`, { fill_expected: fill });
      setReport(r);
      if (fill) setEx(await get<ExerciseFull>(`/teacher/exercises/${ex.id}`));
      toast(fill ? "Expected outputs generated from the solution" : `Reference solution: ${r.score}%`, r.score >= 100 ? "success" : "error");
    } catch (e) { toast((e as Error).message, "error"); }
    finally { setValidating(false); }
  };

  const listField = (k: "objectives" | "constraints" | "hints", label: string, help: string) => (
    <div className="field span-4">
      <label htmlFor={`f-${k}`}>{label}</label>
      <textarea id={`f-${k}`} className="textarea" rows={Math.max(3, ex[k].length + 1)} value={ex[k].join("\n")} onChange={(e) => set(k, e.target.value.split("\n"))} onBlur={() => set(k, ex[k].map((x) => x.trim()).filter(Boolean))} />
      <span className="help">{help}</span>
    </div>
  );

  return (
    <div className="container">
      <Link to="/teacher/exercises" className="small">← All exercises</Link>
      <div className="page-header mt">
        <div>
          <h1>{isNew ? "New exercise" : <>{ex.code} · {ex.title}</>}</h1>
          <p>{isNew ? "Fill in the content, code and tests, then save." : <>Last updated {ex.updated_at ? new Date(ex.updated_at).toLocaleString() : "-"} · <DifficultyPill d={ex.difficulty} /> {ex.is_published ? "Published" : "Draft (hidden from students)"}</>}</p>
        </div>
        <div className="row">
          {!isNew && <Link className="btn" to={`/exercise/${ex.id}`}>Preview</Link>}
          <button className="btn primary" onClick={save} disabled={saving || (!dirty && !isNew)}>{saving && <Spinner />} {isNew ? "Create exercise" : dirty ? "Save changes" : "Saved"}</button>
        </div>
      </div>
      <ErrorBox error={error} />

      <div className="tabs mb" role="tablist">
        {([["content", "Content"], ["code", "Code"], ["tests", `Tests (${ex.tests.length})`], ["preview", "Preview"], ...(isNew ? [] : [["analytics", "Analytics"]])] as [Tab, string][]).map(([k, l]) => (
          <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}>{l}</button>
        ))}
      </div>

      {tab === "content" && (
        <div className="card">
          <div className="form-grid">
            <div className="field"><label htmlFor="f-code">Code</label><input id="f-code" className="input mono" required placeholder="M1.6" value={ex.code} onChange={(e) => set("code", e.target.value)} /></div>
            <div className="field span-2"><label htmlFor="f-title">Title</label><input id="f-title" className="input" required value={ex.title} onChange={(e) => set("title", e.target.value)} /></div>
            <div className="field"><label htmlFor="f-diff">Difficulty</label>
              <select id="f-diff" className="select" value={ex.difficulty} onChange={(e) => set("difficulty", e.target.value as ExerciseFull["difficulty"])}>
                <option value="easy">Easy (10 XP)</option><option value="medium">Medium (25 XP)</option><option value="hard">Hard (50 XP)</option>
              </select>
            </div>
            <div className="field span-2"><label htmlFor="f-mod">Module</label>
              <select id="f-mod" className="select" value={ex.module_id} onChange={(e) => set("module_id", Number(e.target.value))}>
                {modules.map((m) => <option key={m.id} value={m.id}>{m.code} · {m.title}</option>)}
              </select>
            </div>
            <div className="field"><label htmlFor="f-lang">Language</label>
              <select id="f-lang" className="select" value={ex.language} onChange={(e) => set("language", e.target.value)}>
                {languages.map((l) => <option key={l.key} value={l.key} disabled={!l.available}>{l.name}{l.available ? "" : " (not installed)"}</option>)}
              </select>
            </div>
            <div className="field"><span className="label">Visibility</span><label className="check" style={{ height: 38 }}><input type="checkbox" checked={ex.is_published} onChange={(e) => set("is_published", e.target.checked)} /> Published</label></div>
            <div className="field span-4"><label htmlFor="f-st">Statement (Markdown)</label><textarea id="f-st" className="textarea mono" rows={8} value={ex.statement} onChange={(e) => set("statement", e.target.value)} /></div>
            <div className="field span-4"><label htmlFor="f-co">Concept explanation (Markdown, shown above the task)</label><textarea id="f-co" className="textarea mono" rows={8} value={ex.concept} onChange={(e) => set("concept", e.target.value)} /></div>
            {listField("objectives", "Learning objectives", "One per line")}
            {listField("constraints", "Constraints", "One per line")}
            {listField("hints", "Progressive hints", "One per line - students reveal them one at a time")}
          </div>
        </div>
      )}

      {tab === "code" && (
        <div className="grid grid-2">
          <section>
            <div className="label" style={{ marginBottom: 6 }}>Starter code (given to students)</div>
            <div className="code-view" style={{ height: 480 }}><CodeEditor value={ex.starter_code} onChange={(v) => set("starter_code", v)} language={ex.language} ariaLabel="Starter code" /></div>
          </section>
          <section>
            <div className="label" style={{ marginBottom: 6 }}>Reference solution (teachers only)</div>
            <div className="code-view" style={{ height: 480 }}><CodeEditor value={ex.solution_code} onChange={(v) => set("solution_code", v)} language={ex.language} ariaLabel="Reference solution" /></div>
          </section>
        </div>
      )}

      {tab === "tests" && (
        <>
          <div className="toolbar">
            <button className="btn primary" onClick={() => setEditingTest({ ...NEW_TEST, name: `Test ${ex.tests.length + 1}` })}>+ Add test</button>
            <button className="btn" onClick={() => validate(false)} disabled={validating}>{validating && <Spinner />} Validate</button>
            <button className="btn" onClick={() => validate(true)} disabled={validating} title="Run the reference solution on every input and store its output as expected output">Generate expected outputs</button>
            <span className="muted small">Students see public tests in the instructions; hidden tests are never sent to them.</span>
          </div>
          {report && (
            <div className={`alert ${report.score >= 100 ? "success" : "error"} mb`}>
              Reference solution: <b>{report.score}%</b> ({report.passed}/{report.total}) <StatusBadge status={report.status} />
              {report.compile_output && <pre className="terminal">{report.compile_output}</pre>}
              {report.results.filter((r) => !r.passed).map((r) => <div key={r.index} className="small">✗ {r.name}: {statusLabel(r.status)} - got <code>{(r.actual ?? "").slice(0, 80)}</code></div>)}
            </div>
          )}
          <div className="card table-wrap">
            <table className="table">
              <thead><tr><th>#</th><th>Name</th><th>Input</th><th>Expected</th><th>Hidden</th><th>Enabled</th><th>Compare</th><th className="num">Weight</th><th /></tr></thead>
              <tbody>
                {ex.tests.map((t, i) => (
                  <tr key={t.id} style={{ opacity: t.enabled ? 1 : 0.5 }}>
                    <td>{i + 1}</td>
                    <td>{t.name}{t.failure_hint && <span className="pill neutral" title={t.failure_hint} style={{ marginLeft: 6 }}>hint</span>}</td>
                    <td><code className="small">{truncate(t.input)}</code></td>
                    <td><code className="small">{truncate(t.expected) || <span className="muted">(empty)</span>}</code></td>
                    <td><label className="check"><input type="checkbox" checked={t.hidden} onChange={(e) => patchTest(t, { hidden: e.target.checked })} aria-label="Hidden" /></label></td>
                    <td><label className="check"><input type="checkbox" checked={t.enabled} onChange={(e) => patchTest(t, { enabled: e.target.checked })} aria-label="Enabled" /></label></td>
                    <td className="small">{t.compare_mode}</td>
                    <td className="num">{t.weight}</td>
                    <td style={{ whiteSpace: "nowrap" }}>
                      <button className="btn sm" onClick={() => setEditingTest(t)}>Edit</button>{" "}
                      <button className="btn sm ghost danger" onClick={() => removeTest(t)} aria-label="Delete test" title="Delete">✕</button>
                    </td>
                  </tr>
                ))}
                {ex.tests.length === 0 && <tr><td colSpan={9} className="muted" style={{ textAlign: "center" }}>No tests yet. Add at least one public and a few hidden tests.</td></tr>}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "preview" && (
        <div className="card instructions" style={{ maxWidth: "none" }}>
          <h1>{ex.title || "Untitled"}</h1>
          {ex.concept && <div className="concept-box mb"><Markdown text={ex.concept} /></div>}
          <Markdown text={ex.statement} />
          {ex.tests.filter((t) => !t.hidden && t.enabled).map((t, i) => (
            <div className="example" key={t.id}>
              <div className="example-head">Example {i + 1}</div>
              <div className="example-io"><div><span className="label">Input</span><pre>{t.input}</pre></div><div><span className="label">Output</span><pre>{t.expected}</pre></div></div>
            </div>
          ))}
        </div>
      )}

      {tab === "analytics" && !isNew && <ExerciseAnalyticsView id={ex.id} />}

      {editingTest && <TestModal test={editingTest} onClose={() => setEditingTest(null)} onSave={saveTest} />}
    </div>
  );
}

const truncate = (s: string) => (s.length > 40 ? `${s.slice(0, 40).replace(/\n/g, "⏎")}…` : s.replace(/\n/g, "⏎"));

function TestModal({ test, onClose, onSave }: { test: TestDraft; onClose: () => void; onSave: (t: TestDraft) => void }) {
  const [t, setT] = useState<TestDraft>(test);
  return (
    <Modal title={test.id ? "Edit test" : "New test"} wide onClose={onClose} footer={<><button className="btn" onClick={onClose}>Cancel</button><button className="btn primary" onClick={() => onSave(t)}>Save test</button></>}>
      <div className="form-grid">
        <div className="field span-2"><label htmlFor="t-name">Name</label><input id="t-name" className="input" value={t.name} onChange={(e) => setT({ ...t, name: e.target.value })} /></div>
        <div className="field"><label htmlFor="t-cmp">Comparison</label>
          <select id="t-cmp" className="select" value={t.compare_mode} onChange={(e) => setT({ ...t, compare_mode: e.target.value as TestCase["compare_mode"] })}>
            <option value="normalized">Normalized (ignore trailing spaces)</option><option value="exact">Exact</option><option value="tokens">Tokens (ignore whitespace)</option><option value="numeric">Numeric (±0.01)</option>
          </select>
        </div>
        <div className="field"><label htmlFor="t-w">Weight</label><input id="t-w" type="number" min={0} max={100} className="input" value={t.weight} onChange={(e) => setT({ ...t, weight: Number(e.target.value) })} /></div>
        <div className="field span-2"><label htmlFor="t-in">Input (stdin)</label><textarea id="t-in" className="textarea mono" rows={6} value={t.input} onChange={(e) => setT({ ...t, input: e.target.value })} /></div>
        <div className="field span-2"><label htmlFor="t-out">Expected output</label><textarea id="t-out" className="textarea mono" rows={6} value={t.expected} onChange={(e) => setT({ ...t, expected: e.target.value })} /><span className="help">Leave empty and use “Generate expected outputs” to fill from the solution.</span></div>
        <div className="field span-4"><label htmlFor="t-hint">Hint shown to students when this test fails</label><input id="t-hint" className="input" value={t.failure_hint} onChange={(e) => setT({ ...t, failure_hint: e.target.value })} placeholder="e.g. What happens with negative numbers?" /></div>
        <label className="check"><input type="checkbox" checked={t.hidden} onChange={(e) => setT({ ...t, hidden: e.target.checked })} /> Hidden test</label>
        <label className="check"><input type="checkbox" checked={t.enabled} onChange={(e) => setT({ ...t, enabled: e.target.checked })} /> Enabled</label>
      </div>
    </Modal>
  );
}

export function ExerciseAnalyticsView({ id }: { id: number }) {
  const [a, setA] = useState<ExerciseAnalytics | null>(null);
  const [err, setErr] = useState<unknown>(null);
  useEffect(() => { get<ExerciseAnalytics>(`/teacher/analytics/exercises/${id}`).then(setA).catch(setErr); }, [id]);
  if (err) return <ErrorBox error={err} />;
  if (!a) return <PageLoader />;
  return (
    <div className="stack" style={{ gap: 18 }}>
      <div className="grid grid-4">
        <div className="card kpi"><span className="label">Success rate</span><span className="value">{a.success_rate}%</span><span className="sub">{a.students_solved}/{a.students_attempted} students solved it</span></div>
        <div className="card kpi"><span className="label">Avg attempts</span><span className="value">{a.avg_attempts}</span><span className="sub">per student</span></div>
        <div className="card kpi"><span className="label">Avg score</span><span className="value">{a.avg_score}%</span><span className="sub">best: {a.avg_best_score}% on average</span></div>
        <div className="card kpi"><span className="label">Submissions</span><span className="value">{a.submissions}</span><span className="sub">in total</span></div>
      </div>
      <div className="grid grid-2">
        <section className="card">
          <h3>Common failures</h3>
          {a.common_failures.length ? <HBars data={a.common_failures.map((f) => ({ label: statusLabel(f.status), value: f.count }))} suffix="" /> : <p className="muted small">No failures recorded.</p>}
          {a.common_compile_errors.length > 0 && (<><h3 className="mt">Frequent compiler errors</h3>{a.common_compile_errors.map((c) => <div key={c.message} className="small row between"><code>{c.message}</code><b>{c.count}×</b></div>)}</>)}
        </section>
        <section className="card">
          <h3>Most failed test cases</h3>
          {a.most_failed_tests.length ? (
            <table className="table"><thead><tr><th>Test</th><th className="num">Failures</th><th className="num">Fail rate</th></tr></thead>
              <tbody>{a.most_failed_tests.map((t) => <tr key={t.test_id}><td>{t.name} {t.hidden && <span className="pill neutral">hidden</span>}</td><td className="num">{t.failures}/{t.runs}</td><td className="num">{t.fail_rate}%</td></tr>)}</tbody></table>
          ) : <p className="muted small">No failed tests yet.</p>}
          {a.best_score_distribution && (<><h3 className="mt">Best score distribution</h3><HBars data={a.best_score_distribution.map((b) => ({ label: b.range, value: b.count }))} suffix="" /></>)}
        </section>
      </div>
    </div>
  );
}
