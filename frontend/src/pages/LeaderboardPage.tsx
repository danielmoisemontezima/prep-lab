import { useState } from "react";
import { get } from "../api";
import { ErrorBox, PageLoader, timeAgo, useAsync } from "../components/ui";
import type { LeaderboardRow } from "../types";

export default function LeaderboardPage() {
  const [period, setPeriod] = useState<"all" | "week">("all");
  const [q, setQ] = useState("");
  const { data, error, loading } = useAsync(() => get<{ rows: LeaderboardRow[]; me: number }>(`/leaderboard?period=${period}`), [period]);

  const rows = (data?.rows ?? []).filter((r) => r.full_name.toLowerCase().includes(q.toLowerCase()));
  const podium = (data?.rows ?? []).slice(0, 3);

  return (
    <div className="container">
      <div className="page-header">
        <div>
          <span className="live"><span className="live-dot" aria-hidden />{period === "week" ? "This week" : "All time"}</span>
          <h1 style={{ fontSize: "2.2rem" }}>Leaderboard</h1>
        </div>
        <div className="row">
          <select className="select" value={period} onChange={(e) => setPeriod(e.target.value as "all" | "week")} aria-label="Period" style={{ width: 220 }}>
            <option value="all">Overall (all time)</option>
            <option value="week">This week</option>
          </select>
        </div>
      </div>
      {loading && <PageLoader />}
      <ErrorBox error={error} />
      {data && podium.length >= 3 && (
        <div className="podium" aria-label="Top 3">
          {podium.map((r) => (
            <div key={r.user_id} className={`card podium-place p${r.rank}`}>
              <div className="medal">{r.rank}</div>
              <div className="name">{r.full_name}</div>
              <div className="xp">{r.xp} XP</div>
            </div>
          ))}
        </div>
      )}
      {data && (
        <div className="card">
          {data.rows.length > 0 && (
            <div className="toolbar" style={{ justifyContent: "flex-end" }}>
              <input className="input" placeholder="Search..." value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search students" style={{ width: 200, minWidth: 0 }} />
            </div>
          )}
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>#</th>
                  <th>Student</th>
                  <th className="num">{period === "week" ? "XP this week" : "XP"}</th>
                  <th className="num">Solved</th>
                  <th className="num">Accuracy</th>
                  <th className="num hide-sm">Badges</th>
                  <th className="num hide-sm">Last active</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.length === 0 && (
                  <tr><td colSpan={7} className="muted" style={{ fontSize: "1.25rem", padding: ".7rem .8rem" }}>No submissions yet.</td></tr>
                )}
                {rows.map((r) => (
                  <tr key={r.user_id} className={`${r.user_id === data.me ? "me" : ""} ${r.rank <= 3 ? `top${r.rank}` : ""}`}>
                    <td className="rank-cell">{r.rank}</td>
                    <td>
                      <b>{r.full_name}</b> {r.user_id === data.me && <span className="pill info">You</span>}
                      <span className="sub">{r.username}</span>
                    </td>
                    <td className="num"><b>{r.xp}</b></td>
                    <td className="num">{r.solved}</td>
                    <td className="num">{r.accuracy}%</td>
                    <td className="num hide-sm">{r.badges}</td>
                    <td className="num small muted hide-sm">{timeAgo(r.last_active)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      <p className="muted small" style={{ marginTop: "1.25rem" }}>
        XP is earned by passing tests: Easy 10 · Medium 25 · Hard 50 XP per exercise, proportional to your best score.
      </p>
    </div>
  );
}
