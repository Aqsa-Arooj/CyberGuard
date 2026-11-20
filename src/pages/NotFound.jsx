import React from "react";
import { Link } from "react-router-dom";
import { PageHead } from "../components/ui.jsx";

export default function NotFound() {
  return (
    <>
      <PageHead eyebrow="404" title="Page not found" desc="That page does not exist." />
      <Link to="/" className="btn">Go to Home</Link>
    </>
  );
}
