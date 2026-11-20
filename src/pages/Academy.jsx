import React from "react";
import { Link } from "react-router-dom";
import { CheckCircle2 } from "lucide-react";
import { lessons } from "../data/lessons.js";
import { useData } from "../lib/useData.js";
import { PageHead, ProgressBar } from "../components/ui.jsx";

export default function Academy() {
  const { lessons: done } = useData();
  const pct = Math.round((done.length / lessons.length) * 100);

  return (
    <>
      <PageHead
        eyebrow="LEARN"
        title="Cybersecurity Academy"
        desc="Short, beginner-friendly lessons. Mark each one complete to track your progress."
      />
      <div className="panel glass">
        <div className="row between">
          <b>Your progress</b>
          <span className="muted">{done.length} of {lessons.length} lessons</span>
        </div>
        <ProgressBar value={pct} label="Lessons completed" />
      </div>

      <div className="cards">
        {lessons.map((l, i) => (
          <Link key={l.id} to={`/academy/${l.id}`} className="card glass">
            <div className="icon">{done.includes(l.id) ? <CheckCircle2 size={20} /> : i + 1}</div>
            <small>{done.includes(l.id) ? "DONE" : "LESSON"}</small>
            <h3>{l.title}</h3>
            <p>{l.summary}</p>
            <b>Read lesson</b>
          </Link>
        ))}
      </div>
    </>
  );
}
