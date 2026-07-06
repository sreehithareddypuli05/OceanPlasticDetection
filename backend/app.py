"""
Ocean Plastic Detection - Flask Inference API
------------------------------------------------
Loads the pre-trained MobileNetV2 model (ocean_plastic_detector.keras)
ONCE at startup and exposes:

    POST   /predict              -> run inference on an uploaded image
    GET    /api/history          -> paginated prediction history
    DELETE /api/history/<id>     -> delete one history record
    GET    /api/stats            -> dashboard aggregate statistics
    GET    /api/analytics        -> class distribution + trend over time
    GET    /api/recent           -> last N predictions
    GET    /api/report/<id>      -> downloadable PDF report for one prediction
    GET    /api/metrics          -> precomputed accuracy/precision/recall/F1/
                                     confusion matrix + training curves
                                     (produced offline by compute_metrics.py)
    GET    /static/<path>        -> serves saved uploads / Grad-CAM overlays

This file does NOT retrain or fine-tune the model. It only loads the
existing .keras file and runs inference, using the exact same
preprocessing steps used during training:
    1. Resize to 224x224
    2. Convert to RGB
    3. Normalize pixel values to the 0-1 range (divide by 255)

Everything added on top (history, stats, Grad-CAM, PDF report) is purely
presentation / analysis layer - the trained model itself is untouched.
"""

import io
import json
import os
import sqlite3
import time
import uuid
from datetime import datetime, timedelta

import numpy as np
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from PIL import Image

# TensorFlow import is placed after other imports to keep startup logs clean.
import tensorflow as tf
import matplotlib

matplotlib.use("Agg")  # headless rendering for Grad-CAM overlay generation
import matplotlib.cm as cm

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "ocean_plastic_detector.keras")
IMG_SIZE = (224, 224)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp"}

STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOADS_DIR = os.path.join(STATIC_DIR, "uploads")
GRADCAM_DIR = os.path.join(STATIC_DIR, "gradcam")
REPORTS_DIR = os.path.join(STATIC_DIR, "reports")
DB_PATH = os.path.join(BASE_DIR, "predictions.db")
METRICS_PATH = os.path.join(BASE_DIR, "metrics.json")

for d in (UPLOADS_DIR, GRADCAM_DIR, REPORTS_DIR):
    os.makedirs(d, exist_ok=True)

app = Flask(__name__)
CORS(app)  # Allow the React dev server (and any origin) to call this API.

# --------------------------------------------------------------------------
# Load the trained model ONCE at startup (not on every request).
# --------------------------------------------------------------------------
print(f"[startup] Loading model from: {MODEL_PATH}")
if not os.path.exists(MODEL_PATH):
    raise FileNotFoundError(
        f"Model file not found at '{MODEL_PATH}'. "
        "Place your trained 'ocean_plastic_detector.keras' file inside the "
        "backend/ folder before starting the server."
    )

model = tf.keras.models.load_model(MODEL_PATH)
print("[startup] Model loaded successfully. Ready to serve predictions.")

# Warm up the model graph once so the first real request isn't slow, and so
# Grad-CAM's tape-based call works against a built model.
try:
    _ = model.predict(np.zeros((1, *IMG_SIZE, 3), dtype=np.float32), verbose=0)
except Exception as _warm_exc:  # noqa: BLE001
    print(f"[startup] Warm-up predict skipped: {_warm_exc}")


# --------------------------------------------------------------------------
# SQLite - prediction history
# --------------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            image_path TEXT NOT NULL,
            gradcam_path TEXT,
            label TEXT NOT NULL,
            confidence REAL NOT NULL,
            raw_score REAL NOT NULL,
            severity TEXT NOT NULL,
            recommendation TEXT NOT NULL,
            prediction_time_ms REAL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


init_db()


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """
    Reproduces the exact preprocessing pipeline used during training:
    resize -> RGB -> normalize (1/255) -> batch dimension.
    """
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    image = image.resize(IMG_SIZE)
    array = np.asarray(image, dtype=np.float32) / 255.0
    array = np.expand_dims(array, axis=0)  # shape: (1, 224, 224, 3)
    return array


def classify_severity(label: str, confidence: float) -> dict:
    """
    Maps a prediction into a human-readable severity + recommendation.
    This is a presentation-layer heuristic on top of the existing model
    output - it does not change what the model predicts.
    """
    if label == "No Plastic Detected":
        return {
            "severity": "Clean",
            "risk_level": "Low",
            "recommendation": (
                "No visible plastic waste detected. Continue routine monitoring "
                "of this location on a regular schedule."
            ),
        }

    if confidence >= 90:
        return {
            "severity": "Severe",
            "risk_level": "Critical",
            "recommendation": (
                "High-confidence plastic detection. Recommend prioritizing this "
                "location for cleanup deployment and flagging it for repeat "
                "monitoring within 48 hours."
            ),
        }
    if confidence >= 75:
        return {
            "severity": "High",
            "risk_level": "High",
            "recommendation": (
                "Likely plastic waste present. Schedule a cleanup crew visit "
                "within the week and re-photograph to confirm."
            ),
        }
    if confidence >= 60:
        return {
            "severity": "Moderate",
            "risk_level": "Medium",
            "recommendation": (
                "Possible plastic waste with moderate confidence. Add to the "
                "watch list and re-check with a clearer image if possible."
            ),
        }
    return {
        "severity": "Low",
        "risk_level": "Low",
        "recommendation": (
            "Low-confidence plastic signal. Treat as inconclusive; a manual "
            "review of the image is recommended before acting on it."
        ),
    }


# --------------------------------------------------------------------------
# Grad-CAM
# --------------------------------------------------------------------------
def _find_last_conv_layer(keras_model):
    """
    Walks the model (including nested Functional/Sequential sub-models, e.g.
    a wrapped MobileNetV2 base) from the end backwards and returns the last
    layer whose output is a 4D feature map (batch, h, w, channels).
    Works without knowing exact layer names ahead of time.
    """
    for layer in reversed(keras_model.layers):
        # Recurse into nested models (MobileNetV2 base is usually one of these)
        if hasattr(layer, "layers") and len(layer.layers) > 0:
            found = _find_last_conv_layer(layer)
            if found is not None:
                return found
        try:
            shape = layer.output_shape
        except Exception:  # noqa: BLE001
            continue
        if isinstance(shape, tuple) and len(shape) == 4:
            return layer
    return None


_last_conv_layer = None
try:
    _last_conv_layer = _find_last_conv_layer(model)
    if _last_conv_layer is not None:
        print(f"[startup] Grad-CAM target layer: {_last_conv_layer.name}")
except Exception as _gc_exc:  # noqa: BLE001
    print(f"[startup] Grad-CAM target layer lookup failed: {_gc_exc}")


def generate_gradcam(processed_image: np.ndarray, save_path: str) -> bool:
    """
    Generates a Grad-CAM heatmap overlay for a single-output (sigmoid)
    binary classifier and saves it to save_path. Returns True on success.
    Does not alter model weights in any way - read-only forward + gradient pass.
    """
    if _last_conv_layer is None:
        return False

    try:
        grad_model = tf.keras.models.Model(
            inputs=model.inputs,
            outputs=[_last_conv_layer.output, model.output],
        )

        img_tensor = tf.convert_to_tensor(processed_image)

        with tf.GradientTape() as tape:
            conv_outputs, predictions = grad_model(img_tensor)
            loss = predictions[:, 0]

        grads = tape.gradient(loss, conv_outputs)
        pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

        conv_outputs = conv_outputs[0]
        heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
        heatmap = tf.squeeze(heatmap)
        heatmap = tf.maximum(heatmap, 0) / (tf.math.reduce_max(heatmap) + 1e-8)
        heatmap = heatmap.numpy()

        heatmap_img = Image.fromarray(np.uint8(255 * heatmap)).resize(IMG_SIZE)
        heatmap_arr = np.array(heatmap_img)

        colormap = cm.get_cmap("jet")
        colored_heatmap = colormap(heatmap_arr / 255.0)[:, :, :3]
        colored_heatmap = np.uint8(colored_heatmap * 255)

        original = np.uint8(processed_image[0] * 255)
        overlay = np.uint8(original * 0.6 + colored_heatmap * 0.4)

        Image.fromarray(overlay).save(save_path)
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[gradcam] Skipped due to error: {exc}")
        return False


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
@app.route("/", methods=["GET"])
def health_check():
    return jsonify(
        {
            "status": "ok",
            "message": "Ocean Plastic Detection API is running.",
            "model_loaded": model is not None,
            "gradcam_available": _last_conv_layer is not None,
        }
    )


@app.route("/predict", methods=["POST"])
def predict():
    if "image" not in request.files:
        return jsonify({"error": "No image file found. Send it as form-data with key 'image'."}), 400

    file = request.files["image"]

    if file.filename == "":
        return jsonify({"error": "No file selected."}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type. Use PNG, JPG, JPEG, WEBP, or BMP."}), 400

    try:
        start_time = time.time()

        image_bytes = file.read()
        processed_image = preprocess_image(image_bytes)

        raw_prediction = model.predict(processed_image, verbose=0)
        score = float(np.ravel(raw_prediction)[0])

        if score > 0.5:
            label = "Plastic Detected"
            confidence = score * 100
        else:
            label = "No Plastic Detected"
            confidence = (1 - score) * 100

        confidence = round(confidence, 2)
        elapsed_ms = round((time.time() - start_time) * 1000, 2)

        severity_info = classify_severity(label, confidence)

        # Persist the original image
        ext = file.filename.rsplit(".", 1)[1].lower()
        unique_id = uuid.uuid4().hex[:12]
        stored_filename = f"{unique_id}.{ext}"
        image_path = os.path.join(UPLOADS_DIR, stored_filename)
        with open(image_path, "wb") as f:
            f.write(image_bytes)

        # Grad-CAM overlay (best-effort; never blocks the prediction response)
        gradcam_filename = f"{unique_id}_gradcam.png"
        gradcam_path = os.path.join(GRADCAM_DIR, gradcam_filename)
        gradcam_ok = generate_gradcam(processed_image, gradcam_path)

        created_at = datetime.utcnow().isoformat()

        conn = get_db()
        cur = conn.execute(
            """
            INSERT INTO predictions
                (filename, image_path, gradcam_path, label, confidence, raw_score,
                 severity, recommendation, prediction_time_ms, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                file.filename,
                f"/static/uploads/{stored_filename}",
                f"/static/gradcam/{gradcam_filename}" if gradcam_ok else None,
                label,
                confidence,
                score,
                severity_info["severity"],
                severity_info["recommendation"],
                elapsed_ms,
                created_at,
            ),
        )
        conn.commit()
        new_id = cur.lastrowid
        conn.close()

        return jsonify(
            {
                "id": new_id,
                "prediction": label,
                "confidence": confidence,
                "raw_score": round(score, 4),
                "probabilities": {
                    "plastic": round(score * 100, 2),
                    "no_plastic": round((1 - score) * 100, 2),
                },
                "severity": severity_info["severity"],
                "risk_level": severity_info["risk_level"],
                "recommendation": severity_info["recommendation"],
                "prediction_time_ms": elapsed_ms,
                "image_url": f"/static/uploads/{stored_filename}",
                "gradcam_url": f"/static/gradcam/{gradcam_filename}" if gradcam_ok else None,
                "created_at": created_at,
            }
        )

    except Exception as exc:  # noqa: BLE001 - surface the error to the client for debugging
        return jsonify({"error": f"Prediction failed: {str(exc)}"}), 500


@app.route("/static/<path:subpath>", methods=["GET"])
def serve_static(subpath):
    return send_from_directory(STATIC_DIR, subpath)


@app.route("/api/history", methods=["GET"])
def get_history():
    page = max(int(request.args.get("page", 1)), 1)
    limit = min(max(int(request.args.get("limit", 10)), 1), 100)
    offset = (page - 1) * limit

    conn = get_db()
    total = conn.execute("SELECT COUNT(*) AS c FROM predictions").fetchone()["c"]
    rows = conn.execute(
        "SELECT * FROM predictions ORDER BY id DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    conn.close()

    return jsonify(
        {
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": (total + limit - 1) // limit if limit else 0,
            "results": [dict(row) for row in rows],
        }
    )


@app.route("/api/history/<int:record_id>", methods=["DELETE"])
def delete_history(record_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM predictions WHERE id = ?", (record_id,)).fetchone()
    if row is None:
        conn.close()
        return jsonify({"error": "Record not found."}), 404

    conn.execute("DELETE FROM predictions WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()

    # Best-effort cleanup of stored files
    for rel_path in (row["image_path"], row["gradcam_path"]):
        if rel_path:
            abs_path = os.path.join(BASE_DIR, rel_path.lstrip("/"))
            if os.path.exists(abs_path):
                try:
                    os.remove(abs_path)
                except OSError:
                    pass

    return jsonify({"message": f"Record {record_id} deleted."})


@app.route("/api/recent", methods=["GET"])
def get_recent():
    n = min(max(int(request.args.get("n", 5)), 1), 50)
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM predictions ORDER BY id DESC LIMIT ?", (n,)
    ).fetchall()
    conn.close()
    return jsonify({"results": [dict(row) for row in rows]})


@app.route("/api/stats", methods=["GET"])
def get_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) AS c FROM predictions").fetchone()["c"]
    plastic_count = conn.execute(
        "SELECT COUNT(*) AS c FROM predictions WHERE label = 'Plastic Detected'"
    ).fetchone()["c"]
    avg_conf = conn.execute("SELECT AVG(confidence) AS a FROM predictions").fetchone()["a"]
    avg_time = conn.execute(
        "SELECT AVG(prediction_time_ms) AS a FROM predictions"
    ).fetchone()["a"]

    today = datetime.utcnow().date().isoformat()
    today_count = conn.execute(
        "SELECT COUNT(*) AS c FROM predictions WHERE created_at LIKE ?",
        (f"{today}%",),
    ).fetchone()["c"]

    severity_breakdown = conn.execute(
        "SELECT severity, COUNT(*) AS c FROM predictions GROUP BY severity"
    ).fetchall()

    conn.close()

    return jsonify(
        {
            "total_predictions": total,
            "plastic_detected_count": plastic_count,
            "no_plastic_count": total - plastic_count,
            "plastic_detection_rate": round((plastic_count / total) * 100, 2) if total else 0,
            "average_confidence": round(avg_conf, 2) if avg_conf else 0,
            "average_prediction_time_ms": round(avg_time, 2) if avg_time else 0,
            "predictions_today": today_count,
            "severity_breakdown": {row["severity"]: row["c"] for row in severity_breakdown},
        }
    )


@app.route("/api/analytics", methods=["GET"])
def get_analytics():
    days = min(max(int(request.args.get("days", 7)), 1), 90)
    conn = get_db()

    since = (datetime.utcnow() - timedelta(days=days)).isoformat()
    rows = conn.execute(
        "SELECT created_at, label, confidence FROM predictions WHERE created_at >= ? ORDER BY created_at ASC",
        (since,),
    ).fetchall()
    conn.close()

    trend = {}
    for row in rows:
        day = row["created_at"][:10]
        trend.setdefault(day, {"date": day, "plastic": 0, "no_plastic": 0, "confidence_sum": 0, "count": 0})
        trend[day]["count"] += 1
        trend[day]["confidence_sum"] += row["confidence"]
        if row["label"] == "Plastic Detected":
            trend[day]["plastic"] += 1
        else:
            trend[day]["no_plastic"] += 1

    trend_list = []
    for day_data in trend.values():
        trend_list.append(
            {
                "date": day_data["date"],
                "plastic": day_data["plastic"],
                "no_plastic": day_data["no_plastic"],
                "average_confidence": round(day_data["confidence_sum"] / day_data["count"], 2),
            }
        )
    trend_list.sort(key=lambda d: d["date"])

    return jsonify({"days_requested": days, "trend": trend_list})


@app.route("/api/metrics", methods=["GET"])
def get_metrics():
    """
    Serves precomputed model-evaluation metrics (accuracy, precision, recall,
    F1, confusion matrix, training/validation curves). These numbers are NOT
    computed live - they come from running compute_metrics.py once against
    your real validation set / training history, which writes metrics.json.
    """
    if not os.path.exists(METRICS_PATH):
        return (
            jsonify(
                {
                    "available": False,
                    "message": (
                        "metrics.json not found. Run 'python compute_metrics.py' "
                        "once (pointing it at your validation dataset and/or "
                        "training history) to generate it, then restart the API."
                    ),
                }
            ),
            200,
        )

    with open(METRICS_PATH, "r") as f:
        metrics = json.load(f)
    metrics["available"] = True
    return jsonify(metrics)


@app.route("/api/report/<int:record_id>", methods=["GET"])
def download_report(record_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM predictions WHERE id = ?", (record_id,)).fetchone()
    conn.close()

    if row is None:
        return jsonify({"error": "Record not found."}), 404

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.lib import colors
        from reportlab.pdfgen import canvas
    except ImportError:
        return (
            jsonify({"error": "reportlab is not installed. Run: pip install reportlab"}),
            500,
        )

    report_path = os.path.join(REPORTS_DIR, f"report_{record_id}.pdf")
    c = canvas.Canvas(report_path, pagesize=A4)
    width, height = A4

    c.setFillColor(colors.HexColor("#0B3D62"))
    c.rect(0, height - 30 * mm, width, 30 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(20 * mm, height - 18 * mm, "Ocean Plastic Detection - Analysis Report")

    y = height - 45 * mm
    c.setFillColor(colors.black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(20 * mm, y, f"Record ID: {row['id']}")
    y -= 8 * mm
    c.setFont("Helvetica", 11)
    c.drawString(20 * mm, y, f"File name: {row['filename']}")
    y -= 7 * mm
    c.drawString(20 * mm, y, f"Timestamp (UTC): {row['created_at']}")
    y -= 10 * mm

    c.setFont("Helvetica-Bold", 13)
    c.drawString(20 * mm, y, f"Prediction: {row['label']}")
    y -= 8 * mm
    c.setFont("Helvetica", 11)
    c.drawString(20 * mm, y, f"Confidence: {row['confidence']}%")
    y -= 7 * mm
    c.drawString(20 * mm, y, f"Severity: {row['severity']}")
    y -= 10 * mm

    c.setFont("Helvetica-Bold", 12)
    c.drawString(20 * mm, y, "Recommendation:")
    y -= 7 * mm
    c.setFont("Helvetica", 10)
    text_obj = c.beginText(20 * mm, y)
    text_obj.setLeading(14)
    for line in _wrap_text(row["recommendation"], 95):
        text_obj.textLine(line)
    c.drawText(text_obj)
    y = text_obj.getY() - 10 * mm

    image_abs_path = os.path.join(BASE_DIR, row["image_path"].lstrip("/"))
    if os.path.exists(image_abs_path):
        try:
            c.drawImage(image_abs_path, 20 * mm, y - 70 * mm, width=70 * mm, height=70 * mm, preserveAspectRatio=True)
        except Exception:  # noqa: BLE001
            pass

    if row["gradcam_path"]:
        gradcam_abs_path = os.path.join(BASE_DIR, row["gradcam_path"].lstrip("/"))
        if os.path.exists(gradcam_abs_path):
            try:
                c.drawImage(
                    gradcam_abs_path,
                    110 * mm,
                    y - 70 * mm,
                    width=70 * mm,
                    height=70 * mm,
                    preserveAspectRatio=True,
                )
            except Exception:  # noqa: BLE001
                pass

    c.setFont("Helvetica-Oblique", 8)
    c.drawString(20 * mm, 15 * mm, "Auto-generated report - Ocean Plastic Detection System")

    c.save()

    return send_file(report_path, as_attachment=True, download_name=f"report_{record_id}.pdf")


def _wrap_text(text: str, width: int):
    words = text.split()
    lines, current = [], ""
    for word in words:
        if len(current) + len(word) + 1 <= width:
            current = f"{current} {word}".strip()
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


if __name__ == "__main__":
    # host=0.0.0.0 makes the API reachable from other devices on the network.
    app.run(debug=True, host="0.0.0.0", port=5000)
