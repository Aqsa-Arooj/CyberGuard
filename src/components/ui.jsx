import React from "react";

export function PageHead({ eyebrow, title, desc }) {
  return (
    <div className="page-head">
      <small>{eyebrow}</small>
      <h1>{title}</h1>
      {desc && <p>{desc}</p>}
    </div>
  );
}

export function Badge({ level, children }) {
  return <span className={`badge ${String(level).toLowerCase()}`}>{children}</span>;
}

export function ProgressBar({ value, label }) {
  const v = Math.max(0, Math.min(100, value));
  return (
    <div
      className="progress"
      role="progressbar"
      aria-valuenow={v}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-label={label}
    >
      <div style={{ width: `${v}%` }} />
    </div>
  );
}

export function Empty({ children }) {
  return <p className="empty">{children}</p>;
}

export const fmtDate = (iso) => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
};
