import { Link, useNavigate } from "react-router-dom";
import { get } from "../api";
import { isStaff, useAuth } from "../auth";
import { Heatmap } from "../components/Charts";
import { BadgeTile, ErrorBox, PageLoader, ProgressBar, StatusBadge, timeAgo, useAsync } from "../components/ui";
import type { Dashboard } from "../types";

export default function DashboardPage() {
  const { user } = useAuth();
  const nav = useNavigate();
  const { data, error, loading } = useAsync(() => get<Dashboard>("/me/dashboard"), []);
  if (loading) return <PageLoader />;
  if (error || !data) return <div className="container"><ErrorBox error={error} /></div>;

  const { stats, streak } = data;
  const u = data.user;
  const levelPct = (100 * u.xp_into_level) / u.xp_for_next;
  const earned = data.badges.filter((b) => b.awarded_at);
  const firstName = u.full_name.split(" ")[0];

  return (
    <div className="container">
      <div className="welcome">
        <div>
          <h1>Welcome back, {firstName}</h1>
          <p>
            {streak.current > 0 ? `${streak.current}-day streak. ` : "Solve an exercise today to start a streak. "}
            {u.xp_for_next - u.xp_into_level} XP to reach level {u.level + 1}.
          </p>
          <div className="level-line small">
            <b>Level {u.level}</b>
            <ProgressBar value={levelPct} label="Level progress" />
            <span className="muted">{u.xp_into_level}/{u.xp_for_next} XP</span>
          </div>
        </div>
        {data.next_exercise ? (
          <Link className="btn primary" to={`/exercise/${data.next_exercise.id}`}>
            Continue: {data.next_exercise.code} {data.next_exercise.title}
          </Link>
        ) : isStaff(user) ? (
          <Link className="btn primary" to="/teacher">Open teacher dashboard</Link>
        ) : (
          <span className="pill success">All unlocked exercises solved</span>
        )}
      </div>

      <div className="grid grid-4 kpis mb">
        <Kpi label="Total XP" value={u.xp} sub={`Level ${u.level}`} />
        <Kpi label="Current streak" value={`${streak.current} d`} sub={`Longest: ${streak.longest} days`} />
        <Kpi label="Exercises solved" value={`${stats.solved}/${stats.total_exercises}`} sub={`${stats.modules_completed}/${stats.modules_total} modules completed`} />
        <Kpi label="Accuracy" value={`${stats.accuracy}%`} sub={data.rank ? `Rank #${data.rank} · ${stats.tests_passed} tests passed` : `${stats.tests_passed} tests passed`} />
      </div>

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <section className="card">
          <div className="card-title">
            <h2>Module progress</h2>
            <Link to="/learn" className="btn sm">View all</Link>
          </div>
          {data.modules.map((m) => (
            <div className="module-row" key={m.id}>
              <span className="ico">{m.code}</span>
              <div>
                <div className="row between small" style={{ marginBottom: 4 }}>
                  <b>{m.title}</b>
                  <span className="muted">{m.unlocked ? `${m.solved}/${m.total}` : "Locked"}</span>
                </div>
                <ProgressBar value={m.completion} success={m.completion >= 100} label={`${m.title} progress`} />
              </div>
              <span className="num small">{Math.round(m.completion)}%</span>
            </div>
          ))}
        </section>

        <div className="stack" style={{ gap: "1rem" }}>
          <section className="card">
            <div className="card-title">
              <h2>Badges</h2>
              <span className="muted small">{earned.length}/{data.badges.length} earned</span>
            </div>
            <div className="badges-grid">
              {[...earned, ...data.badges.filter((b) => !b.awarded_at)].slice(0, 6).map((b) => <BadgeTile key={b.key} b={b} />)}
            </div>
            <details className="mt">
              <summary className="small" style={{ cursor: "pointer", color: "var(--primary)" }}>Show all badges</summary>
              <div className="badges-grid mt">{data.badges.map((b) => <BadgeTile key={b.key} b={b} />)}</div>
            </details>
          </section>
          <section className="card">
            <div className="card-title"><h2>Activity</h2><span className="muted small">Last 16 weeks</span></div>
            <Heatmap activity={data.activity} />
          </section>
          <section className="card">
            <div className="card-title"><h2>Recent submissions</h2></div>
            {data.recent_submissions.length === 0 ? (
              <p className="muted" style={{ margin: 0 }}>No submissions yet.</p>
            ) : (
              <div className="table-wrap">
                <table className="table">
                  <thead><tr><th>Exercise</th><th>Status</th><th className="num">Score</th><th className="num hide-sm">When</th></tr></thead>
                  <tbody>
                    {data.recent_submissions.map((s) => (
                      <tr key={s.id} className="clickable" onClick={() => nav(`/exercise/${s.exercise_id}`)}>
                        <td><Link to={`/exercise/${s.exercise_id}`} style={{ color: "inherit" }}><b>{s.exercise_title}</b></Link><span className="sub">{s.exercise_code}</span></td>
                        <td><StatusBadge status={s.status} /></td>
                        <td className="num">{s.score}%</td>
                        <td className="num muted small hide-sm">{timeAgo(s.created_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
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
