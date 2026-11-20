// Backend API client (FastAPI, see backend/). Failures give a clear message, never fake results.

import { getToken, isSyncOn } from "../lib/token.js";

const BASE = (import.meta.env?.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export const API_BASE = BASE;

export class ApiError extends Error {}

export async function request(method, path, body, token) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["X-Client-Token"] = token;

  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("The CyberGuard backend is not reachable. Start the backend and check VITE_API_URL.");
  }
  if (!res.ok) {
    let msg = `Request failed (${res.status}).`;
    if (res.status === 429) msg = "Too many requests. Please wait a moment and try again.";
    try {
      const j = await res.json();
      if (typeof j.detail === "string") msg = j.detail;
    } catch {
      /* keep default message */
    }
    throw new ApiError(msg);
  }
  if (res.status === 204) return null;
  return res.json();
}

// Response: { risk, score, reasons[], checks[{name,passed,detail}], display_url, saved }
// The URL text is sent for analysis. The server never visits it. It is saved on the server only
// when the user turned on "Save history on the server" (then the token is sent).
export const analyzeUrl = (url) =>
  request("POST", "/api/v1/url/analyze", { url }, isSyncOn() ? getToken() : null);

export const checkHealth = () => request("GET", "/api/v1/health");
