import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ApiError, get, post, put } from "../api";
import { useAuth } from "../auth";
import CodeEditor, { type EditorInstance } from "../components/CodeEditor";
import Markdown from "../components/Markdown";
import { BadgeTile, DifficultyPill, ErrorBox, Modal, PageLoader, ProgressBar, Spinner, StatusBadge, timeAgo, useToast } from "../components/ui";
import { monaco } from "../monaco";
import type { CompileResponse, ExerciseDetail, RunResponse, Submission, SubmitResponse, TestResult } from "../types";

type Busy = null | "compile" | "run" | "submit";
type ConsoleTab = "input" | "output" | "results";
type Output = { kind: "compile"; data: CompileResponse } | { kind: "run"; data: RunResponse } | { kind: "error"; message: string };

const draftKey = (uid: number, exId: number) => `prepitd.draft.${uid}.${exId}`;
const FILE_NAMES: Record<string, string> = { c: "main.c", cpp: "main.cpp", python: "main.py", java: "Main.java" };

export default function ExercisePage() {
  const { id } = useParams();
  const exId = Number(id);
  const { user, setXp } = useAuth();
  const toast = useToast();
  const nav = useNavigate();

  const [ex, setEx] = useState<ExerciseDetail | null>(null);
  const [loadError, setLoadError] = useState<unknown>(null);
  const [code, setCode] = useState("");
  const [stdin, setStdin] = useState("");
  const [busy, setBusy] = useState<Busy>(null);
  const [consoleTab, setConsoleTab] = useState<ConsoleTab>("input");
  const [output, setOutput] = useState<Output | null>(null);
  const [result, setResult] = useState<SubmitResponse | null>(null);
  const [celebrate, setCelebrate] = useState<SubmitResponse | null>(null);
  const [leftTab, setLeftTab] = useState<"instructions" | "history">("instructions");
  const [hintsShown, setHintsShown] = useState(0);
  const [fontSize, setFontSize] = useState(() => Number(localStorage.getItem("prepitd.fontSize")) || 14);
  const [leftPct, setLeftPct] = useState(() => Number(localStorage.getItem("prepitd.split")) || 42);
  const [consoleH, setConsoleH] = useState(260);
  const [pane, setPane] = useState<"instructions" | "code">("instructions");
  const [confirmReset, setConfirmReset] = useState(false);
  const [saved, setSaved] = useState<"saved" | "saving" | "dirty">("saved");
  const splitRef = useRef<HTMLDivElement>(null);
  const rightRef = useRef<HTMLDivElement>(null);

  /* ---------------------------------------------------------------- load */
  useEffect(() => {
    let alive = true;
    setEx(null);
    setLoadError(null);
    setOutput(null);
    setResult(null);
    setHintsShown(0);
    setConsoleTab("input");
    setLeftTab("instructions");
    get<ExerciseDetail>(`/exercises/${exId}`)
      .then((d) => {
        if (!alive) return;
        setEx(d);
        const local = user ? localStorage.getItem(draftKey(user.id, d.id)) : null;
        setCode(local ?? d.progress.last_code ?? d.starter_code);
        setStdin(d.examples[0]?.input ?? "");
        setSaved("saved");
      })
      .catch((e) => alive && setLoadError(e));
    return () => {
      alive = false;
    };
  }, [exId, user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  /* ---------------------------------------------------------------- autosave */
  useEffect(() => {
    if (!ex || !user) return;
    localStorage.setItem(draftKey(user.id, ex.id), code);
    if (saved !== "dirty") return;
    const t = setTimeout(() => {
      setSaved("saving");
      put(`/exercises/${ex.id}/draft`, { code })
        .then(() => setSaved("saved"))
        .catch(() => setSaved("dirty"));
    }, 2500);
    return () => clearTimeout(t);
  }, [code, ex, user, saved]);

  const onCodeChange = (v: string) => {
    setCode(v);
    setSaved("dirty");
  };

  /* ---------------------------------------------------------------- actions */
  const doCompile = useCallback(async () => {
    if (!ex || busy) return;
    setBusy("compile");
    setConsoleTab("output");
    try {
      setOutput({ kind: "compile", data: await post<CompileResponse>(`/exercises/${ex.id}/compile`, { code }) });
    } catch (e) {
      setOutput({ kind: "error", message: (e as Error).message });
    } finally {
      setBusy(null);
    }
  }, [ex, busy, code]);

  const doRun = useCallback(async () => {
    if (!ex || busy) return;
    setBusy("run");
    setConsoleTab("output");
    try {
      setOutput({ kind: "run", data: await post<RunResponse>(`/exercises/${ex.id}/run`, { code, stdin }) });
    } catch (e) {
      setOutput({ kind: "error", message: (e as Error).message });
    } finally {
      setBusy(null);
    }
  }, [ex, busy, code, stdin]);

  const doSubmit = useCallback(async () => {
    if (!ex || busy) return;
    setBusy("submit");
    setConsoleTab("results");
    setPane("code");
    try {
      const r = await post<SubmitResponse>(`/exercises/${ex.id}/submit`, { code });
      setResult(r);
      setSaved("saved");
      setEx((e) => e && { ...e, progress: { ...e.progress, best_score: r.best_score, attempts: e.progress.attempts + 1, solved: r.best_score >= 100 } });
      if (r.xp_gained > 0) {
        toast(`+${r.xp_gained} XP earned`, "xp");
        setXp(r.total_xp);
      }
      if (r.submission.status === "accepted" || r.new_badges.length || r.unlocked_modules.length) setCelebrate(r);
      else if (r.submission.score > 0) toast(`${r.submission.passed}/${r.submission.total} tests passed - keep going!`, "info");
    } catch (e) {
      toast((e as ApiError).message, "error");
    } finally {
      setBusy(null);
    }
  }, [ex, busy, code, toast, setXp]);

  const doSave = useCallback(async () => {
    if (!ex) return;
    setSaved("saving");
    try {
      await put(`/exercises/${ex.id}/draft`, { code });
      setSaved("saved");
      toast("Draft saved", "success");
    } catch (e) {
      setSaved("dirty");
      toast((e as Error).message, "error");
    }
  }, [ex, code, toast]);

  // keyboard shortcuts use refs so Monaco commands always call the latest closures
  const actions = useRef({ doRun, doSubmit, doCompile, doSave });
  actions.current = { doRun, doSubmit, doCompile, doSave };
  const onMount = (editor: EditorInstance) => {
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.Enter, () => actions.current.doRun());
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyMod.Shift | monaco.KeyCode.Enter, () => actions.current.doSubmit());
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyB, () => actions.current.doCompile());
    editor.addCommand(monaco.KeyMod.CtrlCmd | monaco.KeyCode.KeyS, () => actions.current.doSave());
  };

  /* ---------------------------------------------------------------- resizers */
  const startDrag = (axis: "x" | "y") => (e: React.PointerEvent) => {
    e.preventDefault();
    const target = e.currentTarget as HTMLElement;
    target.classList.add("dragging");
    const move = (ev: PointerEvent) => {
      if (axis === "x" && splitRef.current) {
        const r = splitRef.current.getBoundingClientRect();
        setLeftPct(Math.min(70, Math.max(22, ((ev.clientX - r.left) / r.width) * 100)));
      } else if (axis === "y" && rightRef.current) {
        const r = rightRef.current.getBoundingClientRect();
        setConsoleH(Math.min(r.height - 120, Math.max(90, r.bottom - ev.clientY)));
      }
    };
    const up = () => {
      target.classList.remove("dragging");
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };
  useEffect(() => localStorage.setItem("prepitd.split", String(leftPct)), [leftPct]);
  useEffect(() => localStorage.setItem("prepitd.fontSize", String(fontSize)), [fontSize]);

  if (loadError)
    return (
      <div className="container">
        <ErrorBox error={loadError} />
        <Link to="/learn" className="btn mt">Back to curriculum</Link>
      </div>
    );
  if (!ex) return <PageLoader />;

  return (
    <div className="workspace">
      <div className="mobile-switch" style={{ padding: ".75rem .75rem 0", gap: ".5rem" }}>
        <div className="segmented" role="group" aria-label="Pane">
          <button aria-pressed={pane === "instructions"} onClick={() => setPane("instructions")}>Task</button>
          <button aria-pressed={pane === "code"} onClick={() => setPane("code")}>Code</button>
        </div>
      </div>

      <div className="ws-split" ref={splitRef} data-pane={pane}>
        {/* ------------------------------------------------------- left pane */}
        <section className="ws-left" style={{ width: `${leftPct}%` }} aria-label="Exercise">
          <div className="ws-head">
            <div className="row between" style={{ alignItems: "flex-start" }}>
              <div style={{ minWidth: 0 }}>
                <div className="eyebrow">
                  <Link to="/learn" style={{ color: "inherit" }}>Module {ex.module.code.replace(/\D/g, "")} · {ex.module.title}</Link>
                </div>
                <h1>{ex.title}</h1>
              </div>
              <DifficultyPill d={ex.difficulty} />
            </div>
            <div className="ws-meta">
              <span>Exercise <b className="mono">{ex.code}</b></span>
              <span>Worth <b>{ex.xp} XP</b></span>
              <span>Best: <b>{ex.progress.attempts > 0 ? `${ex.progress.best_score}%` : "—"}</b></span>
              <span className="spacer" />
              <span className="ws-nav">
                <button className="btn sm ghost" disabled={!ex.prev_id} onClick={() => ex.prev_id && nav(`/exercise/${ex.prev_id}`)} aria-label="Previous exercise">‹ Prev</button>
                <button className="btn sm ghost" disabled={!ex.next_id} onClick={() => ex.next_id && nav(`/exercise/${ex.next_id}`)} aria-label="Next exercise">Next ›</button>
              </span>
            </div>
            <div className="tabs" role="tablist">
              <button role="tab" aria-selected={leftTab === "instructions"} onClick={() => setLeftTab("instructions")}>Description</button>
              <button role="tab" aria-selected={leftTab === "history"} onClick={() => setLeftTab("history")}>
                My submissions {ex.progress.attempts > 0 && <span className="count">{ex.progress.attempts}</span>}
              </button>
            </div>
          </div>
          <div className="ws-scroll">
            {leftTab === "instructions" ? (
              <Instructions ex={ex} hintsShown={hintsShown} onHint={() => setHintsShown((h) => h + 1)} onTryExample={(input) => { setStdin(input); setConsoleTab("input"); setPane("code"); }} />
            ) : (
              <History exerciseId={ex.id} onLoad={(c) => { onCodeChange(c); setPane("code"); toast("Code loaded into the editor", "info"); }} />
            )}
          </div>
        </section>
        <div className="ws-divider" role="separator" aria-orientation="vertical" aria-label="Resize panes" onPointerDown={startDrag("x")} />

        {/* ------------------------------------------------------- right pane */}
        <section className="ws-right" ref={rightRef} aria-label="Code">
          <div className="editor-toolbar">
            <span className="editor-file">
              {FILE_NAMES[ex.language] ?? "main.c"}
              <small>{saved === "saved" ? "saved" : saved === "saving" ? "saving…" : "unsaved"}</small>
            </span>
            <div className="spacer" />
            <button className="btn sm ghost" onClick={() => setFontSize((f) => Math.max(10, f - 1))} aria-label="Decrease font size" title="Smaller font">A−</button>
            <button className="btn sm ghost" onClick={() => setFontSize((f) => Math.min(24, f + 1))} aria-label="Increase font size" title="Larger font">A+</button>
            <button className="btn ghost" onClick={() => setConfirmReset(true)} title="Restore the starter code">Reset</button>
            <button className="btn" onClick={doCompile} disabled={!!busy} title="Compile (Ctrl+B)">
              {busy === "compile" && <Spinner />} Compile
            </button>
            <button className="btn" onClick={doRun} disabled={!!busy} title="Run with your input (Ctrl+Enter)">
              {busy === "run" ? <Spinner /> : "▶"} Run
            </button>
            <button className="btn primary" onClick={doSubmit} disabled={!!busy} title="Submit for grading (Ctrl+Shift+Enter)">
              {busy === "submit" && <Spinner />} Submit
            </button>
          </div>
          <div className="editor-wrap">
            <CodeEditor value={code} onChange={onCodeChange} language={ex.language} fontSize={fontSize} onMount={onMount} ariaLabel={`Code editor for ${ex.title}`} />
          </div>
          <div className="console-divider" role="separator" aria-orientation="horizontal" aria-label="Resize console" onPointerDown={startDrag("y")} />
          <div className="console" style={{ height: consoleH }}>
            <div className="tabs" role="tablist">
              <button role="tab" aria-selected={consoleTab === "input"} onClick={() => setConsoleTab("input")}>Input</button>
              <button role="tab" aria-selected={consoleTab === "output"} onClick={() => setConsoleTab("output")}>Output</button>
              <button role="tab" aria-selected={consoleTab === "results"} onClick={() => setConsoleTab("results")}>
                Test results {result && <span className="count">{result.submission.passed}/{result.submission.total}</span>}
              </button>
            </div>
            <div className="console-body" aria-live="polite">
              {consoleTab === "input" && (
                <div className="field" style={{ height: "100%" }}>
                  <label htmlFor="stdin">Standard input <span className="hint">what your program reads with scanf</span></label>
                  <textarea id="stdin" className="textarea mono" style={{ flex: 1, minHeight: 70 }} value={stdin} onChange={(e) => setStdin(e.target.value)} placeholder="Type the input for Run here" />
                </div>
              )}
              {consoleTab === "output" && <OutputView output={output} busy={busy} />}
              {consoleTab === "results" && <ResultsView result={result} busy={busy === "submit"} />}
            </div>
          </div>
          <p className="shortcut-tip hide-sm">
            Tip: <kbd>Ctrl+Enter</kbd> runs, <kbd>Ctrl+Shift+Enter</kbd> submits, <kbd>Ctrl+S</kbd> saves. Your draft is saved automatically.
          </p>
        </section>
      </div>

      {confirmReset && (
        <Modal title="Reset code?" onClose={() => setConfirmReset(false)} footer={<>
          <button className="btn" onClick={() => setConfirmReset(false)}>Cancel</button>
          <button className="btn danger" onClick={() => { onCodeChange(ex.starter_code); setConfirmReset(false); }}>Reset to starter code</button>
        </>}>
          <p>Your current code will be replaced by the starter template. Previous submissions stay in “My submissions”.</p>
        </Modal>
      )}
      {celebrate && <Celebration r={celebrate} nextId={ex.next_id} onClose={() => setCelebrate(null)} />}
    </div>
  );
}

/* ======================================================================== instructions */
function Instructions({ ex, hintsShown, onHint, onTryExample }: { ex: ExerciseDetail; hintsShown: number; onHint: () => void; onTryExample: (input: string) => void }) {
  return (
    <article className="instructions">

      {ex.concept && (
        <>
          <h3 className="section-title">Concept</h3>
          <div className="concept-box"><Markdown text={ex.concept} /></div>
        </>
      )}
      {ex.objectives.length > 0 && (
        <>
          <h3 className="section-title">Learning objectives</h3>
          <ul className="objectives">{ex.objectives.map((o) => <li key={o}>{o}</li>)}</ul>
        </>
      )}
      <h3 className="section-title">Your task</h3>
      <Markdown text={ex.statement} />

      {ex.examples.length > 0 && (
        <>
          <h3 className="section-title">Examples</h3>
          {ex.examples.map((e, i) => (
            <div className="example" key={i}>
              <div className="example-head">
                Example {i + 1}
                <button className="btn sm" onClick={() => onTryExample(e.input)} title="Copy this input to the console">Use as input</button>
              </div>
              <div className="example-io">
                <div><span className="xs">Input</span><pre className="mono">{e.input || <i className="muted">(no input)</i>}</pre></div>
                <div><span className="xs">Expected output</span><pre className="mono">{e.output}</pre></div>
              </div>
              {e.explanation && <div className="small muted" style={{ marginTop: 6 }}>{e.explanation}</div>}
            </div>
          ))}
        </>
      )}
      {ex.constraints.length > 0 && (
        <>
          <h3 className="section-title">Constraints</h3>
          <ul className="constraints">{ex.constraints.map((c) => <li key={c}>{c}</li>)}</ul>
        </>
      )}
      <h3 className="section-title">Grading</h3>
      <p className="muted">
        Your program is tested against <b>{ex.test_count}</b> test cases ({ex.hidden_test_count} hidden). Limits: {ex.limits.time_s}s and {ex.limits.memory_mb} MB per test.
        Trailing spaces are ignored, everything else must match exactly.
      </p>
      {ex.hints.length > 0 && (
        <>
          <h3 className="section-title">Hints <span className="count">{Math.min(hintsShown, ex.hints.length)}/{ex.hints.length}</span></h3>
          {ex.hints.slice(0, hintsShown).map((h, i) => (
            <div className="hint-box" key={i}><Markdown text={h} /></div>
          ))}
          {hintsShown < ex.hints.length && (
            <button className="btn sm" onClick={onHint}>{hintsShown === 0 ? "Stuck? Show a hint" : "Show next hint"}</button>
          )}
        </>
      )}
    </article>
  );
}

/* ======================================================================== history */
function History({ exerciseId, onLoad }: { exerciseId: number; onLoad: (code: string) => void }) {
  const [subs, setSubs] = useState<Submission[] | null>(null);
  const [open, setOpen] = useState<Submission | null>(null);
  useEffect(() => {
    get<Submission[]>(`/exercises/${exerciseId}/submissions`).then(setSubs).catch(() => setSubs([]));
  }, [exerciseId]);
  if (!subs) return <PageLoader />;
  if (subs.length === 0) return <div className="empty"><p>No submissions yet. Press <b>Submit</b> when you're ready.</p></div>;
  return (
    <div style={{ padding: "1rem 1.2rem" }}>
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>When</th><th>Status</th><th className="num">Score</th><th className="num">XP</th><th /></tr></thead>
          <tbody>
            {subs.map((s) => (
              <tr key={s.id} className="clickable" onClick={() => setOpen(s)}>
                <td className="small">{timeAgo(s.created_at)}</td>
                <td><StatusBadge status={s.status} /></td>
                <td className="num">{s.score}%</td>
                <td className="num">{s.xp_awarded ? `+${s.xp_awarded}` : ""}</td>
                <td className="num"><button className="btn sm" onClick={(e) => { e.stopPropagation(); onLoad(s.code); }}>Load code</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {open && (
        <Modal title={`Submission · ${new Date(open.created_at).toLocaleString()}`} wide onClose={() => setOpen(null)} footer={<button className="btn primary" onClick={() => { onLoad(open.code); setOpen(null); }}>Load this code</button>}>
          <ResultsView result={{ submission: open, xp_gained: open.xp_awarded, new_badges: [], unlocked_modules: [], best_score: open.score, total_xp: 0, tips: [] }} busy={false} />
          <div className="label mt">Code</div>
          <pre className="terminal">{open.code}</pre>
        </Modal>
      )}
    </div>
  );
}

/* ======================================================================== output */
function Tips({ tips }: { tips: string[] }) {
  if (!tips?.length) return null;
  return (
    <div className="mt">
      <div className="label" style={{ marginBottom: 6 }}>Tutor tips</div>
      {tips.map((t) => <div className="tip" key={t}><Markdown text={t} /></div>)}
    </div>
  );
}

function OutputView({ output, busy }: { output: Output | null; busy: Busy }) {
  if (busy === "compile" || busy === "run") return <div className="row muted"><Spinner /> {busy === "compile" ? "Compiling…" : "Compiling and running…"}</div>;
  if (!output) return <p className="muted small">Press <b>Run</b> to execute your program with the input from the Input tab, or <b>Compile</b> to check for errors.</p>;
  if (output.kind === "error") return <div className="alert error">{output.message}</div>;
  if (output.kind === "compile") {
    const d = output.data;
    return (
      <div>
        <div className="row"><StatusBadge status={d.status} />{d.ok && <span className="muted small">in {d.duration_ms} ms</span>}</div>
        {d.output ? <pre className={`terminal${d.ok ? "" : " err"}`}>{d.output}</pre> : <p className="small muted">No warnings.</p>}
        <Tips tips={d.tips} />
      </div>
    );
  }
  const d = output.data;
  return (
    <div>
      <div className="row wrap">
        <StatusBadge status={d.status} />
        {d.status === "ok" && <span className="muted small">exit code 0 · {d.time_ms} ms</span>}
      </div>
      {d.status === "compile_error" || d.status === "policy_violation" ? (
        <pre className="terminal err">{d.compile_output}</pre>
      ) : (
        <>
          {d.message && <div className="alert warning mt">{d.message}</div>}
          <div className="label mt">Program output</div>
          {d.stdout ? <pre className="terminal">{d.stdout}</pre> : <pre className="terminal empty">(nothing printed)</pre>}
          {d.stderr && (<><div className="label mt">Errors (stderr)</div><pre className="terminal err">{d.stderr}</pre></>)}
          {d.compile_output && (<details className="mt"><summary className="small muted">Compiler warnings</summary><pre className="terminal">{d.compile_output}</pre></details>)}
        </>
      )}
      <Tips tips={d.tips} />
    </div>
  );
}

/* ======================================================================== results */
function ResultsView({ result, busy }: { result: SubmitResponse | null; busy: boolean }) {
  if (busy) return <div className="row muted"><Spinner /> Running all tests in the sandbox…</div>;
  if (!result) return <p className="muted small">Press <b>Submit</b> to grade your solution against the public and hidden tests.</p>;
  const s = result.submission;
  const color = s.score >= 100 ? "var(--success)" : s.score > 0 ? "var(--warning)" : "var(--danger)";
  return (
    <div>
      <div className="result-summary">
        <div className="score-big" style={{ color }}>{s.score}%</div>
        <div style={{ flex: 1, minWidth: 160 }}>
          <div className="row wrap"><StatusBadge status={s.status} /><span className="muted small">{s.passed}/{s.total} tests passed · {s.duration_ms} ms</span></div>
          <div style={{ marginTop: 6 }}><ProgressBar value={s.score} success={s.score >= 100} label="Score" /></div>
        </div>
        {result.xp_gained > 0 && <span className="pill info">+{result.xp_gained} XP</span>}
      </div>
      {(s.status === "compile_error" || s.status === "policy_violation") && <pre className="terminal err">{s.compile_output}</pre>}
      {s.results.map((r) => <TestRow key={r.index} r={r} />)}
      <Tips tips={result.tips} />
    </div>
  );
}

function TestRow({ r }: { r: TestResult }) {
  return (
    <details className={`test-row ${r.passed ? "pass" : "fail"}`} open={!r.passed && !r.hidden}>
      <summary>
        <span className="icon" aria-label={r.passed ? "Passed" : "Failed"}>{r.passed ? "✓" : "✗"}</span>
        <b>{r.hidden ? `Hidden test ${r.index}` : `Test ${r.index} · ${r.name}`}</b>
        <span className="row" style={{ gap: ".5rem" }}>
          {!r.passed && <StatusBadge status={r.status} />}
          <span className="xs muted">{r.time_ms} ms</span>
        </span>
      </summary>
      <div className="body">
        {r.hidden ? (
          <p className="small muted" style={{ margin: 0 }}>
            {r.passed ? "Hidden test passed." : r.message} {r.failure_hint && <><br /><b>Hint:</b> {r.failure_hint}</>}
          </p>
        ) : (
          <>
            {!r.passed && r.message && <p className="small" style={{ margin: "0 0 8px" }}>{r.message}</p>}
            {!r.passed && r.failure_hint && <p className="small" style={{ margin: "0 0 8px" }}><b>Hint:</b> {r.failure_hint}</p>}
            <div className="io-grid">
              <div><span className="label">Input</span><pre className="terminal">{r.input || "(none)"}</pre></div>
              <div><span className="label">Expected</span><pre className="terminal">{r.expected}</pre></div>
              <div><span className="label">Received</span><pre className={`terminal${r.passed ? "" : " err"}`}>{r.actual || "(nothing)"}</pre></div>
            </div>
            {r.stderr && <pre className="terminal err">{r.stderr}</pre>}
          </>
        )}
      </div>
    </details>
  );
}

/* ======================================================================== result dialog */
function Celebration({ r, nextId, onClose }: { r: SubmitResponse; nextId: number | null; onClose: () => void }) {
  const nav = useNavigate();
  const accepted = r.submission.status === "accepted";
  return (
    <Modal title={accepted ? "Accepted" : "Progress saved"} onClose={onClose} footer={<>
      <button className="btn" onClick={onClose}>Stay here</button>
      {nextId && <button className="btn primary" onClick={() => { onClose(); nav(`/exercise/${nextId}`); }}>Next exercise</button>}
    </>}>
      <div className="result-summary">
        <div className="score-big" style={{ color: accepted ? "var(--success)" : "var(--warning)" }}>{r.submission.score}%</div>
        <div>
          <div><b>{accepted ? "All tests passed." : `${r.submission.passed}/${r.submission.total} tests passed.`}</b></div>
          {r.xp_gained > 0 && <div className="muted">You earned {r.xp_gained} XP.</div>}
        </div>
      </div>
      {r.new_badges.length > 0 && (
        <>
          <div className="label" style={{ marginBottom: 6 }}>New badge{r.new_badges.length > 1 ? "s" : ""}</div>
          <div className="badges-grid">
            {r.new_badges.map((b) => <BadgeTile key={b.key} b={{ ...b, awarded_at: b.awarded_at ?? new Date().toISOString() }} />)}
          </div>
        </>
      )}
      {r.unlocked_modules.map((m) => (
        <div key={m.id} className="alert success mt">Module <b>{m.code} · {m.title}</b> is now unlocked.</div>
      ))}
    </Modal>
  );
}
