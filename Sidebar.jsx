import React from "react";

const NAV = [
  { id: "dashboard", label: "Dashboard", icon: "◈" },
  { id: "review", label: "Review PR", icon: "⬡" },
  { id: "history", label: "History", icon: "◷" },
  { id: "settings", label: "Settings", icon: "◎" },
];

export default function Sidebar({ active, onNav }) {
  return (
    <aside style={{
      width: 220,
      minHeight: "100vh",
      background: "var(--bg-1)",
      borderRight: "1px solid var(--border)",
      display: "flex",
      flexDirection: "column",
      padding: "0",
      flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{
        padding: "24px 20px 20px",
        borderBottom: "1px solid var(--border)",
      }}>
        <div style={{ fontFamily: "var(--font-display)", fontWeight: 800, fontSize: 18, color: "var(--green)", letterSpacing: "-0.02em" }}>
          AGENTIC<span style={{ color: "var(--text-secondary)" }}>.AI</span>
        </div>
        <div style={{ fontSize: 10, color: "var(--text-muted)", marginTop: 4, fontFamily: "var(--font-mono)" }}>
          Code Review Automation
        </div>
      </div>

      {/* Nav */}
      <nav style={{ padding: "12px 8px", flex: 1 }}>
        {NAV.map((item) => (
          <button
            key={item.id}
            onClick={() => onNav(item.id)}
            style={{
              display: "flex",
              alignItems: "center",
              gap: 10,
              width: "100%",
              padding: "9px 12px",
              borderRadius: "var(--radius)",
              border: "none",
              background: active === item.id ? "var(--green-glow)" : "transparent",
              color: active === item.id ? "var(--green)" : "var(--text-secondary)",
              cursor: "pointer",
              fontSize: 12,
              fontFamily: "var(--font-mono)",
              fontWeight: active === item.id ? 500 : 400,
              borderLeft: active === item.id ? "2px solid var(--green)" : "2px solid transparent",
              marginBottom: 2,
              transition: "all 0.15s",
              textAlign: "left",
            }}
          >
            <span style={{ fontSize: 14 }}>{item.icon}</span>
            {item.label}
          </button>
        ))}
      </nav>

      {/* Bottom */}
      <div style={{
        padding: "16px 20px",
        borderTop: "1px solid var(--border)",
        fontSize: 10,
        color: "var(--text-muted)",
        lineHeight: 1.8,
      }}>
        <div>GPT-4o · LangChain</div>
        <div>GitHub API · FastAPI</div>
        <div style={{ marginTop: 6, color: "var(--green)", opacity: 0.7 }}>
          ● system online
        </div>
      </div>
    </aside>
  );
}
