import React, { useState, useEffect } from "react";
import { api } from "../api/client";
import { useReview } from "../hooks/useReview";
import AgentLogs from "./AgentLogs";
import PRReviewCard from "./PRReviewCard";
import StatsPanel from "./StatsPanel";

function Spinner() {
  return (
    <span style={{
      display: "inline-block",
      width: 14,
      height: 14,
      border: "2px solid rgba(63,185,80,0.3)",
      borderTopColor: "var(--green)",
      borderRadius: "50%",
      animation: "spin 0.7s linear infinite",
      flexShrink: 0,
    }} />
  );
}

export default function Dashboard() {
  const [owner, setOwner] = useState("");
  const [repo, setRepo]   = useState("");
  const [pr, setPr]       = useState("");
  const [postComment, setPostComment] = useState(true);
  const [stats, setStats] = useState(null);

  const { status, result, error, logs, triggerReview, reset } = useReview();
  const isLoading = status === "loading";

  useEffect(() => {
    api.stats().then(setStats).catch(() => {});
  }, [status]);

  function handleSubmit(e) {
    e.preventDefault();
    if (!owner || !repo || !pr) return;
    triggerReview(owner, repo, parseInt(pr, 10), postComment);
  }

  return (
    <div style={{ maxWidth: 900, margin: "0 auto", padding: "32px 24px" }}>
      {/* Header */}
      <div style={{ marginBottom: 32 }}>
        <h1 style={{
          fontFamily: "var(--font-display)",
          fontSize: 32,
          fontWeight: 800,
          letterSpacing: "-0.03em",
          color: "var(--text-primary)",
          marginBottom: 6,
        }}>
          Code Review <span style={{ color: "var(--green)" }}>Agent</span>
        </h1>
        <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
          LangChain Agents + GPT-4 · Automated review, bug detection &amp; test generation
        </p>
      </div>

      {/* Stats */}
      {stats && (
        <div style={{ marginBottom: 28 }}>
          <StatsPanel stats={stats} />
        </div>
      )}

      {/* Review form */}
      <div className="card" style={{ marginBottom: 24 }}>
        <div style={{ fontSize: 11, color: "var(--text-muted)", letterSpacing: "0.08em", textTransform: "uppercase", marginBottom: 16 }}>
          ⬡ Trigger Review Workflow
        </div>

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
            <div style={{ flex: "1 1 160px" }}>
              <label style={{ display: "block", fontSize: 11, color: "var(--text-muted)", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Owner
              </label>
              <input
                className="input"
                placeholder="reshma-999"
                value={owner}
                onChange={(e) => setOwner(e.target.value)}
                required
                disabled={isLoading}
              />
            </div>
            <div style={{ flex: "1 1 160px" }}>
              <label style={{ display: "block", fontSize: 11, color: "var(--text-muted)", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.06em" }}>
                Repository
              </label>
              <input
                className="input"
                placeholder="my-repo"
                value={repo}
                onChange={(e) => setRepo(e.target.value)}
                required
                disabled={isLoading}
              />
            </div>
            <div style={{ flex: "0 1 120px" }}>
              <label style={{ display: "block", fontSize: 11, color: "var(--text-muted)", marginBottom: 6, textTransform: "uppercase", letterSpacing: "0.06em" }}>
                PR #
              </label>
              <input
                className="input"
                placeholder="42"
                type="number"
                min="1"
                value={pr}
                onChange={(e) => setPr(e.target.value)}
                required
                disabled={isLoading}
              />
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <input
              type="checkbox"
              id="postComment"
              checked={postComment}
              onChange={(e) => setPostComment(e.target.checked)}
              disabled={isLoading}
              style={{ accentColor: "var(--green)", width: 14, height: 14 }}
            />
            <label htmlFor="postComment" style={{ fontSize: 12, color: "var(--text-secondary)", cursor: "pointer" }}>
              Post review as GitHub PR comment
            </label>
          </div>

          <div style={{ display: "flex", gap: 10 }}>
            <button
              className="btn btn-primary"
              type="submit"
              disabled={isLoading || !owner || !repo || !pr}
              style={{ minWidth: 160 }}
            >
              {isLoading ? (
                <><Spinner /> Running Agents…</>
              ) : (
                <><span>▶</span> Run Review</>
              )}
            </button>
            {status !== "idle" && (
              <button className="btn btn-ghost" type="button" onClick={reset}>
                Clear
              </button>
            )}
          </div>
        </form>
      </div>

      {/* Agent logs */}
      {(logs.length > 0 || isLoading) && (
        <div style={{ marginBottom: 24 }}>
          <AgentLogs logs={logs} isRunning={isLoading} />
        </div>
      )}

      {/* Error */}
      {error && (
        <div style={{
          background: "rgba(248,81,73,0.08)",
          border: "1px solid var(--red-dim)",
          borderRadius: "var(--radius)",
          padding: "12px 16px",
          color: "var(--red)",
          fontSize: 12,
          marginBottom: 24,
        }}>
          <strong>✗ Error:</strong> {error}
        </div>
      )}

      {/* Result */}
      {result && <PRReviewCard result={result} />}
    </div>
  );
}
