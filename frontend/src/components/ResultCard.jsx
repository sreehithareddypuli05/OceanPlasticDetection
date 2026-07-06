import CircularProgress from "./CircularProgress";
import LoadingSpinner from "./LoadingSpinner";
import ReportDownloadButton from "./ReportDownloadButton";

export default function ResultCard({ loading, result, error }) {
  if (loading) {
    return (
      <div className="glass-card result-card">
        <LoadingSpinner text="Running MobileNetV2 inference..." />
      </div>
    );
  }

  if (error) {
    return (
      <div className="glass-card result-card">
        <div className="result-card__empty">⚠️ {error}</div>
      </div>
    );
  }

  if (!result) {
    return (
      <div className="glass-card result-card">
        <div className="result-card__empty">
          Upload an image and run detection to see results here.
        </div>
      </div>
    );
  }

  const isPlastic = result.prediction === "Plastic Detected";

  return (
    <div className="glass-card result-card">
      <div className="result-card__header">
        <CircularProgress value={result.confidence} label={result.prediction} />
        <div>
          <span className={`badge ${isPlastic ? "badge--plastic" : "badge--clean"}`}>
            {result.severity}
          </span>
          <div className="result-card__label">{result.prediction}</div>
          <div style={{ fontSize: 12.5, color: "var(--text-soft)" }}>
            Inference time: {result.prediction_time_ms} ms
          </div>
        </div>
      </div>

      {result.probabilities && (
        <div style={{ fontSize: 13, color: "var(--text-soft)" }}>
          Plastic: {result.probabilities.plastic}% &nbsp;•&nbsp; No Plastic:{" "}
          {result.probabilities.no_plastic}%
        </div>
      )}

      {result.image_url && (
        <div className="gradcam-row">
          <div>
            <img src={`${result.__apiUrl || ""}${result.image_url}`} alt="Original" />
            <span>Original</span>
          </div>
          {result.gradcam_url ? (
            <div>
              <img src={`${result.__apiUrl || ""}${result.gradcam_url}`} alt="Grad-CAM heatmap" />
              <span>Grad-CAM: what the model focused on</span>
            </div>
          ) : (
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", color: "var(--text-soft)", fontSize: 12.5 }}>
              Grad-CAM unavailable for this model
            </div>
          )}
        </div>
      )}

      <div className="explanation-box">
        <strong>Recommendation:</strong> {result.recommendation}
      </div>

      {result.id && <ReportDownloadButton predictionId={result.id} apiUrl={result.__apiUrl} />}
    </div>
  );
}
