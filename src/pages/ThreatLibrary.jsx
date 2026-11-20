import React, { useState } from "react";
import { Search } from "lucide-react";
import { threats } from "../data/threats.js";
import { PageHead } from "../components/ui.jsx";

export default function ThreatLibrary() {
  const [query, setQuery] = useState("");
  const q = query.trim().toLowerCase();
  const shown = threats.filter((t) => !q || `${t.name} ${t.category} ${t.what}`.toLowerCase().includes(q));

  return (
    <>
      <PageHead eyebrow="REFERENCE" title="Threat Library" desc="Common threats, how to spot them and how to defend." />
      <label className="search wide">
        <Search size={15} aria-hidden="true" />
        <input
          type="search"
          placeholder="Search threats..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="Search threats"
        />
      </label>

      <div className="cards">
        {shown.map((t) => (
          <section key={t.name} className="card glass static">
            <small>{t.category.toUpperCase()}</small>
            <h3>{t.name}</h3>
            <p><b className="inline">What it is:</b> {t.what}</p>
            <p><b className="inline">How to spot it:</b> {t.spot}</p>
            <p><b className="inline">Defense:</b> {t.defend}</p>
          </section>
        ))}
      </div>
      {shown.length === 0 && <p className="empty">No threats match "{query}".</p>}
    </>
  );
}
