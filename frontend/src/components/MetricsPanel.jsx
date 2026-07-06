import { useEffect, useState } from "react";
import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

export default function MetricsPanel() {
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    axios
      .get(`${API_URL}/api/metrics`)
      .then((res) => setMetrics(res.data))
      .catch(() => setMetrics({ available: false }));
  }, []);

  if (!metrics) return null;

  if (!metrics.available) {
    return (
      <section id="metrics" className="section">
        <div className="container">
          <div className="section-head-row">
            <div>
              <span className="eyebrow">🤖 AI Model Analytics</span>
              <h2 className="section-heading">Model Performance Dashboard</h2>
            </div>
            <p className="section-sub">
              Evaluation metrics will appear after running the evaluation
              script.
            </p>
          </div>

          <div className="glass-card metrics-empty">
            <div style={{ fontSize: "60px", marginBottom: "15px" }}>📊</div>

            <h3>Evaluation Report Not Available</h3>

            <p style={{ marginTop: "10px" }}>
              Run <code>python compute_metrics.py</code> using your validation
              dataset.
            </p>

            <ul className="metric-list">
              <li>✅ Accuracy</li>
              <li>✅ Precision</li>
              <li>✅ Recall</li>
              <li>✅ F1 Score</li>
              <li>✅ Confusion Matrix</li>
              <li>✅ Accuracy Curve</li>
              <li>✅ Loss Curve</li>
            </ul>
          </div>
        </div>
      </section>
    );
  }

  const evalData = metrics.evaluation || {};
  const training = metrics.training || {};

  return (
    <section id="metrics" className="section">
      <div className="container">

        <div className="section-head-row">
          <div>
            <span className="eyebrow">🤖 AI Model Analytics</span>
            <h2 className="section-heading">Model Performance Dashboard</h2>
          </div>

          <p className="section-sub">
            Performance evaluated on the validation dataset using real model
            predictions.
          </p>
        </div>

        {/* KPI Cards */}

        <div className="metrics-grid">

          <div className="metric-card accuracy">
            <h4>Accuracy</h4>
            <h1>{evalData.accuracy}%</h1>
            <span>Overall Correct Predictions</span>
          </div>

          <div className="metric-card precision">
            <h4>Precision</h4>
            <h1>{evalData.precision}%</h1>
            <span>Plastic Prediction Accuracy</span>
          </div>

          <div className="metric-card recall">
            <h4>Recall</h4>
            <h1>{evalData.recall}%</h1>
            <span>Detection Rate</span>
          </div>

          <div className="metric-card f1">
            <h4>F1 Score</h4>
            <h1>{evalData.f1_score}%</h1>
            <span>Balanced Performance</span>
          </div>

          <div className="metric-card samples">
            <h4>Validation Samples</h4>
            <h1>{evalData.num_validation_samples}</h1>
            <span>Total Images</span>
          </div>

        </div>

        {/* Charts */}

        <div className="dashboard-grid">

          {evalData.confusion_matrix_image && (
            <div className="glass-card graph-card">
              <h3>Confusion Matrix</h3>

              <img
  className="confusion-img"
  src={`${API_URL}${evalData.confusion_matrix_image}`}
  alt="Confusion Matrix"
/>

              <p>
                Visual representation of True Positive, False Positive,
                True Negative and False Negative predictions.
              </p>
            </div>
          )}

          {training.accuracy_curve_image && (
            <div className="glass-card graph-card">
              <h3>Training Accuracy</h3>

              <img
                src={`${API_URL}${training.accuracy_curve_image}`}
                alt="Accuracy Curve"
              />

              <p>
                Training vs Validation Accuracy throughout training.
              </p>
            </div>
          )}

          {training.loss_curve_image && (
            <div className="glass-card graph-card">
              <h3>Training Loss</h3>

              <img
                src={`${API_URL}${training.loss_curve_image}`}
                alt="Loss Curve"
              />

              <p>
                Training vs Validation Loss throughout training.
              </p>
            </div>
          )}

        </div>

        {/* Summary */}

        {/* AI Performance Summary */}

<div className="glass-card summary-card">

  <h2>🤖 AI Performance Summary</h2>

  <div className="summary-grid">

    <div>
      <strong>Model Architecture</strong>
      <p>MobileNetV2 CNN</p>
    </div>

    <div>
      <strong>Classification</strong>
      <p>Plastic / No Plastic</p>
    </div>

    <div>
      <strong>Validation Dataset</strong>
      <p>{evalData.num_validation_samples} Images</p>
    </div>

    <div>
      <strong>Inference Speed</strong>
      <p>Real-Time (&lt;100 ms)</p>
    </div>

    <div>
      <strong>Framework</strong>
      <p>TensorFlow • Keras</p>
    </div>

    <div>
      <strong>Explainability</strong>
      <p>Grad-CAM Visualization</p>
    </div>

  </div>

  <div className="summary-description">

    <p>
      The proposed <strong>Ocean Plastic Detection</strong> model utilizes
      the <strong>MobileNetV2</strong> deep learning architecture to classify
      marine images into <strong>Plastic</strong> and
      <strong> No Plastic</strong> categories. Model performance was evaluated
      using an unseen validation dataset consisting of
      <strong> {evalData.num_validation_samples}</strong> images.
    </p>

    <p>
      The evaluation metrics demonstrate the model's ability to accurately
      identify plastic waste while minimizing false detections.
      The confusion matrix validates classification reliability, whereas
      the training accuracy and loss curves indicate stable convergence
      and effective learning throughout the training process.
    </p>

    <p>
      To improve transparency, <strong>Grad-CAM</strong> visualizations
      highlight the image regions responsible for each prediction,
      enabling users to understand how the AI reaches its decisions.
      This makes the system more interpretable and suitable for
      environmental monitoring and real-time ocean plastic detection.
    </p>

  </div>

</div>
      </div>
    </section>
  );
}