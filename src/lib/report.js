// Security report builder. It only summarizes the user's REAL saved activity.
// Nothing is estimated or invented. With no activity, the report says so.

export const REPORT_SCOPE =
  "This report summarizes your activity inside CyberGuard. It is not a security audit of your devices, accounts or network.";

const count = (list, key, value) => list.filter((x) => x[key] === value).length;

export function buildReport(data, { lessons, quizSets }, now = new Date()) {
  const urls = data.urlChecks;
  const files = data.fileChecks;
  const pws = data.passwordChecks;

  const urlRisk = { Low: count(urls, "risk", "Low"), Medium: count(urls, "risk", "Medium"), High: count(urls, "risk", "High") };
  const fileResults = {
    Hashed: count(files, "result", "Hashed"),
    Match: count(files, "result", "Match"),
    Mismatch: count(files, "result", "Mismatch"),
  };
  const pwAverage = pws.length ? Math.round(pws.reduce((s, p) => s + p.score, 0) / pws.length) : null;
  const pwWeak = pws.filter((p) => p.score < 50).length;

  const quizzes = quizSets.map((set) => {
    const mine = data.quizResults.filter((r) => r.setId === set.id);
    const best = mine.length ? Math.max(...mine.map((r) => r.score)) : null;
    return {
      id: set.id,
      title: set.title,
      total: set.questions.length,
      attempts: mine.length,
      best,
      bestPercent: best === null ? null : Math.round((best / set.questions.length) * 100),
      latest: mine.length ? mine[0].score : null, // newest first
    };
  });

  const doneIds = lessons.filter((l) => data.lessons.includes(l.id)).map((l) => l.id);
  const remaining = lessons.filter((l) => !data.lessons.includes(l.id)).map((l) => l.title);

  const totalChecks = urls.length + files.length + pws.length;
  const hasData = totalChecks + data.quizResults.length + doneIds.length > 0;

  // Findings are produced by fixed rules from the numbers above.
  const findings = [];
  if (urlRisk.High > 0)
    findings.push({ level: "warning", text: `${urlRisk.High} analyzed URL(s) were rated High risk. Do not open them or enter any information there.` });
  if (urlRisk.Medium > 0)
    findings.push({ level: "info", text: `${urlRisk.Medium} analyzed URL(s) were rated Medium risk. Verify them another way before trusting them.` });
  if (fileResults.Mismatch > 0)
    findings.push({ level: "warning", text: `${fileResults.Mismatch} file comparison(s) did not match the expected hash. The file content differs. Download it again from a trusted source and re-check.` });
  if (pwWeak > 0)
    findings.push({ level: "warning", text: `${pwWeak} password check(s) scored below 50. Prefer long passphrases and a password manager.` });
  for (const q of quizzes) {
    if (q.bestPercent !== null && q.bestPercent < 70)
      findings.push({ level: "info", text: `Your best score on "${q.title}" is ${q.bestPercent}%. Review the related lessons and try again.` });
  }
  if (remaining.length > 0 && doneIds.length > 0)
    findings.push({ level: "info", text: `${remaining.length} of ${lessons.length} lessons are still not completed.` });
  if (!hasData) findings.push({ level: "info", text: "No activity has been recorded yet, so there is nothing to report." });
  if (hasData && findings.length === 0)
    findings.push({ level: "ok", text: "No warnings from your recorded activity." });

  return {
    generatedAt: now.toISOString(),
    scope: REPORT_SCOPE,
    hasData,
    totals: { checks: totalChecks, urls: urls.length, files: files.length, passwords: pws.length, quizzesTaken: data.quizResults.length },
    urlRisk,
    urlChecks: urls.slice(0, 25).map(({ url, risk, at }) => ({ url, risk, at })),
    fileResults,
    fileChecks: files.slice(0, 25).map(({ name, size, hash, result, at }) => ({ name, size, hash, result, at })),
    passwords: { count: pws.length, average: pwAverage, weak: pwWeak },
    quizzes,
    lessons: { done: doneIds.length, total: lessons.length, remaining },
    findings,
  };
}

// Makes text safe to place inside a Markdown table cell or code span.
const cell = (value) => "`" + String(value).replace(/[`\r\n|]/g, " ") + "`";

export function reportToMarkdown(r) {
  const L = [];
  L.push("# CyberGuard Security Report", "", `Generated: ${r.generatedAt}`, "", `> ${r.scope}`, "");
  L.push("## Summary", "");
  L.push(`- Completed security checks: ${r.totals.checks} (URLs ${r.totals.urls}, files ${r.totals.files}, passwords ${r.totals.passwords})`);
  L.push(`- Quizzes taken: ${r.totals.quizzesTaken}`);
  L.push(`- Lessons completed: ${r.lessons.done} of ${r.lessons.total}`, "");

  L.push("## Findings", "");
  for (const f of r.findings) L.push(`- [${f.level.toUpperCase()}] ${f.text}`);
  L.push("");

  L.push("## URL analysis", "", `Low: ${r.urlRisk.Low} | Medium: ${r.urlRisk.Medium} | High: ${r.urlRisk.High}`, "");
  if (r.urlChecks.length) {
    L.push("| URL | Risk | When |", "|---|---|---|");
    for (const u of r.urlChecks) L.push(`| ${cell(u.url)} | ${u.risk} | ${u.at} |`);
    L.push("");
  }

  L.push("## File integrity", "", `Hashed: ${r.fileResults.Hashed} | Match: ${r.fileResults.Match} | Mismatch: ${r.fileResults.Mismatch}`, "");
  if (r.fileChecks.length) {
    L.push("| File | SHA-256 | Result | When |", "|---|---|---|---|");
    for (const f of r.fileChecks) L.push(`| ${cell(f.name)} | ${cell(f.hash)} | ${f.result} | ${f.at} |`);
    L.push("");
  }

  L.push("## Password checks", "");
  L.push(r.passwords.count
    ? `${r.passwords.count} check(s), average score ${r.passwords.average}/100, ${r.passwords.weak} below 50. (Passwords are never stored. Only scores.)`
    : "No password checks recorded.");
  L.push("");

  L.push("## Quizzes", "");
  for (const q of r.quizzes)
    L.push(`- ${q.title}: ${q.attempts ? `best ${q.best}/${q.total} (${q.bestPercent}%), ${q.attempts} attempt(s)` : "not taken"}`);
  L.push("");

  L.push("## Learning progress", "", `${r.lessons.done} of ${r.lessons.total} lessons completed.`);
  if (r.lessons.remaining.length) L.push("", `Remaining: ${r.lessons.remaining.join(", ")}`);
  L.push("");
  return L.join("\n");
}
