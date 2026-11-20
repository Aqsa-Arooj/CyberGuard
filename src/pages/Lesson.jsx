import React from "react";
import { Link, useParams } from "react-router-dom";
import { lessons } from "../data/lessons.js";
import { setLessonComplete } from "../lib/storage.js";
import { useData } from "../lib/useData.js";
import { PageHead } from "../components/ui.jsx";
import NotFound from "./NotFound.jsx";

export default function Lesson() {
  const { id } = useParams();
  const { lessons: done } = useData();
  const index = lessons.findIndex((l) => l.id === id);
  if (index === -1) return <NotFound />;

  const lesson = lessons[index];
  const isDone = done.includes(lesson.id);
  const prev = lessons[index - 1];
  const next = lessons[index + 1];

  return (
    <>
      <PageHead eyebrow={`LESSON ${index + 1} OF ${lessons.length}`} title={lesson.title} desc={lesson.summary} />
      <article className="panel glass">
        <ul className="bullets">{lesson.points.map((p) => <li key={p}>{p}</li>)}</ul>
        <div className="callout"><b>Tip: </b>{lesson.tip}</div>
        <div className="row">
          <button className={`btn ${isDone ? "ghost" : ""}`} onClick={() => setLessonComplete(lesson.id, !isDone)}>
            {isDone ? "Completed (click to undo)" : "Mark as complete"}
          </button>
        </div>
      </article>
      <div className="row between">
        {prev ? <Link className="btn ghost" to={`/academy/${prev.id}`}>Previous: {prev.title}</Link> : <span />}
        {next ? <Link className="btn ghost" to={`/academy/${next.id}`}>Next: {next.title}</Link> : <Link className="btn ghost" to="/quiz">Take a quiz</Link>}
      </div>
    </>
  );
}
