import { useEffect, useState } from "react";
import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

export default function DashboardCards({ refreshKey }) {
  const [stats, setStats] = useState(null);
  const fetchStats = () => {
  axios
    .get(`${API_URL}/api/stats`)
    .then((res) => setStats(res.data))
    .catch(() => setStats(null));
};
  useEffect(() => {
    fetchStats();
  }, [refreshKey]);
  const cards = [
    { label: "Total Predictions", value: stats?.total_predictions ?? "—" },
    { label: "Plastic Detected", value: stats?.plastic_detected_count ?? "—" },
    { label: "Detection Rate", value: stats ? `${stats.plastic_detection_rate}%` : "—" },
    { label: "Avg. Confidence", value: stats ? `${stats.average_confidence}%` : "—" },
    { label: "Avg. Inference Time", value: stats ? `${stats.average_prediction_time_ms} ms` : "—" },
    
  ];

  return (
    <section id="stats" className="section">
      <div className="container">
        <div className="section-head-row">
          <div>
            <span className="eyebrow">Live Dashboard</span>
            <h2 className="section-heading">Detection statistics</h2>
          </div>
          <p className="section-sub">
            Aggregated in real time from every prediction stored in the
            backend's SQLite history.
          </p>
        </div>
        <div className="stats-grid">
          {cards.map((c) => (
            <div key={c.label} className="glass-card stat-card">
              <div className="stat-card__value">{c.value}</div>
              <div className="stat-card__label">{c.label}</div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
