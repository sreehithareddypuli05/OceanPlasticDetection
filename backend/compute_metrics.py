"""
compute_metrics.py
-------------------
Run this ONCE, locally, after training - it does not retrain your model.

It computes real evaluation numbers from your existing model and validation
data, and (optionally) plots training/validation curves from your saved
training history, then writes everything to backend/metrics.json.

The Flask API (`/api/metrics`) just serves this file - it never invents
numbers, so whatever this script computes is exactly what shows up on your
dashboard and in your report/documentation.

------------------------------------------------------------------
HOW TO USE
------------------------------------------------------------------
1. Point VAL_DIR below at your validation dataset. Expected layout
   (standard Keras `image_dataset_from_directory` / ImageDataGenerator style):

       validation/
           plastic/
               img1.jpg
               img2.jpg
           no_plastic/
               img1.jpg
               img2.jpg

2. (Optional) If you saved your Keras training History object during
   training, e.g.:

       history = model.fit(...)
       import pickle
       with open("training_history.pkl", "wb") as f:
           pickle.dump(history.history, f)

   place `training_history.pkl` in this same backend/ folder. If it's not
   found, the script just skips the training-curve section (confusion
   matrix / precision / recall / F1 still get computed from VAL_DIR).

3. Run:
       python compute_metrics.py

4. Restart the Flask server. GET /api/metrics will now return real numbers.
------------------------------------------------------------------
"""

import json
import os
import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import (
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
    accuracy_score,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "ocean_plastic_detector.keras")
HISTORY_PATH = os.path.join(BASE_DIR, "training_history.pkl")
METRICS_OUT_PATH = os.path.join(BASE_DIR, "metrics.json")
CURVES_DIR = os.path.join(BASE_DIR, "static", "curves")

# >>> EDIT THIS to point at your real validation folder <<<
VAL_DIR = os.path.join(BASE_DIR, "..", "dataset", "validation")

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
CLASS_NAMES = ["no_plastic", "plastic"]  # must match folder names alphabetically as Keras sees them

os.makedirs(CURVES_DIR, exist_ok=True)


def evaluate_on_validation_set():
    if not os.path.isdir(VAL_DIR):
        print(f"[compute_metrics] VAL_DIR not found at '{VAL_DIR}'. "
              "Edit the VAL_DIR constant at the top of this script and re-run. "
              "Skipping confusion matrix / precision / recall / F1.")
        return None

    print(f"[compute_metrics] Loading model from {MODEL_PATH}")
    model = tf.keras.models.load_model(MODEL_PATH)

    val_ds = tf.keras.utils.image_dataset_from_directory(
        VAL_DIR,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE,
        shuffle=False,
        label_mode="binary",
    )
    class_names = val_ds.class_names  # actual order Keras used
    val_ds = val_ds.map(lambda x, y: (x / 255.0, y))

    y_true, y_pred_prob = [], []
    for images, labels in val_ds:
        preds = model.predict(images, verbose=0)
        y_true.extend(labels.numpy().ravel().tolist())
        y_pred_prob.extend(preds.ravel().tolist())

    y_true = np.array(y_true)
    y_pred_prob = np.array(y_pred_prob)
    y_pred = (y_pred_prob > 0.5).astype(int)

    acc = accuracy_score(y_true, y_pred)
    precision = precision_score(y_true, y_pred, zero_division=0)
    recall = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)
    cm = confusion_matrix(y_true, y_pred)

    # Save a plotted confusion matrix image too, for docs/report use
    fig, ax = plt.subplots(figsize=(4, 4))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(class_names)
    ax.set_yticklabels(class_names)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title("Confusion Matrix")
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", color="black")
    fig.tight_layout()
    fig.savefig(os.path.join(CURVES_DIR, "confusion_matrix.png"), dpi=150)
    plt.close(fig)

    # False positives / false negatives, for a "misclassified sample" gallery
    misclassified_idx = np.where(y_pred != y_true.astype(int))[0].tolist()

    return {
        "accuracy": round(float(acc) * 100, 2),
        "precision": round(float(precision) * 100, 2),
        "recall": round(float(recall) * 100, 2),
        "f1_score": round(float(f1) * 100, 2),
        "confusion_matrix": cm.tolist(),
        "class_names": class_names,
        "num_validation_samples": int(len(y_true)),
        "num_misclassified": len(misclassified_idx),
        "confusion_matrix_image": "/static/curves/confusion_matrix.png",
    }


def plot_training_curves():
    if not os.path.exists(HISTORY_PATH):
        print(f"[compute_metrics] No training_history.pkl found at '{HISTORY_PATH}'. "
              "Skipping training/validation curve plots.")
        return None

    with open(HISTORY_PATH, "rb") as f:
        history = pickle.load(f)

    epochs = range(1, len(history.get("accuracy", history.get("acc", []))) + 1)
    acc_key = "accuracy" if "accuracy" in history else "acc"
    val_acc_key = "val_accuracy" if "val_accuracy" in history else "val_acc"

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(epochs, history[acc_key], label="Training Accuracy")
    if val_acc_key in history:
        ax.plot(epochs, history[val_acc_key], label="Validation Accuracy")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Accuracy")
    ax.set_title("Training vs Validation Accuracy")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(CURVES_DIR, "accuracy_curve.png"), dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    ax.plot(epochs, history["loss"], label="Training Loss")
    if "val_loss" in history:
        ax.plot(epochs, history["val_loss"], label="Validation Loss")
    ax.set_xlabel("Epoch")
    ax.set_ylabel("Loss")
    ax.set_title("Training vs Validation Loss")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(CURVES_DIR, "loss_curve.png"), dpi=150)
    plt.close(fig)

    return {
        "epochs_trained": len(list(epochs)),
        "final_training_accuracy": round(float(history[acc_key][-1]) * 100, 2),
        "final_validation_accuracy": round(float(history[val_acc_key][-1]) * 100, 2) if val_acc_key in history else None,
        "final_training_loss": round(float(history["loss"][-1]), 4),
        "final_validation_loss": round(float(history["val_loss"][-1]), 4) if "val_loss" in history else None,
        "accuracy_curve_image": "/static/curves/accuracy_curve.png",
        "loss_curve_image": "/static/curves/loss_curve.png",
    }


if __name__ == "__main__":
    metrics = {}

    eval_metrics = evaluate_on_validation_set()
    if eval_metrics:
        metrics["evaluation"] = eval_metrics

    curve_metrics = plot_training_curves()
    if curve_metrics:
        metrics["training"] = curve_metrics

    if not metrics:
        print("[compute_metrics] Nothing computed - check VAL_DIR and/or "
              "training_history.pkl and re-run.")
    else:
        with open(METRICS_OUT_PATH, "w") as f:
            json.dump(metrics, f, indent=2)
        print(f"[compute_metrics] Wrote {METRICS_OUT_PATH}")
        print("[compute_metrics] Restart the Flask server to serve it via /api/metrics")
