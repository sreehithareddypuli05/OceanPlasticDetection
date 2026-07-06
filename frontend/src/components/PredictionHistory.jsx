import { useEffect, useState, useCallback } from "react";
import axios from "axios";
import ReportDownloadButton from "./ReportDownloadButton";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

export default function PredictionHistory({ refreshKey }) {
  const [data, setData] = useState({ results: [], total_pages: 1, page: 1 });
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const fetchHistory = useCallback((p) => {
    setLoading(true);
    axios
      .get(`${API_URL}/api/history`, { params: { page: p, limit: 8 } })
      .then((res) => setData(res.data))
      .catch(() => setData({ results: [], total_pages: 1, page: 1 }))
      .finally(() => setLoading(false));
  }, []);

 useEffect(() => {
  fetchHistory(page);
}, [page, refreshKey, fetchHistory]);
  const handleDelete = async (id) => {
    await axios.delete(`${API_URL}/api/history/${id}`);
    fetchHistory(page);
  };

  return (
    <section id="history" className="section">
      <div className="container">
        <div className="section-head-row">
          <div>
            <span className="eyebrow">Prediction History</span>
            <h2 className="section-heading">Everything you've analyzed</h2>
          </div>
          <p className="section-sub">
            Every detection is saved with its image, confidence, and
            severity so you can revisit or export it later.
          </p>
        </div>

        <div className="glass-card history-table-wrap" style={{ padding: 8 }}>
          <table className="history-table">
            <thead>
              <tr>
                <th>Image</th>
                <th>Prediction</th>
                <th>Confidence</th>
                <th>Severity</th>
                <th>Date</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {!loading && data.results.length === 0 && (
                <tr>
                  <td colSpan={6} style={{ textAlign: "center", padding: 24, color: "var(--text-soft)" }}>
                    No predictions yet — run a detection above to see it here.
                  </td>
                </tr>
              )}
              {data.results.map((row) => (
                <tr key={row.id}>
                  <td>
                    <img className="history-thumb" src={`${API_URL}${row.image_path}`} alt={row.filename} />
                  </td>
                  <td>{row.label}</td>
                  <td>{row.confidence}%</td>
                  <td>
                    <span className={`severity-dot severity--${row.severity}`} />
                    {row.severity}
                  </td>
                  <td>{new Date(row.created_at).toLocaleString()}</td>
                  <td style={{ display: "flex", gap: 10 }}>
                    <ReportDownloadButton predictionId={row.id} apiUrl={API_URL} />
                    <button className="icon-btn" onClick={() => handleDelete(row.id)} title="Delete">
                      🗑
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {data.total_pages > 1 && (
          <div className="pagination">
            {Array.from({ length: data.total_pages }, (_, i) => i + 1).map((p) => (
              <button
                key={p}
                className={p === page ? "active" : ""}
                onClick={() => setPage(p)}
              >
                {p}
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
