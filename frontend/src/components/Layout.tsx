import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { isStaff, useAuth } from "../auth";
import { useTheme } from "../theme";

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  return (
    <button className="btn ghost icon" onClick={toggle} aria-label="Toggle dark mode" title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}>
      {theme === "dark" ? "☀" : "☾"}
    </button>
  );
}

export default function Layout() {
  const { user, logout } = useAuth();
  const [navOpen, setNavOpen] = useState(false);
  const loc = useLocation();
  const nav = useNavigate();

  useEffect(() => setNavOpen(false), [loc.pathname]);

  if (!user) return null;
  const roleLabel = { student: "Student", teacher: "Teacher", admin: "Administrator" }[user.role];

  return (
    <div className="app">
      <a href="#main" className="skip-link">
        Skip to content
      </a>
      <header className="topbar">
        <button className="btn ghost icon menu-btn" aria-label="Toggle navigation" aria-expanded={navOpen} onClick={() => setNavOpen((o) => !o)}>
          ☰
        </button>
        <Link to="/" className="brand" aria-label="PrepITD home">
          <span className="brand-logo" aria-hidden>
            C
          </span>
          <span>PrepITD</span>
        </Link>
        <nav className={`nav${navOpen ? " open" : ""}`} aria-label="Main">
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/learn">Learn</NavLink>
          <NavLink to="/leaderboard">Leaderboard</NavLink>
          {isStaff(user) && <NavLink to="/teacher">Teacher</NavLink>}
          {user.role === "admin" && <NavLink to="/admin">Admin</NavLink>}
        </nav>
        <div className="topbar-right">
          {!isStaff(user) && (
            <span className="chip xp hide-sm" title={`Level ${user.level} · ${user.xp_into_level}/${user.xp_for_next} XP to next level`}>
              {user.xp} XP · Level {user.level}
            </span>
          )}
          <Link to="/profile" className="user-chip">
            {user.full_name} · {roleLabel}
          </Link>
          <ThemeToggle />
          <Link to="/profile" className="btn sm hide-sm">
            Password
          </Link>
          <button
            className="btn sm"
            onClick={() => {
              logout();
              nav("/login");
            }}
          >
            Log out
          </button>
        </div>
      </header>
      <main id="main" className="main">
        <Outlet />
      </main>
    </div>
  );
}
