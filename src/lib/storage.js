// Local storage for CyberGuard (Stage 1: data lives only in this browser).
// IMPORTANT: passwords and file contents are NEVER stored here.

import { deleteServerData, mirrorLesson, mirrorRecord } from "./sync.js";

const KEY = "cyberguard:v1";
const EVENT = "cyberguard:data";
const MAX_ITEMS = 100;

const emptyData = () => ({
  urlChecks: [], // { url, risk, at }
  fileChecks: [], // { name, size, hash, result, at }
  passwordChecks: [], // { score, label, at }  (score only, never the password)
  lessons: [], // ids of completed lessons
  quizResults: [], // { setId, setTitle, score, total, at }
  activity: [], // { text, at }
});

const str = (v) => typeof v === "string";
const num = (v) => typeof v === "number" && Number.isFinite(v);

// Entries from browser storage are checked, so damaged or edited data cannot crash the pages.
const VALID = {
  urlChecks: (x) => str(x.url) && ["Low", "Medium", "High"].includes(x.risk) && str(x.at),
  fileChecks: (x) => str(x.name) && num(x.size) && /^[a-f0-9]{64}$/i.test(x.hash) && ["Hashed", "Match", "Mismatch"].includes(x.result) && str(x.at),
  passwordChecks: (x) => num(x.score) && str(x.label) && str(x.at),
  lessons: (x) => str(x),
  quizResults: (x) => str(x.setId) && str(x.setTitle) && num(x.score) && num(x.total) && x.total > 0 && str(x.at),
  activity: (x) => str(x.text) && str(x.at),
};

function clean(list, check) {
  return list.filter((item) => item !== null && (typeof item === "object" || str(item)) && check(item)).slice(0, MAX_ITEMS);
}

export function loadData() {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return emptyData();
    const parsed = JSON.parse(raw);
    const base = emptyData();
    for (const k of Object.keys(base)) {
      if (Array.isArray(parsed[k])) base[k] = clean(parsed[k], VALID[k]);
    }
    return base;
  } catch {
    return emptyData();
  }
}

function saveData(data) {
  try {
    localStorage.setItem(KEY, JSON.stringify(data));
  } catch {
    // Storage full or blocked (private mode). The app keeps working without history.
  }
  window.dispatchEvent(new Event(EVENT));
}

function push(list, item) {
  return [item, ...list].slice(0, MAX_ITEMS);
}

export function addRecord(listName, record, activityText) {
  const data = loadData();
  const at = new Date().toISOString();
  data[listName] = push(data[listName], { ...record, at });
  if (activityText) data.activity = push(data.activity, { text: activityText, at });
  saveData(data);
  mirrorRecord(listName, record); // optional server copy (does nothing unless the user turned it on)
}

export function setLessonComplete(id, done) {
  const data = loadData();
  const has = data.lessons.includes(id);
  if (done && !has) {
    data.lessons = [...data.lessons, id];
    data.activity = push(data.activity, {
      text: `Completed lesson: ${id}`,
      at: new Date().toISOString(),
    });
  }
  if (!done && has) data.lessons = data.lessons.filter((l) => l !== id);
  saveData(data);
  if (done !== has) mirrorLesson(id, done);
}

export function clearData() {
  deleteServerData(); // also removes the server copy when sync is on
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
  window.dispatchEvent(new Event(EVENT));
}

export const DATA_EVENT = EVENT;
