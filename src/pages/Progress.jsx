import React from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, XCircle } from "lucide-react";
import { lessons } from "../data/lessons.js";
import { quizSets } from "../data/quizzes.js";
import { useData } from "../lib/useData.js";
import { PageHead, ProgressBar } from "../components/ui.jsx";

export default function Progress() {
  const d = useData();
  const lessonPct = Math.round((d.lessons.length / lessons.length) * 100);

  return (
    <>
      <PageHead eyebrow="TRACK" title="My Progress" desc="Your learning progress, saved in this browser." />

      <section className="panel glass">
        <div className="row between">
          <h2>Lessons</h2>
          <span className="muted">{d.lessons.length} of {lessons.length} ({lessonPct}%)</span>
        </div>
        <ProgressBar value={lessonPct} label="Lessons completed" />
        <ul className="checks two">
          {lessons.map((l) => {
            const ok = d.lessons.includes(l.id);
            return (
              <li key={l.id} className={ok ? "ok" : "todo"}>
                {ok ? <CheckCircle2 size={16} /> : <XCircle size={16} />}
                <Link to={`/academy/${l.id}`}>{l.title}</Link>
              </li>
            );
          })}
        </ul>
      </section>

      <section className="panel glass">
        <h2>Quizzes</h2>
        <ul className="list">
          {quizSets.map((s) => {
            const mine = d.quizResults.filter((r) => r.setId === s.id);
            const best = mine.length ? Math.max(...mine.map((r) => r.score)) : null;
            return (
              <li key={s.id}>
                <span>{s.title}</span>
                <b>{best === null ? "Not taken" : `Best ${best}/${s.questions.length}`}</b>
                <small>{mine.length} attempt{mine.length === 1 ? "" : "s"}</small>
              </li>
            );
          })}
        </ul>
      </section>
    </>
  );
}
