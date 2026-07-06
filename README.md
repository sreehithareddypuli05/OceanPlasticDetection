# 🌊 Ocean Plastic Detection

An AI-powered system that classifies water-surface images as containing
plastic waste or not, using a MobileNetV2 transfer-learning model served
through a Flask API and a React dashboard. This revision adds prediction
history, model-evaluation metrics, Grad-CAM explainability, environmental
severity scoring, and downloadable PDF reports on top of the existing
classification pipeline — without retraining or restructuring the original
model.

---

## 1. Architecture

```
                 ┌─────────────────────┐
                 │   React Frontend     │
                 │  (Vite + Dashboard)  │
                 │                      │
                 │  UploadCard ──────┐  │
                 │  ResultCard       │  │
                 │  EnvImpactCard    │  │        HTTP (multipart/form-data)
                 │  PredictionHistory│  │  ─────────────────────────────────►
                 │  MetricsPanel     │  │
                 └───────────────────┼──┘
                                     │
                                     ▼
                 ┌─────────────────────────────────┐
                 │           Flask API              │
                 │                                   │
                 │  /predict        (inference)       │
                 │  /api/history    (CRUD)            │
                 │  /api/stats      (aggregates)      │
                 │  /api/analytics  (trend)           │
                 │  /api/metrics    (eval numbers)    │
                 │  /api/report/<id>(PDF export)      │
                 │                                   │
                 │  ┌─────────────────────────────┐  │
                 │  │ ocean_plastic_detector.keras│  │
                 │  │  (MobileNetV2, sigmoid head)│  │
                 │  └─────────────────────────────┘  │
                 │                                   │
                 │  Grad-CAM ──► static/gradcam/*.png │
                 │  SQLite   ──► predictions.db       │
                 │  ReportLab──► static/reports/*.pdf │
                 └─────────────────────────────────┘
```

## 2. Pipeline (per prediction)

1. **Upload** — user drags/drops or selects an image in `UploadCard`.
2. **Preprocess** — Flask resizes to 224×224, converts to RGB, normalizes to `[0, 1]` (identical to training-time preprocessing — unchanged).
3. **Inference** — the existing `ocean_plastic_detector.keras` model returns a single sigmoid score.
4. **Severity mapping** — the score is bucketed into a severity/risk level (`Clean → Low → Moderate → High → Severe`) with a matching cleanup recommendation. This is a presentation-layer heuristic; it does not alter the model's prediction.
5. **Grad-CAM** — a gradient-based heatmap is generated against the last convolutional feature map, showing which pixels the model attended to. Read-only forward + gradient pass; model weights are never modified.
6. **Persist** — the image, Grad-CAM overlay, and result are saved to SQLite (`predictions.db`).
7. **Serve** — the frontend renders confidence, severity, explanation, and offers a PDF report download.

## 3. Dataset

> Fill in with your actual dataset details: source (e.g. Kaggle "Ocean
> plastic vs clean water" set), number of images per class, split ratios,
> and any augmentation used during training (flips, rotation, zoom, etc).

## 4. Training process

> Fill in with your actual training details: base model (MobileNetV2,
> ImageNet weights), which layers were frozen/fine-tuned, optimizer,
> learning rate, batch size, number of epochs, and early-stopping/callbacks
> used.

To get real, defensible numbers for the sections below instead of guessing:

```bash
cd backend
python compute_metrics.py   # edit VAL_DIR at the top of the file first
```

This writes `metrics.json` + confusion-matrix/training-curve images, which
`/api/metrics` serves as-is to the dashboard's **Model Metrics** section.

## 5. Result analysis

Once `compute_metrics.py` has been run against your real validation set,
this section (and the live dashboard) will show:

- **Accuracy, Precision, Recall, F1 Score**
- **Confusion matrix** (image + raw counts)
- **Training vs. validation accuracy/loss curves** (if `training_history.pkl` was saved during `model.fit`)
- Count of misclassified validation samples, for a false-positive/false-negative discussion in your report

## 6. Future scope

- Multi-class severity segmentation (not just binary plastic/no-plastic)
- Satellite/drone imagery ingestion for large-area monitoring
- Mobile app for field data collection by cleanup crews
- Active learning loop: route low-confidence predictions back into a labeling queue

---

## Setup

### Backend
```bash
cd backend
pip install -r requirements.txt
python app.py
```
Runs on `http://localhost:5000`. `predictions.db`, `static/uploads/`,
`static/gradcam/`, and `static/reports/` are created automatically on
first run.

### Frontend
```bash
cd frontend
npm install axios   # if not already installed
npm install
npm run dev
```
Set `VITE_API_URL` in a `.env` file if the backend isn't on
`http://localhost:5000`.

---

## What changed vs. the original project

| Area | Change |
|---|---|
| `backend/app.py` | Extended (not replaced) with history DB, Grad-CAM, PDF report, stats/analytics/metrics endpoints. The original `/predict` preprocessing and model-loading logic is untouched. |
| `backend/compute_metrics.py` | New — offline script to compute real accuracy/precision/recall/F1/confusion matrix/curves. |
| `frontend/src/components/*` | `Navbar`, `Hero`, `Footer`, `UploadCard`, `ResultCard`, `CircularProgress`, `LoadingSpinner`, `DashboardCards`, `TechSection`, `WorkflowSection` rebuilt to match the props `Dashboard.jsx` already used, since the originals weren't available to edit in place — replace with your real versions if you have them, keeping the same props. |
| `frontend/src/components/EnvironmentalImpactCard.jsx`, `PredictionHistory.jsx`, `MetricsPanel.jsx`, `ReportDownloadButton.jsx` | New components. |
| `frontend/src/context/ThemeContext.jsx` | New — dark mode. |
| `frontend/src/styles/global.css` | New — design tokens, glassmorphism, dark mode, all component styling. |
| `frontend/src/pages/Dashboard.jsx` | Same predict flow as your original; now also renders `EnvironmentalImpactCard`, `PredictionHistory`, and `MetricsPanel`. |
