import React from "react";
import { clearData } from "../lib/storage.js";

// Shows a message instead of a blank screen if a page crashes.
export default class ErrorBoundary extends React.Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error) {
    console.error("CyberGuard page error:", error.message);
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div className="panel glass" role="alert" style={{ margin: "40px auto", maxWidth: 560 }}>
        <h2>Something went wrong</h2>
        <p>This page could not be shown. Reloading usually fixes it. If it keeps happening, the saved data in this browser may be damaged.</p>
        <div className="row">
          <button className="btn" onClick={() => window.location.reload()}>Reload</button>
          <button className="btn danger" onClick={() => { clearData(); window.location.reload(); }}>Reset saved data</button>
        </div>
      </div>
    );
  }
}
