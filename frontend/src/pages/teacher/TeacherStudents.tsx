import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { get } from "../../api";
import { useAuth } from "../../auth";
import ImportStudents from "../../components/ImportStudents";
import { ErrorBox, PageLoader, timeAgo, useAsync, useSort } from "../../components/ui";
import type { User } from "../../types";

type StudentRow = User & { submissions: number; tests_passed: number; accuracy: number; solved: number; rank: number | null; streak: number; current_module: string | null };

export default function TeacherStudents() {
  const nav = useNavigate();
  const { user } = useAuth();
  const { data, error, loading, reload } = useAsync(() => get<StudentRow[]>("/teacher/students"), []);
  const [q, setQ] = useState("");
  const [importing, setImporting] = useState(false);
  const rows = (data ?? []).filter((s) => (s.full_name + s.username).toLowerCase().includes(q.toLowerCase()));
  const { sorted, header } = useSort(rows, "xp");
  if (loading) return <PageLoader />;
  return (
    <div className="container">
      <ErrorBox error={error} />
      <section className="card">
      <div className="card-head">
        <h2>Students <span className="muted small" style={{ fontWeight: 400 }}>{data?.length ?? 0}</span></h2>
        <span className="spacer" />
        <input className="input" placeholder="Search..." value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search students" style={{ width: 200 }} />
        {user?.role === "admin" && <button className="btn primary" onClick={() => setImporting(true)}>Import students</button>}
      </div>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              {header("rank", "Rank")}
              {header("full_name", "Student")}
              {header("current_module", "Module")}
              {header("xp", "XP", "num")}
              {header("solved", "Solved", "num")}
              {header("submissions", "Submissions", "num")}
              {header("accuracy", "Accuracy", "num")}
              {header("streak", "Streak", "num")}
              {header("last_active_at", "Last active")}
            </tr>
          </thead>
          <tbody>
            {sorted.map((s) => (
              <tr key={s.id} className="clickable" onClick={() => nav(`/teacher/students/${s.id}`)} tabIndex={0} onKeyDown={(e) => e.key === "Enter" && nav(`/teacher/students/${s.id}`)}>
                <td>{s.rank ?? "-"}</td>
                <td><b>{s.full_name}</b>{!s.is_active && <span className="pill neutral" style={{ marginLeft: 6 }}>disabled</span>}<span className="sub mono">{s.username}</span></td>
                <td>{s.current_module}</td>
                <td className="num">{s.xp}</td>
                <td className="num">{s.solved}</td>
                <td className="num">{s.submissions}</td>
                <td className="num">{s.accuracy}%</td>
                <td className="num">{s.streak ? `${s.streak} d` : "-"}</td>
                <td className="muted">{timeAgo(s.last_active_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      </section>
      {importing && <ImportStudents onClose={() => setImporting(false)} onImported={reload} />}
    </div>
  );
}
