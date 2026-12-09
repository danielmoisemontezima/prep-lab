import { Link, useParams } from "react-router-dom";
import { get } from "../../api";
import { BadgeTile, ErrorBox, PageLoader, ProgressBar, StatusBadge, formatDate, timeAgo, useAsync } from "../../components/ui";
import type { BadgeInfo, Difficulty, ModuleInfo, SubmissionBrief, User } from "../../types";

interface Detail {
  user: User;
  stats: { submissions: number; tests_passed: number; accuracy: number; solved: number };
  streak: { current: number; longest: number };
  modules: (ModuleInfo & { completion: number; solved: number; total: number; unlocked: boolean;
    exercises: { id: number; code: string; title: string; difficulty: Difficulty; best_score: number | null; attempts: number; solved_at: string | null }[] })[];
  badges: BadgeInfo[];
  submissions: (SubmissionBrief & { exercise_code: string; exercise_title: string })[];
}

const scoreBucket = (s: number | null) => (s === null ? "" : s >= 100 ? "100" : s >= 50 ? "mid" : "low");

export default function StudentDetail() {
  const { id } = useParams();
  const { data, error, loading } = useAsync(() => get<Detail>(`/teacher/students/${id}`), [id]);
  if (loading) return <PageLoader />;
  if (error || !data) return <div className="container"><ErrorBox error={error} /></div>;
  const u = data.user;
  return (
    <div className="container">
      <Link to="/teacher/students" className="small">← All students</Link>
      <div className="card row mt mb" style={{ gap: "1rem", flexWrap: "wrap" }}>
        <div style={{ flex: 1 }}>
          <h1 style={{ marginBottom: ".2rem" }}>{u.full_name}</h1>
          <p className="muted" style={{ margin: 0 }}>@{u.username} · joined {formatDate(u.created_at).split(",")[0]} · last active {timeAgo(u.last_active_at)}</p>
        </div>
        <div className="row wrap">
          <span className="pill info">{u.xp} XP · Level {u.level}</span>
          <span className="pill success">{data.stats.solved} solved</span>
          <span className="pill neutral">{data.stats.accuracy}% accuracy</span>
          <span className="pill warning">Streak {data.streak.current} d · best {data.streak.longest}</span>
          <Link className="btn sm" to={`/teacher/submissions?user_id=${u.id}`}>All submissions</Link>
        </div>
      </div>

      <section className="card mb">
        <div className="card-title"><h2>Progress map</h2><span className="muted small">Best score per exercise</span></div>
        <div className="table-wrap" style={{ border: 0 }}>
          <table className="table">
            <tbody>
              {data.modules.map((m) => (
                <tr key={m.id}>
                  <td style={{ width: 230 }}>
                    <b>{m.code}</b> <span className="muted small">{m.title}{m.unlocked ? "" : " · locked"}</span>
                    <ProgressBar value={m.completion} success={m.completion >= 100} label={`${m.code} completion`} />
                  </td>
                  <td>
                    <div className="row wrap" style={{ gap: 6 }}>
                      {m.exercises.map((e) => (
                        <Link key={e.id} to={`/teacher/submissions?user_id=${u.id}&exercise_id=${e.id}`} title={`${e.code} ${e.title}: ${e.best_score ?? "-"}% in ${e.attempts} attempt(s)`}>
                          <span className="score-cell" data-s={scoreBucket(e.best_score)}>{e.best_score === null ? e.code.split(".")[1] : Math.round(e.best_score)}</span>
                        </Link>
                      ))}
                    </div>
                  </td>
                  <td className="num small">{Math.round(m.completion)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="grid grid-2">
        <section className="card">
          <div className="card-title"><h2>Badges</h2><span className="muted small">{data.badges.length}</span></div>
          {data.badges.length ? <div className="badges-grid">{data.badges.map((b) => <BadgeTile key={b.key} b={b} />)}</div> : <p className="muted small">No badges yet.</p>}
        </section>
        <section className="card">
          <div className="card-title"><h2>Latest submissions</h2></div>
          {data.submissions.slice(0, 15).map((s) => (
            <Link key={s.id} to={`/teacher/submissions/${s.id}`} className="list-link">
              <span className="muted small" style={{ width: 52 }}>{s.exercise_code}</span>
              <span style={{ flex: 1 }}>{s.exercise_title}</span>
              <StatusBadge status={s.status} />
              <span className="num small" style={{ width: 44 }}>{s.score}%</span>
              <span className="xs muted hide-sm" style={{ width: 72, textAlign: "right" }}>{timeAgo(s.created_at)}</span>
            </Link>
          ))}
          {data.submissions.length === 0 && <p className="muted small">No submissions yet.</p>}
        </section>
      </div>
    </div>
  );
}
