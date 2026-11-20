// Password analysis. Runs ONLY in the browser. Nothing is sent or stored.

const COMMON = new Set([
  "password", "password1", "password123", "123456", "12345678", "123456789",
  "1234567890", "qwerty", "qwerty123", "qwertyuiop", "abc123", "111111",
  "000000", "letmein", "welcome", "welcome1", "admin", "admin123", "iloveyou",
  "monkey", "dragon", "football", "baseball", "login", "passw0rd", "p@ssw0rd",
  "master", "sunshine", "princess", "trustno1", "changeme", "secret",
]);

const KEYBOARD_ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890"];

function hasSequence(pw, len = 4) {
  const s = pw.toLowerCase();
  const sources = [
    "abcdefghijklmnopqrstuvwxyz",
    "0123456789",
    ...KEYBOARD_ROWS,
  ];
  for (const src of sources) {
    const rev = [...src].reverse().join("");
    for (let i = 0; i <= s.length - len; i++) {
      const chunk = s.slice(i, i + len);
      if (src.includes(chunk) || rev.includes(chunk)) return true;
    }
  }
  return false;
}

function hasRepeats(pw) {
  return /(.)\1{2,}/.test(pw) || /^(.{1,3})\1+$/.test(pw);
}

// Common "leet" swaps: p@ssw0rd -> password
function deLeet(pw) {
  const map = { "@": "a", "4": "a", "0": "o", "1": "l", "3": "e", "$": "s", "5": "s", "7": "t", "!": "i" };
  return [...pw.toLowerCase()].map((c) => map[c] ?? c).join("");
}

export function analyzePassword(pw) {
  const length = pw.length;
  const lower = /[a-z]/.test(pw);
  const upper = /[A-Z]/.test(pw);
  const digit = /[0-9]/.test(pw);
  const symbol = /[^A-Za-z0-9]/.test(pw);

  const lower1 = pw.toLowerCase();
  const isCommon = COMMON.has(lower1) || COMMON.has(deLeet(pw));
  const sequence = length >= 4 && hasSequence(pw);
  const repeats = length >= 3 && hasRepeats(pw);
  const year = /(19|20)\d{2}/.test(pw);
  const onlyLetters = length > 0 && /^[A-Za-z]+$/.test(pw);
  const onlyDigits = length > 0 && /^[0-9]+$/.test(pw);

  // Estimated entropy: length x log2(size of the character pool).
  let pool = 0;
  if (lower) pool += 26;
  if (upper) pool += 26;
  if (digit) pool += 10;
  if (symbol) pool += 33;
  const bits = pool ? length * Math.log2(pool) : 0;

  let score = Math.min(100, (bits / 70) * 100);
  if (sequence) score -= 15;
  if (repeats) score -= 15;
  if (year) score -= 5;
  if (onlyLetters || onlyDigits) score -= 10;
  if (isCommon) score = Math.min(score, 5);
  score = Math.max(0, Math.round(score));
  if (length === 0) score = 0;

  let label = "Very weak";
  if (score >= 85) label = "Very strong";
  else if (score >= 70) label = "Strong";
  else if (score >= 50) label = "Fair";
  else if (score >= 25) label = "Weak";

  const checks = [
    { name: "At least 12 characters", passed: length >= 12, detail: `${length} characters` },
    { name: "Lowercase letters (a-z)", passed: lower },
    { name: "Uppercase letters (A-Z)", passed: upper },
    { name: "Numbers (0-9)", passed: digit },
    { name: "Special characters (!@#...)", passed: symbol },
    { name: "Not a commonly used password", passed: !isCommon },
    { name: "No simple sequences (abcd, 1234, qwer)", passed: !sequence },
    { name: "No repeated characters (aaa, abab)", passed: !repeats },
  ];

  const weaknesses = [];
  if (length === 0) weaknesses.push("Type a password to analyze it.");
  else {
    if (isCommon) weaknesses.push("This is a very common password. Attackers try these first.");
    if (length < 12) weaknesses.push("It is short. Every extra character makes guessing much harder.");
    if (!lower || !upper) weaknesses.push("It does not mix uppercase and lowercase letters.");
    if (!digit) weaknesses.push("It has no numbers.");
    if (!symbol) weaknesses.push("It has no special characters.");
    if (sequence) weaknesses.push("It contains a simple sequence such as abcd, 1234 or qwer.");
    if (repeats) weaknesses.push("It contains repeated characters or a repeating pattern.");
    if (year) weaknesses.push("It contains a year. Dates are easy to guess.");
    if (onlyLetters) weaknesses.push("It uses letters only.");
    if (onlyDigits) weaknesses.push("It uses digits only.");
  }

  const suggestions = [
    "Use a passphrase: 4 or more random words, for example correct-horse-battery-staple style.",
    "Aim for 12 characters or more. Longer is better than complicated.",
    "Never reuse a password on two sites. Use a password manager to remember them.",
    "Avoid names, birthdays, pet names and keyboard patterns.",
    "Turn on multi-factor authentication (MFA) wherever it is offered.",
  ];

  return { length, score, label, bits: Math.round(bits), checks, weaknesses, suggestions };
}
