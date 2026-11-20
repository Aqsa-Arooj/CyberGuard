import React from "react";
import { Link } from "react-router-dom";
import { useData } from "../lib/useData.js";
import { lessons } from "../data/lessons.js";
import { Badge, Empty, PageHead, ProgressBar, fmtDate } from "../components/ui.jsx";

// Every number here is calculated from the user's real saved activity. Nothing is pre-filled.
export default function Dashboard() {
  const d = useData();
  const totalChecks = d.urlChecks.length + d.fileChecks.length + d.passwordChecks.length;
  const lessonPct = Math.round((d.lessons.length / lessons.length) * 100);
  const avg = d.quizResults.length
    ? Math.round(
        (d.quizResults.reduce((s, r) => s + r.score / r.total, 0) / d.quizResults.length) * 100,
      )
    : null;

  const stats = [
    ["Completed security checks", totalChecks],
    ["URLs analyzed", d.urlChecks.length],
    ["Files hashed", d.fileChecks.length],
    ["Quizzes taken", d.quizResults.length],
    ["Lessons completed", `${d.lessons.length}/${lessons.length}`],
    ["Average quiz score", avg === null ? "-" : `${avg}%`],
  ];

  return (
    <>
      <PageHead
        eyebrow="OVERVIEW"
        title="Security Dashboard"
        desc="Everything here comes from your own activity, saved only in this browser."
      />

      <div className="stats">
        {stats.map(([label, value]) => (
          <div key={label} className="stat glass">
            <b>{value}</b>
            <span>{label}</span>
          </div>
        ))}
      </div>

      <div className="two-col">
        <section className="panel glass">
          <h2>Learning progress</h2>
          <ProgressBar value={lessonPct} label="Lessons completed" />
          <p className="muted">{lessonPct}% of lessons completed. <Link to="/academy">Open Academy</Link></p>
        </section>

        <section className="panel glass">
          <h2>Quiz results</h2>
          {d.quizResults.length === 0 ? (
            <Empty>No quizzes taken yet. <Link to="/quiz">Take a quiz</Link></Empty>
          ) : (
            <ul className="list">
              {d.quizResults.slice(0, 5).map((r, i) => (
                <li key={i}>
                  <span>{r.setTitle}</span>
                  <b>{r.score}/{r.total}</b>
                  <small>{fmtDate(r.at)}</small>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <section className="panel glass">
        <h2>URL analysis history</h2>
        {d.urlChecks.length === 0 ? (
          <Empty>No URL checks yet. <Link to="/url-checker">Check a URL</Link></Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>URL</th><th>Risk</th><th>When</th></tr></thead>
              <tbody>
                {d.urlChecks.slice(0, 10).map((u, i) => (
                  <tr key={i}>
                    <td className="mono break">{u.url}</td>
                    <td><Badge level={u.risk}>{u.risk}</Badge></td>
                    <td>{fmtDate(u.at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel glass">
        <h2>File integrity history</h2>
        {d.fileChecks.length === 0 ? (
          <Empty>No file checks yet. <Link to="/file-integrity">Hash a file</Link></Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>File</th><th>SHA-256</th><th>Result</th><th>When</th></tr></thead>
              <tbody>
                {d.fileChecks.slice(0, 10).map((f, i) => (
                  <tr key={i}>
                    <td className="break">{f.name}</td>
                    <td className="mono break">{f.hash.slice(0, 16)}...</td>
                    <td>{f.result}</td>
                    <td>{fmtDate(f.at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel glass">
        <h2>Recent activity</h2>
        {d.activity.length === 0 ? (
          <Empty>Nothing yet. Use a tool or read a lesson and it will appear here.</Empty>
        ) : (
          <ul className="list">
            {d.activity.slice(0, 10).map((a, i) => (
              <li key={i}><span>{a.text}</span><small>{fmtDate(a.at)}</small></li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
