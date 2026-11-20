import React, { useState } from "react";
import { Link } from "react-router-dom";
import { Fish, Link2, KeyRound, FileCheck2, GraduationCap, HelpCircle, Library, LayoutDashboard, FileText, ArrowRight, Search } from "lucide-react";

const cards = [
  { to: "/url-checker", icon: Link2, title: "URL Safety Checker", tag: "TOOL", text: "Check a link for common phishing and suspicious patterns without visiting it." },
  { to: "/password", icon: KeyRound, title: "Password Strength Checker", tag: "TOOL", text: "See how strong a password is. It is analyzed in your browser and never saved." },
  { to: "/file-integrity", icon: FileCheck2, title: "File Integrity Checker", tag: "TOOL", text: "Calculate a SHA-256 hash and check whether a file has changed." },
  { to: "/phishing", icon: Fish, title: "Phishing Lab", tag: "LEARN", text: "Learn to spot phishing emails, fake pages and social engineering." },
  { to: "/academy", icon: GraduationCap, title: "Cybersecurity Academy", tag: "LEARN", text: "11 beginner lessons from network security to ethical hacking." },
  { to: "/quiz", icon: HelpCircle, title: "Quizzes", tag: "PRACTICE", text: "Test what you learned and track your scores." },
  { to: "/threats", icon: Library, title: "Threat Library", tag: "REFERENCE", text: "Short guides to common attacks and how to defend against them." },
  { to: "/dashboard", icon: LayoutDashboard, title: "Security Dashboard", tag: "TRACK", text: "Your checks, quiz results and learning progress in one place." },
  { to: "/reports", icon: FileText, title: "Security Reports", tag: "REPORT", text: "Build a report from your real activity and download or print it." },
];

export default function Home() {
  const [query, setQuery] = useState("");
  const q = query.trim().toLowerCase();
  const shown = cards.filter((c) => !q || `${c.title} ${c.text} ${c.tag}`.toLowerCase().includes(q));

  return (
    <>
      <section className="hero glass">
        <div className="hero-orb" />
        <div className="eyebrow">YOUR DIGITAL SAFETY SPACE</div>
        <h1>
          Build safer habits for your <em>digital life.</em>
        </h1>
        <p>Learn cybersecurity, recognise online risks, and make confident digital decisions.</p>
        <Link to="/academy" className="primary">
          Start Learning <ArrowRight size={16} />
        </Link>
      </section>

      <div className="section-head">
        <div>
          <small>EXPLORE</small>
          <h2>Explore CyberGuard</h2>
        </div>
        <label className="search">
          <Search size={15} aria-hidden="true" />
          <input
            type="search"
            placeholder="Search tools..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Search tools and lessons"
          />
        </label>
      </div>

      <div className="cards">
        {shown.map(({ to, icon: Icon, title, tag, text }) => (
          <Link key={to} to={to} className="card glass">
            <div className="icon"><Icon size={20} /></div>
            <small>{tag}</small>
            <h3>{title}</h3>
            <p>{text}</p>
            <b>Open <ArrowRight size={12} /></b>
          </Link>
        ))}
      </div>
      {shown.length === 0 && <p className="empty">No match for "{query}".</p>}
    </>
  );
}
