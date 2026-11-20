import React, { useMemo } from "react";
import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import { buildReport, reportToMarkdown } from "../lib/report.js";
import { useData } from "../lib/useData.js";
import { lessons } from "../data/lessons.js";
import { quizSets } from "../data/quizzes.js";
import { Badge, Empty, PageHead, fmtDate } from "../components/ui.jsx";

function download(filename, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

const icons = { warning: AlertTriangle, info: Info, ok: CheckCircle2 };

export default function Reports() {
  const data = useData();
  // Re-built whenever the saved data changes. The time is the moment the report was built.
  const report = useMemo(() => buildReport(data, { lessons, quizSets }), [data]);
  const stamp = report.generatedAt.slice(0, 10);

  return (
    <>
      <PageHead
        eyebrow="REPORTS"
        title="Security Report"
        desc="A summary built only from your real activity in CyberGuard."
      />

      <div className="row no-print">
        <button className="btn" onClick={() => download(`cyberguard-report-${stamp}.md`, reportToMarkdown(report), "text/markdown")}>
          Download (Markdown)
        </button>
        <button className="btn ghost" onClick={() => download(`cyberguard-report-${stamp}.json`, JSON.stringify(report, null, 2), "application/json")}>
          Download (JSON)
        </button>
        <button className="btn ghost" onClick={() => window.print()}>Print / save as PDF</button>
      </div>

      <section className="panel glass">
        <p className="muted">{report.scope}</p>
        <p className="muted">Generated: {fmtDate(report.generatedAt)}</p>
      </section>

      <div className="stats">
        {[
          ["Completed checks", report.totals.checks],
          ["Quizzes taken", report.totals.quizzesTaken],
          ["Lessons completed", `${report.lessons.done}/${report.lessons.total}`],
        ].map(([label, value]) => (
          <div key={label} className="stat glass"><b>{value}</b><span>{label}</span></div>
        ))}
      </div>

      <section className="panel glass">
        <h2>Findings</h2>
        <ul className="checks">
          {report.findings.map((f) => {
            const Icon = icons[f.level] || Info;
            return (
              <li key={f.text} className={f.level === "warning" ? "bad" : f.level === "ok" ? "ok" : ""}>
                <Icon size={16} />{f.text}
              </li>
            );
          })}
        </ul>
      </section>

      <section className="panel glass">
        <h2>URL analysis</h2>
        <p className="muted">Low {report.urlRisk.Low} · Medium {report.urlRisk.Medium} · High {report.urlRisk.High}</p>
        {report.urlChecks.length === 0 ? <Empty>No URLs analyzed yet.</Empty> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>URL</th><th>Risk</th><th>When</th></tr></thead>
              <tbody>
                {report.urlChecks.map((u, i) => (
                  <tr key={i}><td className="mono break">{u.url}</td><td><Badge level={u.risk}>{u.risk}</Badge></td><td>{fmtDate(u.at)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel glass">
        <h2>File integrity</h2>
        <p className="muted">Hashed {report.fileResults.Hashed} · Match {report.fileResults.Match} · Mismatch {report.fileResults.Mismatch}</p>
        {report.fileChecks.length === 0 ? <Empty>No files checked yet.</Empty> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>File</th><th>SHA-256</th><th>Result</th><th>When</th></tr></thead>
              <tbody>
                {report.fileChecks.map((f, i) => (
                  <tr key={i}><td className="break">{f.name}</td><td className="mono break">{f.hash}</td><td>{f.result}</td><td>{fmtDate(f.at)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="panel glass">
        <h2>Passwords, quizzes and learning</h2>
        <p>
          {report.passwords.count
            ? `${report.passwords.count} password check(s), average score ${report.passwords.average}/100, ${report.passwords.weak} below 50.`
            : "No password checks recorded."}
        </p>
        <ul className="list">
          {report.quizzes.map((q) => (
            <li key={q.id}>
              <span>{q.title}</span>
              <b>{q.attempts ? `Best ${q.best}/${q.total}` : "Not taken"}</b>
              <small>{q.attempts} attempt{q.attempts === 1 ? "" : "s"}</small>
            </li>
          ))}
        </ul>
        <p>{report.lessons.done} of {report.lessons.total} lessons completed.</p>
      </section>
    </>
  );
}
