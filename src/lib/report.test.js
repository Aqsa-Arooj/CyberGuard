import { test } from "node:test";
import assert from "node:assert/strict";
import { buildReport, reportToMarkdown } from "./report.js";
import { lessons } from "../data/lessons.js";
import { quizSets } from "../data/quizzes.js";

const ctx = { lessons, quizSets };
const empty = () => ({ urlChecks: [], fileChecks: [], passwordChecks: [], lessons: [], quizResults: [], activity: [] });
const NOW = new Date("2026-11-20T10:00:00Z");
const H = "a".repeat(64);

test("report: empty activity says so and invents nothing", () => {
  const r = buildReport(empty(), ctx, NOW);
  assert.equal(r.hasData, false);
  assert.deepEqual(r.totals, { checks: 0, urls: 0, files: 0, passwords: 0, quizzesTaken: 0 });
  assert.equal(r.passwords.average, null);
  assert.equal(r.findings.length, 1);
  assert.match(r.findings[0].text, /No activity/);
  assert.equal(r.generatedAt, "2026-11-20T10:00:00.000Z");
  assert.match(reportToMarkdown(r), /not a security audit/);
});

test("report: counts come from the real records", () => {
  const d = empty();
  d.urlChecks = [
    { url: "https://a.example/", risk: "High", at: "t3" },
    { url: "https://b.example/", risk: "Low", at: "t2" },
    { url: "https://c.example/", risk: "Medium", at: "t1" },
  ];
  d.fileChecks = [
    { name: "a.txt", size: 1, hash: H, result: "Mismatch", at: "t" },
    { name: "a.txt", size: 1, hash: H, result: "Match", at: "t" },
    { name: "b.txt", size: 1, hash: H, result: "Hashed", at: "t" },
  ];
  d.passwordChecks = [{ score: 20, label: "Weak", at: "t" }, { score: 90, label: "Very strong", at: "t" }];
  d.quizResults = [
    { setId: "general", setTitle: "x", score: 3, total: 7, at: "t2" },
    { setId: "general", setTitle: "x", score: 5, total: 7, at: "t1" },
  ];
  d.lessons = ["malware", "encryption", "not-a-real-lesson"];
  const r = buildReport(d, ctx, NOW);

  assert.deepEqual(r.urlRisk, { Low: 1, Medium: 1, High: 1 });
  assert.deepEqual(r.fileResults, { Hashed: 1, Match: 1, Mismatch: 1 });
  assert.equal(r.totals.checks, 8);
  assert.deepEqual(r.passwords, { count: 2, average: 55, weak: 1 });
  const general = r.quizzes.find((q) => q.id === "general");
  assert.deepEqual([general.attempts, general.best, general.bestPercent, general.latest], [2, 5, 71, 3]);
  assert.equal(r.quizzes.find((q) => q.id === "phishing").best, null);
  assert.equal(r.lessons.done, 2); // unknown lesson ids are ignored
  assert.equal(r.lessons.remaining.length, 9);
});

test("report: findings follow the data", () => {
  const d = empty();
  d.urlChecks = [{ url: "https://a.example/", risk: "High", at: "t" }];
  d.fileChecks = [{ name: "a", size: 1, hash: H, result: "Mismatch", at: "t" }];
  d.passwordChecks = [{ score: 10, label: "Very weak", at: "t" }];
  d.quizResults = [{ setId: "phishing", setTitle: "x", score: 2, total: 6, at: "t" }];
  const texts = buildReport(d, ctx, NOW).findings.map((f) => f.text).join("\n");
  assert.match(texts, /1 analyzed URL\(s\) were rated High/);
  assert.match(texts, /did not match the expected hash/);
  assert.match(texts, /scored below 50/);
  assert.match(texts, /33%/);
});

test("report: clean activity gives an all-clear, not a warning", () => {
  const d = empty();
  d.urlChecks = [{ url: "https://a.example/", risk: "Low", at: "t" }];
  const r = buildReport(d, ctx, NOW);
  assert.deepEqual(r.findings.map((f) => f.level), ["ok"]);
});

test("report: lists are capped at 25 rows but totals count everything", () => {
  const d = empty();
  d.urlChecks = Array.from({ length: 40 }, (_, i) => ({ url: `https://e${i}.example/`, risk: "Low", at: "t" }));
  const r = buildReport(d, ctx, NOW);
  assert.equal(r.urlChecks.length, 25);
  assert.equal(r.totals.urls, 40);
});

test("report: no password-like data can appear (only scores)", () => {
  const d = empty();
  d.passwordChecks = [{ score: 60, label: "Fair", at: "t", password: "SHOULD-NEVER-APPEAR" }];
  const text = JSON.stringify(buildReport(d, ctx, NOW)) + reportToMarkdown(buildReport(d, ctx, NOW));
  assert.ok(!text.includes("SHOULD-NEVER-APPEAR"));
});

test("markdown: table cells cannot be broken by special characters", () => {
  const d = empty();
  d.fileChecks = [{ name: "evil|name`\nnew line.txt", size: 1, hash: H, result: "Hashed", at: "t" }];
  d.urlChecks = [{ url: "https://x.example/a|b", risk: "Low", at: "t" }];
  const md = reportToMarkdown(buildReport(d, ctx, NOW));
  const row = md.split("\n").find((l) => l.includes("evil"));
  assert.equal(row.split("|").length, 6); // exactly 4 columns: | a | b | c | d |
  assert.ok(!row.includes("\n"));
  assert.equal(md.split("\n").find((l) => l.includes("x.example")).split("|").length, 5);
});
