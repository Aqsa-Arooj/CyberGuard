// Optional copy of history on the server (off by default). The browser copy always stays.
// Everything here is best-effort: if the server is down, the app keeps working locally.

import { request } from "../api/client.js";
import { getToken, isSyncOn } from "./token.js";

let lastError = null;
export const getLastSyncError = () => lastError;

async function send(method, path, body) {
  if (!isSyncOn()) return false;
  const token = getToken();
  if (!token) return false;
  try {
    await request(method, path, body, token);
    lastError = null;
    return true;
  } catch (err) {
    lastError = err.message;
    return false;
  }
}

// URL checks are not copied here: the analyze request itself saves them when sync is on.
export function mirrorRecord(listName, r) {
  switch (listName) {
    case "fileChecks":
      return send("POST", "/api/v1/files/checks", { name: r.name, size: r.size, sha256: r.hash, result: r.result });
    case "passwordChecks":
      return send("POST", "/api/v1/password-checks", { score: r.score, label: r.label });
    case "quizResults":
      return send("POST", "/api/v1/quiz/results", { set_id: r.setId, score: r.score, total: r.total });
    default:
      return Promise.resolve(false);
  }
}

export const mirrorLesson = (id, done) =>
  send("PUT", `/api/v1/progress/lessons/${encodeURIComponent(id)}`, { completed: done });

export const deleteServerData = () => send("DELETE", "/api/v1/data");
