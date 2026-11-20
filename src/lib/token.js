// Anonymous client token for the optional server history.
// It is a random secret created in this browser. It is NOT a login or an account.
// Anyone who has it can read the history stored under it. Deleting site data loses it.

const TOKEN_KEY = "cyberguard:token";
const SYNC_KEY = "cyberguard:sync";
const TOKEN_RE = /^[A-Za-z0-9_-]{32,128}$/;

export function newToken() {
  const bytes = new Uint8Array(32); // 256 bits of randomness
  crypto.getRandomValues(bytes);
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function getToken() {
  try {
    let token = localStorage.getItem(TOKEN_KEY);
    if (!token || !TOKEN_RE.test(token)) {
      token = newToken();
      localStorage.setItem(TOKEN_KEY, token);
    }
    return token;
  } catch {
    return null;
  }
}

export function isSyncOn() {
  try {
    return localStorage.getItem(SYNC_KEY) === "1";
  } catch {
    return false;
  }
}

export function setSync(on) {
  try {
    if (on) {
      localStorage.setItem(SYNC_KEY, "1");
      getToken();
    } else {
      localStorage.removeItem(SYNC_KEY);
    }
  } catch {
    /* storage blocked: sync stays off */
  }
}
