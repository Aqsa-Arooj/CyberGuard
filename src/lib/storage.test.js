// Damaged or tampered browser storage must never crash the app.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

const store = new Map();
Object.defineProperty(globalThis, "localStorage", {
  configurable: true,
  value: { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) },
});
globalThis.window = { dispatchEvent() {} };
globalThis.fetch = async () => { throw new Error("no network in this test"); };
const { loadData, addRecord } = await import("./storage.js");
const H = "c".repeat(64);
beforeEach(() => store.clear());

test("storage: not JSON, wrong type, or empty -> safe empty data", () => {
  for (const raw of ["{not json", "123", "null", '"text"', "[]", ""]) {
    store.set("cyberguard:v1", raw);
    const d = loadData();
    assert.deepEqual(Object.values(d).map((v) => v.length), [0, 0, 0, 0, 0, 0], raw);
  }
});

test("storage: malformed entries are dropped, valid ones are kept", () => {
  store.set("cyberguard:v1", JSON.stringify({
    urlChecks: [{ url: "https://a.example/", risk: "Low", at: "t" }, { url: 5 }, null, "x", { url: "u", risk: "Severe", at: "t" }],
    fileChecks: [{ name: "a", size: 1, hash: H, result: "Hashed", at: "t" }, { name: "a", size: 1, hash: "short", result: "Hashed", at: "t" }, {}],
    passwordChecks: [{ score: 5, label: "Weak", at: "t" }, { score: "5" }],
    lessons: ["malware", 7, null, { a: 1 }],
    quizResults: [{ setId: "g", setTitle: "T", score: 1, total: 7, at: "t" }, { setId: "g", setTitle: "T", score: 1, total: 0, at: "t" }],
    activity: [{ text: "x", at: "t" }, { text: 1 }],
  }));
  const d = loadData();
  assert.deepEqual([d.urlChecks.length, d.fileChecks.length, d.passwordChecks.length, d.lessons.length, d.quizResults.length, d.activity.length], [1, 1, 1, 1, 1, 1]);
  assert.deepEqual(d.lessons, ["malware"]);
});

test("storage: HTML in stored text stays plain text and records round-trip", () => {
  addRecord("passwordChecks", { score: 10, label: "<img src=x onerror=alert(1)>" }, "<script>alert(1)</script>");
  const d = loadData();
  assert.equal(d.activity[0].text, "<script>alert(1)</script>"); // stored as text; React shows it escaped
  assert.equal(d.passwordChecks.length, 1);
});

test("storage: lists are capped at 100 entries", () => {
  store.set("cyberguard:v1", JSON.stringify({ activity: Array.from({ length: 300 }, () => ({ text: "x", at: "t" })) }));
  assert.equal(loadData().activity.length, 100);
});
