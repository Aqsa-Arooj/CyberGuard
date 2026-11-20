import React, { useState } from "react";
import { CheckCircle2, XCircle } from "lucide-react";
import { hashesMatch, isValidSha256, sha256File } from "../lib/sha256.js";
import { addRecord } from "../lib/storage.js";
import { useData } from "../lib/useData.js";
import { Empty, PageHead, fmtDate } from "../components/ui.jsx";

function Verdict({ match }) {
  return match ? (
    <p className="verdict ok" role="status"><CheckCircle2 size={18} /> The hashes MATCH. The content is identical.</p>
  ) : (
    <p className="verdict bad" role="status"><XCircle size={18} /> The hashes DO NOT match. The content is different.</p>
  );
}

export default function FileIntegrity() {
  const data = useData();

  // Section 1: hash a file
  const [file, setFile] = useState(null);
  const [hash, setHash] = useState("");
  const [err1, setErr1] = useState("");
  const [busy, setBusy] = useState(false);

  // Section 2: compare file with a saved or pasted hash
  const [expected, setExpected] = useState("");
  const [verdict2, setVerdict2] = useState(null);
  const [err2, setErr2] = useState("");

  // Section 3: compare two hashes
  const [h1, setH1] = useState("");
  const [h2, setH2] = useState("");
  const [verdict3, setVerdict3] = useState(null);
  const [err3, setErr3] = useState("");

  async function hashFile(e) {
    const input = e.target;
    const f = input.files?.[0];
    input.value = ""; // lets the user pick the same file again after it changed on disk
    setHash(""); setErr1(""); setVerdict2(null); setErr2("");
    setFile(f || null);
    if (!f) return;
    setBusy(true);
    try {
      const h = await sha256File(f);
      setHash(h);
      addRecord("fileChecks", { name: f.name, size: f.size, hash: h, result: "Hashed" }, `Hashed file: ${f.name}`);
    } catch (ex) {
      setErr1(ex.message || "Could not read the file.");
    } finally {
      setBusy(false);
    }
  }

  function compareFile() {
    setVerdict2(null); setErr2("");
    if (!hash) return setErr2("Choose a file first.");
    if (!isValidSha256(expected)) return setErr2("The expected hash must be 64 hexadecimal characters (0-9, a-f).");
    const match = hashesMatch(hash, expected);
    setVerdict2(match);
    addRecord(
      "fileChecks",
      { name: file.name, size: file.size, hash, result: match ? "Match" : "Mismatch" },
      `Compared ${file.name} with a saved hash: ${match ? "match" : "mismatch"}`,
    );
  }

  function compareTwo(e) {
    e.preventDefault();
    setVerdict3(null); setErr3("");
    if (!isValidSha256(h1) || !isValidSha256(h2)) {
      return setErr3("Both hashes must be 64 hexadecimal characters (0-9, a-f).");
    }
    setVerdict3(hashesMatch(h1, h2));
  }

  const copy = () => navigator.clipboard?.writeText(hash).catch(() => {});

  return (
    <>
      <PageHead
        eyebrow="TOOL"
        title="File Integrity Checker"
        desc="Find out whether a file has changed. Files are read in your browser only. They are never uploaded, run or stored."
      />

      <section className="panel glass">
        <h2>How hashing helps</h2>
        <p>
          A SHA-256 hash is a 64-character fingerprint calculated from a file's content. If even one byte
          changes, the fingerprint changes completely. Save the hash of a file you trust. Later, calculate
          it again. If the two hashes are equal, the file has not changed.
        </p>
      </section>

      <section className="panel glass">
        <h2>1. Calculate a SHA-256 hash</h2>
        <label htmlFor="file" className="label">Choose a file (up to 200 MB)</label>
        <input id="file" type="file" onChange={hashFile} />
        {busy && <p className="muted">Calculating...</p>}
        {err1 && <p className="error" role="alert">{err1}</p>}
        {hash && (
          <>
            <p className="muted">{file.name} ({file.size.toLocaleString()} bytes)</p>
            <p className="mono break hash">{hash}</p>
            <button className="btn ghost" onClick={copy}>Copy hash</button>
            <p className="muted">This hash was saved to your history so you can compare later.</p>
          </>
        )}
      </section>

      <section className="panel glass">
        <h2>2. Compare the chosen file with a saved hash</h2>
        <label htmlFor="expected" className="label">Expected SHA-256 hash</label>
        <input
          id="expected"
          type="text"
          className="mono"
          value={expected}
          onChange={(e) => setExpected(e.target.value)}
          placeholder="Paste the previously saved hash"
          spellCheck={false}
          autoComplete="off"
        />
        {data.fileChecks.length > 0 && (
          <select
            aria-label="Pick a hash from your history"
            value=""
            onChange={(e) => e.target.value && setExpected(e.target.value)}
          >
            <option value="">...or pick from history</option>
            {data.fileChecks.slice(0, 20).map((f, i) => (
              <option key={i} value={f.hash}>{f.name} - {f.hash.slice(0, 12)}...</option>
            ))}
          </select>
        )}
        <div className="row">
          <button className="btn" onClick={compareFile}>Compare</button>
        </div>
        {err2 && <p className="error" role="alert">{err2}</p>}
        {verdict2 !== null && <Verdict match={verdict2} />}
      </section>

      <form className="panel glass" onSubmit={compareTwo} noValidate>
        <h2>3. Compare two hashes</h2>
        <label htmlFor="h1" className="label">Hash 1</label>
        <input id="h1" type="text" className="mono" value={h1} onChange={(e) => setH1(e.target.value)} spellCheck={false} autoComplete="off" />
        <label htmlFor="h2" className="label">Hash 2</label>
        <input id="h2" type="text" className="mono" value={h2} onChange={(e) => setH2(e.target.value)} spellCheck={false} autoComplete="off" />
        <div className="row"><button className="btn" type="submit">Compare</button></div>
        {err3 && <p className="error" role="alert">{err3}</p>}
        {verdict3 !== null && <Verdict match={verdict3} />}
      </form>

      <section className="panel glass">
        <h2>History</h2>
        {data.fileChecks.length === 0 ? (
          <Empty>No files hashed yet.</Empty>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>File</th><th>SHA-256</th><th>Result</th><th>When</th></tr></thead>
              <tbody>
                {data.fileChecks.slice(0, 15).map((f, i) => (
                  <tr key={i}>
                    <td className="break">{f.name}</td>
                    <td className="mono break">{f.hash.slice(0, 20)}...</td>
                    <td>{f.result}</td>
                    <td>{fmtDate(f.at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="muted">Only the file name, size and hash are saved. Never the file content.</p>
      </section>
    </>
  );
}
