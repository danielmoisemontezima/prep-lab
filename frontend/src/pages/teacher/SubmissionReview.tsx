import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { get, post } from "../../api";
import CodeEditor from "../../components/CodeEditor";
import { ErrorBox, PageLoader, ProgressBar, Spinner, StatusBadge, formatDate, useAsync, useToast } from "../../components/ui";
import type { GradeReport, Submission, TestResult } from "../../types";

type FullSubmission = Submission & {
  language: string;
  user: { id: number; username: string; full_name: string };
  exercise: { id: number; code: string; title: string };
};

export default function SubmissionReview() {
  const { id } = useParams();
  const toast = useToast();
  const { data: s, error, loading } = useAsync(() => get<FullSubmission>(`/teacher/submissions/${id}`), [id]);
  const [regrade, setRegrade] = useState<GradeReport | null>(null);
  const [busy, setBusy] = useState(false);
  if (loading) return <PageLoader />;
  if (error || !s) return <div className="container"><ErrorBox error={error} /></div>;

  const doRegrade = async () => {
    setBusy(true);
    try { setRegrade(await post<GradeReport>(`/teacher/submissions/${s.id}/regrade`)); }
    catch (e) { toast((e as Error).message, "error"); }
    finally { setBusy(false); }
  };

  return (
    <div className="container">
      <Link to="/teacher/submissions" className="small">← All submissions</Link>
      <div className="page-header mt">
        <div>
          <h1>Submission #{s.id}</h1>
          <p>
            <Link to={`/teacher/students/${s.user.id}`}>{s.user.full_name}</Link> · <Link to={`/teacher/exercises/${s.exercise.id}`}>{s.exercise.code} {s.exercise.title}</Link> · {formatDate(s.created_at)}
          </p>
        </div>
        <button className="btn" onClick={doRegrade} disabled={busy} title="Re-run this code against the current tests (does not change the stored result)">
          {busy && <Spinner />} Re-grade with current tests
        </button>
      </div>

      <div className="card result-summary">
        <div className="score-big" style={{ color: s.score >= 100 ? "var(--success)" : s.score > 0 ? "var(--warning)" : "var(--danger)" }}>{s.score}%</div>
        <div style={{ flex: 1 }}>
          <div className="row wrap"><StatusBadge status={s.status} /><span className="muted small">{s.passed}/{s.total} tests · graded in {s.duration_ms} ms · {s.language.toUpperCase()}</span></div>
          <div style={{ marginTop: 6 }}><ProgressBar value={s.score} success={s.score >= 100} label="Score" /></div>
        </div>
        {s.xp_awarded > 0 && <span className="pill info">+{s.xp_awarded} XP awarded</span>}
      </div>

      {regrade && (
        <div className="alert info mb">
          Re-grade with the current tests: <b>{regrade.score}%</b> ({regrade.passed}/{regrade.total}) - <StatusBadge status={regrade.status} />
        </div>
      )}

      <div className="grid grid-2">
        <section className="card">
          <div className="card-head"><h3>Student code</h3></div>
          <div className="code-view"><CodeEditor value={s.code} readOnly language={s.language === "c" ? "c" : s.language} fontSize={13} ariaLabel="Student code (read-only)" /></div>
          <div className="label mt">Compilation output</div>
          {s.compile_output ? <pre className={`terminal${s.status === "compile_error" || s.status === "policy_violation" ? " err" : ""}`}>{s.compile_output}</pre> : <pre className="terminal empty">(no compiler messages)</pre>}
        </section>
        <section className="card">
          <div className="card-head"><h3>Test results & execution logs <span className="muted small" style={{ fontWeight: 400 }}>{s.results.length}</span></h3></div>
          {s.results.length === 0 && <p className="muted small">No tests were executed (the program did not compile).</p>}
          {s.results.map((r) => <TeacherTestRow key={r.index} r={r} />)}
        </section>
      </div>
    </div>
  );
}

function TeacherTestRow({ r }: { r: TestResult }) {
  return (
    <details className={`test-row ${r.passed ? "pass" : "fail"}`} open={!r.passed}>
      <summary>
        <span className="icon" aria-label={r.passed ? "Passed" : "Failed"}>{r.passed ? "✓" : "✗"}</span>
        <span><b>Test {r.index}</b> <span className="muted small">{r.name}</span> {r.hidden && <span className="pill neutral">hidden</span>}</span>
        <span className="row" style={{ gap: ".5rem" }}>
          <StatusBadge status={r.status} />
          <span className="xs muted">{r.time_ms} ms · exit {r.exit_code ?? "-"}</span>
        </span>
      </summary>
      <div className="body">
        {r.message && <p className="small" style={{ margin: "0 0 8px" }}>{r.message}</p>}
        <div className="io-grid">
          <div><span className="label">Input</span><pre className="terminal">{r.input || "(none)"}</pre></div>
          <div><span className="label">Expected</span><pre className="terminal">{r.expected}</pre></div>
          <div><span className="label">Received</span><pre className={`terminal${r.passed ? "" : " err"}`}>{r.actual || "(nothing)"}</pre></div>
        </div>
        {r.stderr && (<><span className="label">stderr</span><pre className="terminal err">{r.stderr}</pre></>)}
      </div>
    </details>
  );
}
