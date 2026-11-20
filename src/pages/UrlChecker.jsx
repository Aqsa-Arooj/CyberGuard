import React, { useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { analyzeUrl, ApiError } from "../api/client.js";
import { addRecord } from "../lib/storage.js";
import { Badge, PageHead } from "../components/ui.jsx";

// Basic checks before sending. The real analysis happens in the backend (Stage 2).
function validate(value) {
  const v = value.trim();
  if (!v) return "Enter a URL.";
  if (v.length > 2048) return "That URL is too long (maximum 2048 characters).";
  try {
    const u = new URL(v);
    if (u.protocol !== "http:" && u.protocol !== "https:") return "Only http:// and https:// URLs can be checked.";
  } catch {
    return "That does not look like a valid URL. Include http:// or https://";
  }
  return null;
}

// Safe example inputs. They use reserved ".example" names, so they are not real websites.
const EXAMPLES = [
  "https://www.example.com/about",
  "http://192.168.1.1/login",
  "https://paypal.com.verify-account.example/signin",
  "https://bit.ly/3abcxyz",
];

// Fallback if the server did not return a cleaned URL: drop username, query and fragment.
function stripSecrets(value) {
  try {
    const u = new URL(value);
    return `${u.protocol}//${u.host}${u.pathname}`.slice(0, 300);
  } catch {
    return "";
  }
}

export default function UrlChecker() {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setResult(null);
    const problem = validate(url);
    if (problem) return setError(problem);
    setError("");
    setBusy(true);
    try {
      const res = await analyzeUrl(url.trim());
      setResult(res);
      // Saved without username, query string and fragment, which may contain secrets.
      addRecord("urlChecks", { url: res.display_url || stripSecrets(url.trim()), risk: res.risk }, `Analyzed a URL: ${res.risk} risk`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHead
        eyebrow="TOOL"
        title="URL Safety Checker"
        desc="Checks the text of a link for signs of phishing. The website is never opened or visited."
      />

      <form className="panel glass" onSubmit={submit} noValidate>
        <label htmlFor="url" className="label">URL to check</label>
        <div className="input-row">
          <input
            id="url"
            type="text"
            inputMode="url"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/login"
            autoComplete="off"
            spellCheck={false}
            maxLength={2100}
          />
          <button className="btn" type="submit" disabled={busy}>{busy ? "Checking..." : "Analyze"}</button>
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="chips" aria-label="Example URLs">
          <span className="muted">Try an example:</span>
          {EXAMPLES.map((ex) => (
            <button type="button" key={ex} className="chip" onClick={() => { setUrl(ex); setError(""); setResult(null); }}>
              {ex.replace(/^https?:\/\//, "").slice(0, 28)}
            </button>
          ))}
        </div>
        <p className="muted">
          The URL text is sent to the CyberGuard backend for analysis. The website is never opened. A Low result
          does not guarantee a site is safe.
        </p>
      </form>

      {result && (
        <section className="panel glass" aria-live="polite">
          <div className="row between">
            <h2>Result</h2>
            <Badge level={result.risk}>{result.risk} risk</Badge>
          </div>
          <p className="muted">Risk score {result.score}/100{result.saved ? " · saved on the server" : ""}</p>
          {result.reasons?.length > 0 && (
            <>
              <h3>Why</h3>
              <ul className="bullets">{result.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
            </>
          )}
          <h3>Checks performed</h3>
          <ul className="checks">
            {(result.checks || []).map((c) => (
              <li key={c.name} className={c.passed ? "ok" : "bad"}>
                {c.passed ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                <span><b>{c.name}</b>{c.detail ? `: ${c.detail}` : ""}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
