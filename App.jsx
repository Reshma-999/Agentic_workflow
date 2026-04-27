import React, { useState } from "react";
import Sidebar from "./components/Sidebar";
import Dashboard from "./components/Dashboard";

const PLACEHOLDER = ({ label }) => (
  <div style={{ padding: 40, color: "var(--text-muted)", fontFamily: "var(--font-mono)" }}>
    <span style={{ color: "var(--green)" }}>$</span> {label} — coming soon
  </div>
);

export default function App() {
  const [page, setPage] = useState("dashboard");

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <Sidebar active={page} onNav={setPage} />
      <main style={{ flex: 1, overflow: "auto" }}>
        {page === "dashboard" && <Dashboard />}
        {page === "review"    && <Dashboard />}
        {page === "history"   && <PLACEHOLDER label="Review history" />}
        {page === "settings"  && <PLACEHOLDER label="Settings" />}
      </main>
    </div>
  );
}
