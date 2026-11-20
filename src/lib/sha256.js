// SHA-256 hashing in the browser using the Web Crypto API.
// Files are read into memory only to compute the hash. They are never uploaded or stored.
// Note: crypto.subtle only works on https:// pages or http://localhost.

export const MAX_FILE_BYTES = 200 * 1024 * 1024; // 200 MB safety limit

function toHex(buffer) {
  return [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export async function sha256Bytes(bytes) {
  if (!globalThis.crypto?.subtle) {
    throw new Error("Hashing needs a secure page (https or localhost).");
  }
  return toHex(await crypto.subtle.digest("SHA-256", bytes));
}

export async function sha256Text(text) {
  return sha256Bytes(new TextEncoder().encode(text));
}

export async function sha256File(file) {
  if (file.size > MAX_FILE_BYTES) {
    throw new Error("File is too large (limit is 200 MB).");
  }
  return sha256Bytes(await file.arrayBuffer());
}

export const isValidSha256 = (value) => /^[a-fA-F0-9]{64}$/.test(String(value).trim());

export function hashesMatch(a, b) {
  return String(a).trim().toLowerCase() === String(b).trim().toLowerCase();
}
