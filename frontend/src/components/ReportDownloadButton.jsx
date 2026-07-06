export default function ReportDownloadButton({ predictionId, apiUrl }) {
  const API_URL = apiUrl || import.meta.env.VITE_API_URL || "http://localhost:5000";

  const handleDownload = () => {
    window.open(`${API_URL}/api/report/${predictionId}`, "_blank");
  };

  return (
    <button className="btn-secondary" onClick={handleDownload}>
      📄 Download PDF Report
    </button>
  );
}
