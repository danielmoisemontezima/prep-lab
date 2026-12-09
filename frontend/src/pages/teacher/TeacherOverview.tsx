import { Link } from "react-router-dom";
import { get } from "../../api";
import { BarChart, HBars } from "../../components/Charts";
import { ErrorBox, PageLoader, statusLabel, useAsync } from "../../components/ui";
import type { LeaderboardRow, ModuleInfo } from "../../types";

interface Overview {
  students: number;
  active_7d: number;
  submissions: number;
  submissions_7d: number;
  avg_score: number;
  acceptance_rate: number;
  status_breakdown: Record<string, number>;
  per_day: { day: string; count: number }[];
  modules: (ModuleInfo & { avg_completion: number; students_passed: number })[];
  top_students: LeaderboardRow[];
}

const STATUS_COLORS: Record<string, string> = {
  accepted: "var(--success)", partial: "var(--warning)", wrong_answer: "var(--danger)", compile_error: "var(--danger)",
  runtime_error: "var(--danger)", timeout: "var(--warning)", policy_violation: "var(--muted)",
};

export default function TeacherOverview() {
  const { data, error, loading } = useAsync(() => get<Overview>("/teacher/overview"), []);
  if (loading) return <PageLoader />;
  if (error || !data) return <div className="container"><ErrorBox error={error} /></div>;
  const statuses = Object.entries(data.status_breakdown).sort((a, b) => b[1] - a[1]);
  const totalStatus = statuses.reduce((s, [, n]) => s + n, 0) || 1;

  return (
    <div className="container">
      <div className="grid grid-4 mb">
        <Kpi label="Students" value={data.students} sub={`${data.active_7d} active in the last 7 days`} />
        <Kpi label="Submissions" value={data.submissions} sub={`${data.submissions_7d} this week`} />
        <Kpi label="Average score" value={`${data.avg_score}%`} sub="over all submissions" />
        <Kpi label="Acceptance rate" value={`${data.acceptance_rate}%`} sub="submissions passing every test" />
      </div>
      <div className="grid grid-2 mb">
        <section className="card">
          <div className="card-title"><h2>Submissions per day</h2><span className="muted small">Last 14 days</span></div>
          <BarChart label="Submissions per day" data={data.per_day.map((d) => ({ label: d.day.slice(5), value: d.count }))} />
        </section>
        <section className="card">
          <div className="card-title"><h2>Submission outcomes</h2></div>
          <HBars data={statuses.map(([k, v]) => ({ label: statusLabel(k), value: Math.round((100 * v) / totalStatus), color: STATUS_COLORS[k] }))} max={100} />
        </section>
      </div>
      <div className="grid grid-2">
        <section className="card">
          <div className="card-title"><h2>Average module completion</h2><span className="muted small">(students at 80% or more)</span></div>
          {data.modules.map((m) => (
            <div className="hbar" key={m.id}>
              <span>{m.code} {m.title}</span>
              <div className="track"><span style={{ width: `${m.avg_completion}%` }} /></div>
              <span className="num">{Math.round(m.avg_completion)}% <span className="muted xs">({m.students_passed})</span></span>
            </div>
          ))}
        </section>
        <section className="card">
          <div className="card-title"><h2>Top students</h2><Link to="/leaderboard" className="btn sm">Leaderboard</Link></div>
          {data.top_students.map((s) => (
            <Link key={s.user_id} to={`/teacher/students/${s.user_id}`} className="list-link">
              <b style={{ width: 28 }}>#{s.rank}</b>
              <span style={{ flex: 1 }}>{s.full_name}</span>
              <span className="muted small">{s.solved} solved</span>
              <b className="num" style={{ width: 70 }}>{s.xp} XP</b>
            </Link>
          ))}
        </section>
      </div>
    </div>
  );
}

function Kpi({ label, value, sub }: { label: string; value: string | number; sub: string }) {
  return (
    <div className="card kpi">
      <span className="value">{value}</span>
      <span className="label">{label}</span>
      <span className="sub">{sub}</span>
    </div>
  );
}
