import { useState } from "react";
import { Link } from "react-router-dom";
import { get } from "../api";
import { DifficultyPill, ErrorBox, PageLoader, ProgressBar, useAsync } from "../components/ui";
import type { ModuleProgress } from "../types";

export default function LearnPage() {
  const { data, error, loading } = useAsync(() => get<{ modules: ModuleProgress[]; unlock_threshold: number }>("/modules"), []);
  const [open, setOpen] = useState<Record<number, boolean>>({});
  if (loading) return <PageLoader />;
  if (error || !data) return <div className="container"><ErrorBox error={error} /></div>;

  // By default expand the first unlocked, unfinished module.
  const current = data.modules.find((m) => m.unlocked && m.completion < 100) ?? data.modules[0];
  const isOpen = (m: ModuleProgress) => open[m.id] ?? m.id === current?.id;

  return (
    <div className="container">
      <div className="page-header">
        <div>
          <h1>C Programming Curriculum</h1>
          <p>
            10 modules, from your first <code>printf</code> to nested structures. Reach <b>{data.unlock_threshold}%</b> in a module to unlock the next one.
          </p>
        </div>
      </div>
      <div className="modules">
        {data.modules.map((m, idx) => {
          const prev = data.modules[idx - 1];
          return (
            <section key={m.id} className={`module-card${m.unlocked ? "" : " locked"}`} aria-labelledby={`mod-${m.id}`}>
              <button className="module-head" onClick={() => setOpen({ ...open, [m.id]: !isOpen(m) })} aria-expanded={isOpen(m)}>
                <span className="module-icon">{m.code}</span>
                <div className="module-meta">
                  <h3 id={`mod-${m.id}`}>
                    {m.title}
                    {m.completion >= 100 && <span className="pill success">Mastered</span>}
                    {!m.unlocked && <span className="pill neutral">Locked</span>}
                  </h3>
                  <p>{m.description}</p>
                  <div className="topics">{m.topics.map((t) => <span key={t}>{t}</span>)}</div>
                </div>
                <div className="module-progress">
                  <div className="row between small" style={{ marginBottom: 4 }}><span className="muted">{m.solved}/{m.total} solved</span><span className="pct">{Math.round(m.completion)}%</span></div>
                  <ProgressBar value={m.completion} success={m.completion >= 100} label={`${m.title} completion`} />
                </div>
              </button>
              {isOpen(m) && (
                <>
                  {!m.unlocked && prev && (
                    <div className="lock-note">
                      Locked. Reach {data.unlock_threshold}% in <b>{prev.code} {prev.title}</b> to unlock (currently {Math.round(prev.completion)}%).
                    </div>
                  )}
                  <div className="exercise-list">
                    {m.exercises.map((e) => {
                      const state = e.solved ? "done" : e.attempts > 0 ? "partial" : "";
                      const inner = (
                        <>
                          <span className={`state-dot ${state}`} aria-label={e.solved ? "Solved" : e.attempts ? "Attempted" : "Not started"}>
                            {e.solved ? "✓" : ""}
                          </span>
                          <span className="code">{e.code}</span>
                          <span className="title">
                            {e.title} {!e.is_published && <span className="pill neutral">draft</span>}
                          </span>
                          <DifficultyPill d={e.difficulty} />
                          <span className="num small muted hide-md">{e.attempts ? `${e.best_score}%` : "-"}</span>
                          <span className="num small muted hide-md">{e.xp} XP</span>
                        </>
                      );
                      return m.unlocked ? (
                        <Link key={e.id} to={`/exercise/${e.id}`} className="exercise-item">{inner}</Link>
                      ) : (
                        <div key={e.id} className="exercise-item" aria-disabled style={{ cursor: "not-allowed" }}>{inner}</div>
                      );
                    })}
                  </div>
                </>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}
