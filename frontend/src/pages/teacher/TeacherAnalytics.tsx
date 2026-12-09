import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { get } from "../../api";
import { DifficultyPill, ErrorBox, PageLoader, statusLabel, useAsync, useSort } from "../../components/ui";
import type { ExerciseAnalytics } from "../../types";

export default function TeacherAnalytics() {
  const nav = useNavigate();
  const { data, error, loading } = useAsync(() => get<ExerciseAnalytics[]>("/teacher/analytics/exercises"), []);
  const [mod, setMod] = useState("");
  const rows = (data ?? []).filter((r) => !mod || r.module_code === mod).map((r) => ({ ...r, top_failure: r.common_failures[0]?.status ?? "" }));
  const { sorted, header } = useSort(rows, "submissions");
  if (loading) return <PageLoader />;
  const modules = [...new Set((data ?? []).map((r) => r.module_code))];
  const hardest = [...(data ?? [])].filter((r) => r.students_attempted >= 2).sort((a, b) => a.success_rate - b.success_rate).slice(0, 3);

  return (
    <div className="container">
      <ErrorBox error={error} />
      {hardest.length > 0 && (
        <div className="grid grid-3 mb">
          {hardest.map((h) => (
            <button key={h.id} className="card" style={{ textAlign: "left", cursor: "pointer", color: "inherit", font: "inherit" }} onClick={() => nav(`/teacher/exercises/${h.id}`)}>
              <span className="pill danger">Needs attention</span>
              <h3 style={{ margin: ".5rem 0 .25rem" }}>{h.code} · {h.title}</h3>
              <p className="small muted" style={{ margin: 0 }}>{h.success_rate}% success · {h.avg_attempts} attempts on average{h.most_failed_tests[0] ? ` · most failed: ${h.most_failed_tests[0].name}` : ""}</p>
            </button>
          ))}
        </div>
      )}
      <section className="card">
      <div className="card-head">
        <h2>Exercise analytics</h2>
        <span className="spacer" />
        <select style={{ width: 200 }} className="select" value={mod} onChange={(e) => setMod(e.target.value)} aria-label="Filter by module">
          <option value="">All modules</option>{modules.map((m) => <option key={m}>{m}</option>)}
        </select>
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              {header("code", "Exercise")}
              {header("difficulty", "Level")}
              {header("success_rate", "Success rate", "num")}
              {header("avg_attempts", "Avg attempts", "num")}
              {header("avg_score", "Avg score", "num")}
              {header("submissions", "Submissions", "num")}
              {header("top_failure", "Common failure")}
              <th>Most failed test</th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r) => (
              <tr key={r.id} className="clickable" tabIndex={0} onClick={() => nav(`/teacher/exercises/${r.id}`)} onKeyDown={(e) => e.key === "Enter" && nav(`/teacher/exercises/${r.id}`)}>
                <td><b>{r.title}</b><span className="sub">{r.code}</span></td>
                <td><DifficultyPill d={r.difficulty} /></td>
                <td className="num"><b style={{ color: r.students_attempted === 0 ? undefined : r.success_rate >= 75 ? "var(--success)" : r.success_rate >= 50 ? "var(--warning)" : "var(--danger)" }}>{r.students_attempted ? `${r.success_rate}%` : "-"}</b></td>
                <td className="num">{r.avg_attempts || "-"}</td>
                <td className="num">{r.submissions ? `${r.avg_score}%` : "-"}</td>
                <td className="num">{r.submissions}</td>
                <td className="small">{r.top_failure ? `${statusLabel(r.top_failure)} (${r.common_failures[0].count})` : "-"}</td>
                <td className="small">{r.most_failed_tests[0] ? `${r.most_failed_tests[0].name} · ${r.most_failed_tests[0].fail_rate}%` : "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      </section>
    </div>
  );
}
