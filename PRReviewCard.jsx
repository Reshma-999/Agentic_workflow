import React, { useState } from "react";

function Tab({ label, active, onClick, count }) {
  return (
    <button
      onClick={onClick}
      style={{
        padding: "8px 16px",
        background: "none",
        border: "none",
        borderBottom: active ? "2px solid var(--green)" : "2px solid transparent",
        color: active ? "var(--green)" : "var(--text-secondary)",
        cursor: "pointer",
        fontSize: 12,
        fontFamily: "var(--font-mono)",
        fontWeight: active ? 500 : 400,
        display: "flex",
        alignItems: "center",
        gap: 6,
        transition: "color 0.15s",
        whiteSpace: "nowrap",
      }}
    >
      {label}
      {count !== undefined && (
        <span style={{
          background: active ? "var(--green-glow)" : "var(--bg-3)",
          color: active ? "var(--green)" : "var(--text-muted)",
          border: `1px solid ${active ? "var(--green-dim)" : "var(--border)"}`,
          borderRadius: 10,
          padding: "0 6px",
          fontSize: 10,
        }}>{count}</span>
      )}
    </button>
  );
}

function MarkdownBlock({ content }) {
  // Very lightweight markdown-ish rendering
  if (!content) return <span style={{ color: "var(--text-muted)" }}>No output.</span>;
  return (
    <pre style={{
      whiteSpace: "pre-wrap",
      wordBreak: "break-word",
      color: "var(--text-primary)",
      fontFamily: "var(--font-mono)",
      fontSize: 12,
      lineHeight: 1.7,
      margin: 0,
    }}>
      {content}
    </pre>
  );
}

function MetaChip({ label, value, color }) {
  return (
    <div style={{
      display: "flex",
      flexDirection: "column",
      gap: 2,
      padding: "10px 16px",
      background: "var(--bg-2)",
      border: "1px solid var(--border)",
      borderRadius: "var(--radius)",
      minWidth: 120,
    }}>
      <span style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>{label}</span>
      <span style={{ fontSize: 18, fontFamily: "var(--font-display)", fontWeight: 800, color: color || "var(--text-primary)" }}>{value}</span>
    </div>
  );
}

export default function PRReviewCard({ result }) {
  const [tab, setTab] = useState("review");

  if (!result) return null;

  const bugCount = (result.bugs.match(/\[SEVERITY:/g) || []).length;
  const hasComment = !!result.comment_url;

  return (
    <div style={{ animation: "slide-in 0.4s ease forwards" }}>
      {/* Meta strip */}
      <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 20 }}>
        <MetaChip label="PR" value={`#${result.pr_number}`} color="var(--blue)" />
        <MetaChip label="Duration" value={`${result.duration_s}s`} color="var(--green)" />
        <MetaChip label="CoT Steps" value={result.cot_steps} color="var(--purple)" />
        <MetaChip label="Bugs Found" value={bugCount} color={bugCount > 0 ? "var(--red)" : "var(--green)"} />
        {hasComment && (
          <div style={{
            display: "flex", alignItems: "center", gap: 8,
            padding: "10px 16px", background: "var(--green-glow)",
            border: "1px solid var(--green-dim)", borderRadius: "var(--radius)",
          }}>
            <span style={{ color: "var(--green)", fontSize: 14 }}>✓</span>
            <div>
              <div style={{ fontSize: 10, color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "0.06em" }}>Posted</div>
              <a href={result.comment_url} target="_blank" rel="noreferrer"
                style={{ fontSize: 11, color: "var(--green)" }}>View on GitHub →</a>
            </div>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div style={{
        background: "var(--bg-1)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-lg)",
        overflow: "hidden",
      }}>
        <div style={{
          display: "flex",
          borderBottom: "1px solid var(--border)",
          background: "var(--bg-2)",
          overflowX: "auto",
        }}>
          <Tab label="Code Review"   active={tab === "review"}  onClick={() => setTab("review")} />
          <Tab label="Bug Detection" active={tab === "bugs"}    onClick={() => setTab("bugs")} count={bugCount} />
          <Tab label="Tests"         active={tab === "tests"}   onClick={() => setTab("tests")} />
        </div>

        <div style={{ padding: 20, maxHeight: 480, overflowY: "auto" }}>
          {tab === "review" && <MarkdownBlock content={result.review} />}
          {tab === "bugs"   && <MarkdownBlock content={result.bugs} />}
          {tab === "tests"  && <MarkdownBlock content={result.tests} />}
        </div>
      </div>
    </div>
  );
}
