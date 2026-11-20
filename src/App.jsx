import React, { useEffect, useState } from "react";
import { NavLink, Route, Routes, useLocation } from "react-router-dom";
import {
  ShieldCheck, Home as HomeIcon, LayoutDashboard, Fish, Link2, KeyRound,
  FileCheck2, FileText, GraduationCap, HelpCircle, Library, TrendingUp, Settings as SettingsIcon,
  Menu, X,
} from "lucide-react";

import Home from "./pages/Home.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Reports from "./pages/Reports.jsx";
import PhishingLab from "./pages/PhishingLab.jsx";
import UrlChecker from "./pages/UrlChecker.jsx";
import PasswordCheck from "./pages/PasswordCheck.jsx";
import FileIntegrity from "./pages/FileIntegrity.jsx";
import Academy from "./pages/Academy.jsx";
import Lesson from "./pages/Lesson.jsx";
import Quiz from "./pages/Quiz.jsx";
import ThreatLibrary from "./pages/ThreatLibrary.jsx";
import Progress from "./pages/Progress.jsx";
import Settings from "./pages/Settings.jsx";
import NotFound from "./pages/NotFound.jsx";

export const NAV = [
  { to: "/", label: "Home", icon: HomeIcon, end: true },
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/phishing", label: "Phishing Lab", icon: Fish },
  { to: "/url-checker", label: "URL Checker", icon: Link2 },
  { to: "/password", label: "Password Check", icon: KeyRound },
  { to: "/file-integrity", label: "File Integrity", icon: FileCheck2 },
  { to: "/academy", label: "Academy", icon: GraduationCap },
  { to: "/quiz", label: "Quiz", icon: HelpCircle },
  { to: "/threats", label: "Threat Library", icon: Library },
  { to: "/progress", label: "My Progress", icon: TrendingUp },
  { to: "/settings", label: "Settings", icon: SettingsIcon },
];

function currentTitle(pathname) {
  const hit = NAV.filter((n) => !n.end && pathname.startsWith(n.to)).sort(
    (a, b) => b.to.length - a.to.length,
  )[0];
  if (pathname === "/") return "Home";
  return hit ? hit.label : "Not found";
}

export default function App() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();

  // Close the mobile menu and scroll to top whenever the page changes.
  useEffect(() => {
    setOpen(false);
    window.scrollTo(0, 0);
    document.title = `${currentTitle(pathname)} | CyberGuard`;
  }, [pathname]);

  return (
    <div className="layout">
      <button
        className="mobile-toggle"
        onClick={() => setOpen((o) => !o)}
        aria-label={open ? "Close menu" : "Open menu"}
        aria-expanded={open}
        aria-controls="sidebar"
      >
        {open ? <X size={20} /> : <Menu size={20} />}
      </button>

      {open && <div className="overlay" onClick={() => setOpen(false)} aria-hidden="true" />}

      <aside id="sidebar" className={`sidebar ${open ? "show" : ""}`}>
        <div className="brand">
          <ShieldCheck size={28} />
          <div>
            Cyber<span>Guard</span>
          </div>
        </div>
        <small>YOUR DIGITAL SAFETY SPACE</small>
        <nav aria-label="Main">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => `nav${isActive ? " active" : ""}`}
            >
              <Icon size={17} />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="side-note">
          Defensive tools for learning. Your data stays in this browser.
        </div>
      </aside>

      <main>
        <header>
          <span>
            WORKSPACE / <b>{currentTitle(pathname).toUpperCase()}</b>
          </span>
          <span>LOCAL MODE</span>
        </header>

        <div className="wrap">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/phishing" element={<PhishingLab />} />
            <Route path="/url-checker" element={<UrlChecker />} />
            <Route path="/password" element={<PasswordCheck />} />
            <Route path="/file-integrity" element={<FileIntegrity />} />
            <Route path="/academy" element={<Academy />} />
            <Route path="/academy/:id" element={<Lesson />} />
            <Route path="/quiz" element={<Quiz />} />
            <Route path="/threats" element={<ThreatLibrary />} />
            <Route path="/progress" element={<Progress />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </div>

        <footer>
          <span>CYBERGUARD · FOR EDUCATION AND DEFENSE</span>
          <span>NO ACCOUNTS · NO PASSWORDS STORED</span>
        </footer>
      </main>
    </div>
  );
}
