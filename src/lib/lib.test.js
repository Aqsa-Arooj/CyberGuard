// Run with: npm test   (uses Node's built-in test runner, no extra packages)
import { test } from "node:test";
import assert from "node:assert/strict";
import { analyzePassword } from "./passwordAnalyzer.js";
import { sha256Text, sha256File, isValidSha256, hashesMatch } from "./sha256.js";
import { quizSets } from "../data/quizzes.js";
import { lessons } from "../data/lessons.js";

test("password: empty password scores 0", () => {
  assert.equal(analyzePassword("").score, 0);
});

test("password: common passwords are very weak, even with leet swaps", () => {
  assert.equal(analyzePassword("password").label, "Very weak");
  assert.ok(analyzePassword("P@ssw0rd").score <= 5);
  assert.ok(analyzePassword("123456").score <= 5);
});

test("password: sequences and repeats are detected", () => {
  const seq = analyzePassword("Abcd1234xyz!");
  assert.equal(seq.checks.find((c) => c.name.startsWith("No simple sequences")).passed, false);
  const rep = analyzePassword("aaaaBBBB1111!!");
  assert.equal(rep.checks.find((c) => c.name.startsWith("No repeated")).passed, false);
});

test("password: long random passphrase scores higher than short mixed password", () => {
  const strong = analyzePassword("Tulip-Granite-Voyage-Lantern-82");
  const short = analyzePassword("Xk3!pQ");
  assert.ok(strong.score > short.score);
  assert.ok(strong.score >= 70);
});

test("password: result never contains the password itself", () => {
  const pw = "MySecretValue#9182";
  assert.ok(!JSON.stringify(analyzePassword(pw)).includes(pw));
});

test("sha256: known test vectors", async () => {
  assert.equal(
    await sha256Text(""),
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  );
  assert.equal(
    await sha256Text("abc"),
    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
  );
});

test("sha256: file hash equals text hash, and one changed byte changes the hash", async () => {
  const a = await sha256File(new File(["hello world"], "a.txt"));
  const b = await sha256File(new File(["hello world"], "copy.txt"));
  const c = await sha256File(new File(["hello worle"], "c.txt"));
  assert.equal(a, b);
  assert.notEqual(a, c);
  assert.equal(a, await sha256Text("hello world"));
});

test("sha256: validation and case-insensitive compare", () => {
  const h = "BA7816BF8F01CFEA414140DE5DAE2223B00361A396177A9CB410FF61F20015AD";
  assert.ok(isValidSha256(h));
  assert.ok(isValidSha256(`  ${h.toLowerCase()}  `));
  assert.ok(!isValidSha256("xyz"));
  assert.ok(!isValidSha256(h + "0"));
  assert.ok(hashesMatch(h, ` ${h.toLowerCase()} `));
  assert.ok(!hashesMatch(h, "0".repeat(64)));
});

test("content: quiz answers are valid indexes and lessons are complete", () => {
  for (const set of quizSets) {
    for (const q of set.questions) {
      assert.ok(q.answer >= 0 && q.answer < q.options.length, q.q);
    }
  }
  assert.equal(lessons.length, 11);
  assert.equal(new Set(lessons.map((l) => l.id)).size, 11);
});
