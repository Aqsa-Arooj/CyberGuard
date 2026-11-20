import React, { useState } from "react";
import { addRecord } from "../lib/storage.js";

// Runs one quiz set. Saves the final score (not the answers) to the dashboard.
export default function QuizRunner({ set, onClose }) {
  const [index, setIndex] = useState(0);
  const [picked, setPicked] = useState(null);
  const [score, setScore] = useState(0);
  const [done, setDone] = useState(false);

  const total = set.questions.length;
  const q = set.questions[index];

  function choose(i) {
    if (picked !== null) return;
    setPicked(i);
    if (i === q.answer) setScore((s) => s + 1);
  }

  function next() {
    if (index + 1 < total) {
      setIndex(index + 1);
      setPicked(null);
      return;
    }
    addRecord(
      "quizResults",
      { setId: set.id, setTitle: set.title, score, total },
      `Finished "${set.title}": ${score}/${total}`,
    );
    setDone(true);
  }

  function restart() {
    setIndex(0);
    setPicked(null);
    setScore(0);
    setDone(false);
  }

  if (done) {
    return (
      <div className="panel glass">
        <h2>{set.title}</h2>
        <p className="big-score">
          {score} / {total}
        </p>
        <p>
          {score === total
            ? "Perfect score. Well done."
            : score >= total / 2
              ? "Good work. Review the explanations and try again for a higher score."
              : "Keep learning. Read the lessons and try again."}
        </p>
        <div className="row">
          <button className="btn" onClick={restart}>Try again</button>
          {onClose && <button className="btn ghost" onClick={onClose}>Back</button>}
        </div>
      </div>
    );
  }

  return (
    <div className="panel glass">
      <div className="row between">
        <h2>{set.title}</h2>
        <span className="muted">Question {index + 1} of {total}</span>
      </div>
      <p className="question">{q.q}</p>
      <div className="options" role="group" aria-label="Answer options">
        {q.options.map((opt, i) => {
          let cls = "option";
          if (picked !== null) {
            if (i === q.answer) cls += " correct";
            else if (i === picked) cls += " wrong";
          }
          return (
            <button key={i} className={cls} onClick={() => choose(i)} disabled={picked !== null}>
              {opt}
            </button>
          );
        })}
      </div>
      {picked !== null && (
        <div className="callout" role="status">
          <b>{picked === q.answer ? "Correct. " : "Not quite. "}</b>
          {q.explain}
        </div>
      )}
      <div className="row">
        {picked !== null && (
          <button className="btn" onClick={next}>
            {index + 1 < total ? "Next question" : "See result"}
          </button>
        )}
        {onClose && <button className="btn ghost" onClick={onClose}>Quit</button>}
      </div>
    </div>
  );
}
