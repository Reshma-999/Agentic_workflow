import React from "react";

function Stat({ label, value, sub, color }) {
  return (
    <div style={{
      background: "var(--bg-2)",
      border: "1px solid var(--border)",
      borderRadius: "var(--radius)",
      padding: "16px",
      flex: "1 1 160px",
    }}>
      <div style={{ fontSize: 10, color: "var(--text-muted)", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 8 }}>
        {label}
      </div>
      <div style={{
        fontFamily: "var(--font-display)",
        fontSize: 28,
        fontWeight: 800,
        color: color || "var(--text-primary)",
        lineHeight: 1,
      }}>
        {value}
      </div>
      {sub && (
        <div style={{ fontSize: 11, color: "var(--text-secondary)", marginTop: 6 }}>
          {sub}
        </div>
      )}
    </div>
  );
}

export default function StatsPanel({ stats }) {
  if (!stats) return null;

  const uptime = stats.uptime_s
    ? `${Math.floor(stats.uptime_s / 3600)}h ${Math.floor((stats.uptime_s % 3600) / 60)}m`
    : "—";

  return (
    <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
      <Stat
        label="Reviews Completed"
        value={stats.reviews_completed ?? 0}
        sub={`${stats.reviews_triggered ?? 0} triggered`}
        color="var(--green)"
      />
      <Stat
        label="Avg Review Time"
        value={`${stats.avg_duration_s ?? 0}s`}
        sub="per pull request"
        color="var(--blue)"
      />
      <Stat
        label="Manual Time Saved"
        value={`~${Math.round((stats.reviews_completed ?? 0) * 8)}m`}
        sub="est. 30% reduction"
        color="var(--amber)"
      />
      <Stat
        label="Errors"
        value={stats.errors ?? 0}
        sub={`Uptime: ${uptime}`}
        color={stats.errors > 0 ? "var(--red)" : "var(--text-secondary)"}
      />
    </div>
  );
}
