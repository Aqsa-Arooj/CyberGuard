import React, { useMemo, useState } from "react";
import { CheckCircle2, XCircle, Eye, EyeOff } from "lucide-react";
import { analyzePassword } from "../lib/passwordAnalyzer.js";
import { addRecord } from "../lib/storage.js";
import { PageHead, ProgressBar } from "../components/ui.jsx";

export default function PasswordCheck() {
  const [pw, setPw] = useState("");
  const [show, setShow] = useState(false);
  const [saved, setSaved] = useState(false);
  const r = useMemo(() => analyzePassword(pw), [pw]);

  function save() {
    // Only the score and label are saved. The password is never saved.
    addRecord("passwordChecks", { score: r.score, label: r.label }, `Checked a password: ${r.label} (${r.score}/100)`);
    setSaved(true);
  }

  return (
    <>
      <PageHead
        eyebrow="TOOL"
        title="Password Strength Checker"
        desc="Your password is analyzed here in your browser. It is never sent anywhere or saved. Do not test a password you use for real accounts if you share this screen."
      />

      <section className="panel glass">
        <label htmlFor="pw" className="label">Password to analyze</label>
        <div className="input-row nowrap">
          <input
            id="pw"
            type={show ? "text" : "password"}
            value={pw}
            onChange={(e) => { setPw(e.target.value); setSaved(false); }}
            autoComplete="off"
            autoCorrect="off"
            autoCapitalize="off"
            spellCheck={false}
            placeholder="Type a password..."
            maxLength={128}
          />
          <button className="btn ghost icon-btn" onClick={() => setShow((s) => !s)} aria-label={show ? "Hide password" : "Show password"}>
            {show ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>

        <div className="row between">
          <b>{r.label}</b>
          <span className="muted">Score {r.score}/100 · about {r.bits} bits</span>
        </div>
        <ProgressBar value={r.score} label="Password strength score" />

        {pw && (
          <>
            <h3>Checks</h3>
            <ul className="checks">
              {r.checks.map((c) => (
                <li key={c.name} className={c.passed ? "ok" : "bad"}>
                  {c.passed ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                  {c.name}
                </li>
              ))}
            </ul>

            <h3>Weaknesses</h3>
            {r.weaknesses.length ? (
              <ul className="bullets">{r.weaknesses.map((w) => <li key={w}>{w}</li>)}</ul>
            ) : (
              <p className="muted">No obvious weaknesses found.</p>
            )}

            <div className="row">
              <button className="btn ghost" onClick={save} disabled={saved}>
                {saved ? "Saved to dashboard" : "Add result to dashboard"}
              </button>
              <small className="muted">Saves only the score, never the password.</small>
            </div>
          </>
        )}
      </section>

      <section className="panel glass">
        <h2>How to make stronger passwords</h2>
        <ul className="bullets">{r.suggestions.map((s) => <li key={s}>{s}</li>)}</ul>
        <p className="muted">
          This score is an estimate based on length, variety and common patterns. It cannot know if your
          password appeared in a past data breach.
        </p>
      </section>
    </>
  );
}
