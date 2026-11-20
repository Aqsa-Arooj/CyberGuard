import React, { useState } from "react";
import { API_BASE, checkHealth } from "../api/client.js";
import { isSyncOn, setSync } from "../lib/token.js";
import { clearData, loadData } from "../lib/storage.js";
import { PageHead } from "../components/ui.jsx";

export default function Settings() {
  const [msg, setMsg] = useState("");
  const [sync, setSyncState] = useState(isSyncOn());
  const [status, setStatus] = useState("");

  function toggleSync(e) {
    setSync(e.target.checked);
    setSyncState(e.target.checked);
  }

  async function testConnection() {
    setStatus("Checking...");
    try {
      const h = await checkHealth();
      setStatus(`Connected. Backend version ${h.version}.`);
    } catch (err) {
      setStatus(err.message);
    }
  }

  function exportData() {
    const blob = new Blob([JSON.stringify(loadData(), null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "cyberguard-data.json";
    a.click();
    URL.revokeObjectURL(url);
    setMsg("Your data was downloaded.");
  }

  function wipe() {
    if (window.confirm("Delete all CyberGuard history, quiz results and lesson progress from this browser (and from the server if you turned on server history)?")) {
      clearData();
      setMsg("All saved data was deleted.");
    }
  }

  return (
    <>
      <PageHead eyebrow="SETTINGS" title="Settings and Privacy" desc="CyberGuard has no accounts. Your data stays in this browser." />

      <section className="panel glass">
        <h2>Your data</h2>
        <p>Saved on this device only: URL check history, file names with their hashes, password check scores, lesson progress, quiz scores and activity.</p>
        <p className="muted">Passwords and file contents are never saved.</p>
        <div className="row">
          <button className="btn" onClick={exportData}>Download my data</button>
          <button className="btn danger" onClick={wipe}>Delete all my data</button>
        </div>
        {msg && <p role="status" className="muted">{msg}</p>}
      </section>

      <section className="panel glass">
        <h2>Connection</h2>
        <p>Backend address: <span className="mono">{API_BASE}</span></p>
        <p className="muted">Change it by setting VITE_API_URL in a .env file (see .env.example).</p>
        <div className="row">
          <button className="btn ghost" onClick={testConnection}>Test connection</button>
          {status && <span role="status" className="muted">{status}</span>}
        </div>
        <p>
          The URL Checker always sends the URL text to the backend for analysis. The backend never opens the
          link. Nothing else is sent unless you turn on server history below.
        </p>
        <label className="toggle">
          <input type="checkbox" checked={sync} onChange={toggleSync} />
          Save history on the server (off by default)
        </label>
        <p className="muted">
          When on, a copy of your URL checks (without query strings), file names and hashes, password scores,
          quiz scores and lesson progress is stored on the server under a random anonymous token kept in this
          browser. It is not an account. Anyone with the token can read that history. "Delete all my data" also
          removes the server copy.
        </p>
      </section>
    </>
  );
}
