import { useState, useCallback } from "react";
import { api } from "../api/client";

export function useReview() {
  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [logs, setLogs] = useState([]);

  const addLog = useCallback((msg, type = "info") => {
    setLogs((prev) => [
      ...prev,
      { id: Date.now() + Math.random(), msg, type, ts: new Date().toISOString() },
    ]);
  }, []);

  const triggerReview = useCallback(
    async (owner, repo, prNumber, postComment) => {
      setStatus("loading");
      setResult(null);
      setError(null);
      setLogs([]);

      addLog(`Initialising agents for ${owner}/${repo}#${prNumber} …`, "system");
      addLog("Agent: CodeReview — fetching diff …", "agent");

      try {
        // Simulated step logs for UI feedback (real steps come from backend)
        const steps = [
          [600,  "Agent: CodeReview — analysing code quality …", "agent"],
          [1200, "Agent: BugDetection — scanning for vulnerabilities …", "agent"],
          [2000, "Agent: BugDetection — checking for secrets …", "agent"],
          [2800, "Agent: TestGeneration — identifying untested functions …", "agent"],
          [3600, "Assembling unified review …", "system"],
        ];
        const timers = steps.map(([delay, msg, type]) =>
          setTimeout(() => addLog(msg, type), delay)
        );

        const data = await api.reviewPR(owner, repo, prNumber, postComment);

        timers.forEach(clearTimeout);
        addLog(`✓ Review complete in ${data.duration_s}s (${data.cot_steps} CoT steps)`, "success");
        if (data.comment_url) addLog(`✓ Posted to GitHub: ${data.comment_url}`, "success");

        setResult(data);
        setStatus("success");
      } catch (err) {
        addLog(`✗ Error: ${err.message}`, "error");
        setError(err.message);
        setStatus("error");
      }
    },
    [addLog]
  );

  const reset = useCallback(() => {
    setStatus("idle");
    setResult(null);
    setError(null);
    setLogs([]);
  }, []);

  return { status, result, error, logs, triggerReview, reset };
}
