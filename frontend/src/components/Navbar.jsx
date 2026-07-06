import { useTheme } from "../context/ThemeContext";

export default function Navbar() {
  const { theme, toggleTheme } = useTheme();

  return (
    <header className="navbar">
      <div className="navbar__brand">
        <span className="navbar__wave">🌊</span>
        Ocean Plastic Detection
      </div>
      <nav className="navbar__links">
        <a href="#detect">Detect</a>
        <a href="#stats">Dashboard</a>
        <a href="#history">History</a>
        <a href="#metrics">Model Metrics</a>
        <a href="#workflow">How it works</a>
        <button
          className="theme-toggle"
          onClick={toggleTheme}
          aria-label="Toggle dark mode"
          title="Toggle dark mode"
        >
          {theme === "light" ? "🌙" : "☀️"}
        </button>
      </nav>
    </header>
  );
}
