import React, { useEffect, useRef } from "react";

const LOG_COLORS = {
  system:  "var(--text-muted)",
  agent:   "var(--blue)",
  success: "var(--green)",
  error:   "var(--red)",
  info:    "var(--text-secondary)",
};

const LOG_PREFIX = {
  system:  "SYS",
  agent:   "AGT",
  success: " OK",
  error:   "ERR",
  info:    "INF",
};

function Cursor() {
  return (
    <span style={{
      display: "inline-block",
      width: 7,
      height: 13,
      background: "var(--green)",
      marginLeft: 2,
      verticalAlign: "middle",
      animation: "blink 1s step-end infinite",
    }} />
  );
}

export default function AgentLogs({ logs, isRunning }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  return (
    <div style={{
      background: "var(--bg-0)",
      border: "1px solid var(--border)",
      borderRadius: "var(--radius)",
      fontFamily: "var(--font-mono)",
      fontSize: 12,
      lineHeight: 1.7,
      overflow: "hidden",
    }}>
      {/* Header bar */}
      <div style={{
        padding: "8px 16px",
        borderBottom: "1px solid var(--border)",
        display: "flex",
        alignItems: "center",
        gap: 8,
        background: "var(--bg-1)",
      }}>
        <div style={{ display: "flex", gap: 6 }}>
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#ff5f57", display: "inline-block" }} />
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#febc2e", display: "inline-block" }} />
          <span style={{ width: 10, height: 10, borderRadius: "50%", background: "#28c840", display: "inline-block" }} />
        </div>
        <span style={{ fontSize: 11, color: "var(--text-muted)", marginLeft: 8 }}>
          agent.log — {isRunning ? (
            <span style={{ color: "var(--green)" }}>● running</span>
          ) : (
            <span style={{ color: "var(--text-muted)" }}>● idle</span>
          )}
        </span>
      </div>

      {/* Log lines */}
      <div style={{ padding: "12px 16px", minHeight: 160, maxHeight: 320, overflowY: "auto" }}>
        {logs.length === 0 ? (
          <div style={{ color: "var(--text-muted)" }}>
            <span style={{ color: "var(--green-dim)" }}>$</span> awaiting workflow trigger…{isRunning && <Cursor />}
          </div>
        ) : (
          logs.map((log) => {
            const ts = new Date(log.ts).toLocaleTimeString("en-US", { hour12: false });
            return (
              <div key={log.id} style={{ display: "flex", gap: 12, marginBottom: 2, animation: "slide-in 0.2s ease forwards" }}>
                <span style={{ color: "var(--text-muted)", flexShrink: 0, width: 60 }}>{ts}</span>
                <span style={{ color: LOG_COLORS[log.type] || "var(--text-secondary)", flexShrink: 0, width: 28, opacity: 0.7 }}>
                  [{LOG_PREFIX[log.type] || "INF"}]
                </span>
                <span style={{ color: LOG_COLORS[log.type] || "var(--text-secondary)" }}>{log.msg}</span>
              </div>
            );
          })
        )}
        {isRunning && logs.length > 0 && (
          <div style={{ display: "flex", gap: 12, marginTop: 4 }}>
            <span style={{ color: "var(--text-muted)", width: 60 }}>&nbsp;</span>
            <span style={{ color: "var(--text-muted)", width: 28 }}>&nbsp;</span>
            <Cursor />
          </div>
        )}
        <div ref={endRef} />
      </div>
    </div>
  );
}
