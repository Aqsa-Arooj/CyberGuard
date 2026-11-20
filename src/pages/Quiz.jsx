import React, { useState } from "react";
import { quizSets } from "../data/quizzes.js";
import { useData } from "../lib/useData.js";
import QuizRunner from "../components/QuizRunner.jsx";
import { Empty, PageHead, fmtDate } from "../components/ui.jsx";

export default function Quiz() {
  const [active, setActive] = useState(null);
  const { quizResults } = useData();
  const set = quizSets.find((s) => s.id === active);

  if (set) {
    return (
      <>
        <PageHead eyebrow="PRACTICE" title="Quiz" />
        <QuizRunner key={set.id} set={set} onClose={() => setActive(null)} />
      </>
    );
  }

  return (
    <>
      <PageHead eyebrow="PRACTICE" title="Quizzes" desc="Test your knowledge. Your scores are saved in this browser." />
      <div className="cards">
        {quizSets.map((s) => (
          <button key={s.id} className="card glass as-button" onClick={() => setActive(s.id)}>
            <h3>{s.title}</h3>
            <p>{s.description}</p>
            <b>Start quiz</b>
          </button>
        ))}
      </div>
      <section className="panel glass">
        <h2>Your results</h2>
        {quizResults.length === 0 ? (
          <Empty>No quiz results yet.</Empty>
        ) : (
          <ul className="list">
            {quizResults.slice(0, 10).map((r, i) => (
              <li key={i}><span>{r.setTitle}</span><b>{r.score}/{r.total}</b><small>{fmtDate(r.at)}</small></li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
