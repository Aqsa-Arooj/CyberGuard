import React from "react";
import { AlertTriangle } from "lucide-react";
import { examples, safetyTips, topics, warningSigns } from "../data/phishing.js";
import { quizSets } from "../data/quizzes.js";
import QuizRunner from "../components/QuizRunner.jsx";
import { PageHead } from "../components/ui.jsx";

const quiz = quizSets.find((s) => s.id === "phishing");

export default function PhishingLab() {
  return (
    <>
      <PageHead
        eyebrow="LEARN"
        title="Phishing Lab"
        desc="Phishing tricks people into giving away information or installing malware. Learn the signs, then test yourself."
      />

      <div className="cards">
        {topics.map((t) => (
          <section key={t.title} className="card glass static">
            <h3>{t.title}</h3>
            <p>{t.text}</p>
            <ul className="bullets small">{t.signs.map((s) => <li key={s}>{s}</li>)}</ul>
          </section>
        ))}
      </div>

      <div className="two-col">
        <section className="panel glass">
          <h2>Common warning signs</h2>
          <ul className="bullets">{warningSigns.map((s) => <li key={s}>{s}</li>)}</ul>
        </section>
        <section className="panel glass">
          <h2>Safety tips</h2>
          <ul className="bullets">{safetyTips.map((s) => <li key={s}>{s}</li>)}</ul>
        </section>
      </div>

      <section className="panel glass">
        <h2>Practical examples</h2>
        <p className="muted">These examples are made up. The addresses use the reserved ".example" ending, so they are not real sites.</p>
        {examples.map((ex) => (
          <div key={ex.title} className="example">
            <h3>{ex.title}</h3>
            <pre className="sample">{ex.sample.join("\n")}</pre>
            <ul className="checks">
              {ex.flags.map((f) => (
                <li key={f} className="bad"><AlertTriangle size={16} />{f}</li>
              ))}
            </ul>
          </div>
        ))}
      </section>

      <QuizRunner set={quiz} />
    </>
  );
}
