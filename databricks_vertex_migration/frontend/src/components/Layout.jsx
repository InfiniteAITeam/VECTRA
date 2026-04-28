import React from 'react';

export default function Layout({ children }) {
  return (
    <div className="app-shell">
      {/* ── Navbar ── */}
      <nav className="navbar">
        <div className="navbar-brand">
          <div className="navbar-logo">V</div>
          <div>
            <div className="navbar-title">VECTRA</div>
            <div className="navbar-subtitle">ML Migration Console</div>
          </div>
        </div>
        <span className="navbar-badge">v1.0</span>
      </nav>

      {/* ── Page Content ── */}
      {children}
    </div>
  );
}
