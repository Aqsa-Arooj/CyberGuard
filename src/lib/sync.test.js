// Tests the optional server copy and the API client, with a fake browser storage and a fake fetch.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";

const store = new Map();
Object.defineProperty(globalThis, "localStorage", {
  configurable: true,
  value: {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  },
});
globalThis.window = { dispatchEvent() {} };

let calls = [];
let respond = () => ({ ok: true, status: 200, json: async () => ({}) });
const mockFetch = async (url, opts) => {
  calls.push({ url, method: opts.method, headers: opts.headers, body: opts.body ? JSON.parse(opts.body) : undefined });
  return respond();
};
globalThis.fetch = mockFetch;

const { newToken, getToken, setSync, isSyncOn } = await import("./token.js");
const { addRecord, setLessonComplete, clearData, loadData } = await import("./storage.js");
const { getLastSyncError } = await import("./sync.js");
const { analyzeUrl, checkHealth, ApiError } = await import("../api/client.js");

const tick = () => new Promise((r) => setTimeout(r, 0));
const H = "b".repeat(64);

beforeEach(() => {
  globalThis.fetch = mockFetch;
  store.clear();
  calls = [];
  respond = () => ({ ok: true, status: 200, json: async () => ({}) });
});

test("token: random, URL-safe, long enough, persistent", () => {
  const a = newToken(), b = newToken();
  assert.match(a, /^[A-Za-z0-9_-]{43}$/);
  assert.notEqual(a, b);
  assert.ok(new Set(a).size >= 16);
  assert.equal(getToken(), getToken());
  store.set("cyberguard:token", "bad token!");
  assert.match(getToken(), /^[A-Za-z0-9_-]{43}$/); // invalid stored value is replaced
});

test("sync is off by default and nothing is sent", async () => {
  assert.equal(isSyncOn(), false);
  addRecord("fileChecks", { name: "a.txt", size: 1, hash: H, result: "Hashed" }, "x");
  addRecord("passwordChecks", { score: 50, label: "Fair" }, "x");
  setLessonComplete("malware", true);
  await tick();
  assert.equal(calls.length, 0);
  assert.equal(loadData().fileChecks.length, 1); // local history still works
});

test("sync on: records are copied with the token and only the allowed fields", async () => {
  setSync(true);
  const token = getToken();
  addRecord("fileChecks", { name: "a.txt", size: 5, hash: H, result: "Match" }, "x");
  addRecord("passwordChecks", { score: 70, label: "Strong", password: "LEAK-ME" }, "x");
  addRecord("quizResults", { setId: "general", setTitle: "T", score: 5, total: 7 }, "x");
  addRecord("urlChecks", { url: "https://a.example/", risk: "Low" }, "x");
  await tick();

  assert.equal(calls.length, 3); // URL checks are saved by the analyze request, not copied here
  assert.ok(calls.every((c) => c.headers["X-Client-Token"] === token));
  assert.deepEqual(calls[0].body, { name: "a.txt", size: 5, sha256: H, result: "Match" });
  assert.ok(calls[0].url.endsWith("/api/v1/files/checks") && calls[0].method === "POST");
  assert.deepEqual(calls[1].body, { score: 70, label: "Strong" });
  assert.ok(!JSON.stringify(calls).includes("LEAK-ME"));
  assert.deepEqual(calls[2].body, { set_id: "general", score: 5, total: 7 });
});

test("sync on: lesson changes are copied once per real change", async () => {
  setSync(true);
  setLessonComplete("malware", true);
  setLessonComplete("malware", true); // no change
  setLessonComplete("malware", false);
  await tick();
  assert.equal(calls.length, 2);
  assert.ok(calls[0].url.endsWith("/api/v1/progress/lessons/malware") && calls[0].method === "PUT");
  assert.deepEqual([calls[0].body, calls[1].body], [{ completed: true }, { completed: false }]);
});

test("sync on: deleting data also deletes the server copy", async () => {
  setSync(true);
  addRecord("passwordChecks", { score: 1, label: "Very weak" }, "x");
  calls = [];
  clearData();
  await tick();
  assert.equal(loadData().passwordChecks.length, 0);
  assert.equal(calls.length, 1);
  assert.ok(calls[0].method === "DELETE" && calls[0].url.endsWith("/api/v1/data"));
});

test("sync failure never breaks the app and is reported", async () => {
  setSync(true);
  globalThis.fetch = async () => { throw new TypeError("network down"); };
  addRecord("passwordChecks", { score: 1, label: "Very weak" }, "x");
  await tick();
  assert.equal(loadData().passwordChecks.length, 1);
  assert.match(getLastSyncError(), /not reachable/);
});

test("analyzeUrl: token only when server history is on", async () => {
  respond = () => ({ ok: true, status: 200, json: async () => ({ risk: "Low", score: 0, reasons: [], checks: [], display_url: "u", saved: false }) });
  await analyzeUrl("https://a.example");
  assert.equal(calls[0].headers["X-Client-Token"], undefined);
  assert.deepEqual(calls[0].body, { url: "https://a.example" });
  setSync(true);
  const res = await analyzeUrl("https://a.example");
  assert.equal(calls[1].headers["X-Client-Token"], getToken());
  assert.equal(res.risk, "Low");
});

test("API errors become clear messages", async () => {
  respond = () => ({ ok: false, status: 422, json: async () => ({ detail: "Only http:// and https:// URLs can be checked." }) });
  await assert.rejects(analyzeUrl("ftp://x"), (e) => e instanceof ApiError && /http/.test(e.message));
  respond = () => ({ ok: false, status: 429, json: async () => ({ detail: "Too many requests." }) });
  await assert.rejects(analyzeUrl("https://a.example"), /Too many/);
  respond = () => ({ ok: false, status: 500, json: async () => { throw new Error("not json"); } });
  await assert.rejects(analyzeUrl("https://a.example"), /500/);
  globalThis.fetch = async () => { throw new TypeError("Failed to fetch"); };
  await assert.rejects(checkHealth(), /not reachable/);
});
