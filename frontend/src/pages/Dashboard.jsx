import { useState } from "react";
import axios from "axios";
import Navbar from "../components/Navbar";
import Hero from "../components/Hero";
import UploadCard from "../components/UploadCard";
import ResultCard from "../components/ResultCard";
import EnvironmentalImpactCard from "../components/EnvironmentalImpactCard";
import DashboardCards from "../components/DashboardCards";
import PredictionHistory from "../components/PredictionHistory";
import MetricsPanel from "../components/MetricsPanel";
import TechSection from "../components/TechSection";
import WorkflowSection from "../components/WorkflowSection";
import Footer from "../components/Footer";
import "../styles/global.css";
import "./Dashboard.css";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

export default function Dashboard() {
  const [refreshKey, setRefreshKey] = useState(0);
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleFileSelected = (selectedFile) => {
    setFile(selectedFile);
    setPreviewUrl(URL.createObjectURL(selectedFile));
    setResult(null);
    setError(null);
  };

  const handlePredict = async () => {
    if (!file) return;
    setLoading(true);
    setResult(null);
    setError(null);

    const formData = new FormData();
    formData.append("image", file);

    try {
      const response = await axios.post(`${API_URL}/predict`, formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      // Tag the result with the API origin so ResultCard/EnvironmentalImpactCard
      // can build absolute URLs for the saved image + Grad-CAM overlay.
      setResult({ ...response.data, __apiUrl: API_URL });
      setRefreshKey((prev) => prev + 1);
    } catch (err) {
      const message =
        err.response?.data?.error ||
        "Could not reach the prediction service. Is the Flask backend running?";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="dashboard">
      <Navbar />
      <Hero />

      <section id="detect" className="section detect">
        <div className="container">
          <div className="section-head-row">
            <div>
              <span className="eyebrow">Live Demo</span>
              <h2 className="section-heading">Run a classification</h2>
            </div>
            <p className="section-sub">
              Upload a water-surface image below. The request goes straight
              to the Flask API running MobileNetV2 and returns a live score,
              a Grad-CAM explanation, and a cleanup recommendation.
            </p>
          </div>

          <div className="detect__grid">
            <UploadCard
              onFileSelected={handleFileSelected}
              previewUrl={previewUrl}
              onPredict={handlePredict}
              loading={loading}
              fileName={file?.name}
            />
            <ResultCard loading={loading} result={result} error={error} />
          </div>

          {result && !loading && (
            <div style={{ marginTop: 24 }}>
              <EnvironmentalImpactCard result={result} />
            </div>
          )}
        </div>
      </section>

      <DashboardCards refreshKey={refreshKey} />
      <PredictionHistory refreshKey={refreshKey} />
      <MetricsPanel />
      <TechSection />
      <WorkflowSection />
      <Footer />
    </div>
  );
}
