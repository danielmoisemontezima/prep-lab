export function BarChart({ data, label }: { data: { label: string; value: number }[]; label: string }) {
  const max = Math.max(1, ...data.map((d) => d.value));
  return (
    <div className="bar-chart" role="img" aria-label={`${label}: ${data.map((d) => `${d.label} ${d.value}`).join(", ")}`}>
      {data.map((d) => (
        <div className="bar" key={d.label} title={`${d.label}: ${d.value}`}>
          <b>{d.value || ""}</b>
          <span style={{ height: `${(d.value / max) * 100}%` }} />
          <small>{d.label}</small>
        </div>
      ))}
    </div>
  );
}

export function HBars({ data, suffix = "%", max: forcedMax }: { data: { label: string; value: number; color?: string }[]; suffix?: string; max?: number }) {
  const max = forcedMax ?? Math.max(1, ...data.map((d) => d.value));
  return (
    <div>
      {data.map((d) => (
        <div className="hbar" key={d.label}>
          <span title={d.label} style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
            {d.label}
          </span>
          <div className="track">
            <span style={{ width: `${(d.value / max) * 100}%`, background: d.color }} />
          </div>
          <span className="num">
            {d.value}
            {suffix}
          </span>
        </div>
      ))}
    </div>
  );
}

/** GitHub-style activity heatmap for the last 16 weeks. */
export function Heatmap({ activity }: { activity: Record<string, number> }) {
  const days: { date: string; count: number }[] = [];
  const today = new Date();
  const start = new Date(today);
  start.setDate(start.getDate() - 7 * 16 + 1);
  // align to Monday
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7));
  for (const d = new Date(start); d <= today; d.setDate(d.getDate() + 1)) {
    const key = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    days.push({ date: key, count: activity[key] ?? 0 });
  }
  const level = (c: number) => (c === 0 ? 0 : c < 3 ? 1 : c < 6 ? 2 : c < 10 ? 3 : 4);
  const active = days.filter((d) => d.count > 0).length;
  return (
    <div>
      <div className="heatmap" role="img" aria-label={`Coding activity: active on ${active} of the last ${days.length} days`}>
        {days.map((d) => (
          <i key={d.date} data-l={level(d.count)} title={`${d.date}: ${d.count} action${d.count === 1 ? "" : "s"}`} />
        ))}
      </div>
      <div className="row xs muted" style={{ marginTop: 6 }}>
        <span>Less</span>
        {[0, 1, 2, 3, 4].map((l) => (
          <i key={l} data-l={l} style={{ width: 10, height: 10, borderRadius: 2, display: "inline-block" }} className="heat-legend" />
        ))}
        <span>More</span>
      </div>
    </div>
  );
}
