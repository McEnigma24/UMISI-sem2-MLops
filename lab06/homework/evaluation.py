"""Section 4: metrics, per-class F1, multiclass calibration."""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.utils import resample

from homework.basal_model import BasalIntentClassifier
from homework.config import METRICS_JSON, OUTPUTS, RANDOM_STATE, TEST_CLEAN, TEST_SAMPLE_SIZE


def multiclass_ece(y_true: np.ndarray, y_proba: np.ndarray, n_bins: int = 10) -> float:
    confidence = y_proba.max(axis=1)
    preds = y_proba.argmax(axis=1)
    correct = preds == y_true
    bins = np.linspace(0, 1.0, n_bins + 1)
    ece = 0.0
    for low, high in zip(bins[:-1], bins[1:]):
        in_bin = (confidence > low) & (confidence <= high)
        if in_bin.any():
            ece += in_bin.mean() * abs(correct[in_bin].mean() - confidence[in_bin].mean())
    return float(ece)


def run_section4(test_clean: pd.DataFrame, intent_names: list[str], classifier: BasalIntentClassifier | None = None) -> dict:
    df = resample(
        test_clean,
        replace=False,
        n_samples=min(TEST_SAMPLE_SIZE, len(test_clean)),
        random_state=RANDOM_STATE,
        stratify=test_clean["label"],
    ).reset_index(drop=True)

    texts = df["text"].tolist()
    y_true = df["label"].to_numpy(dtype=int)

    if classifier is None:
        classifier = BasalIntentClassifier(intent_names)

    logits = classifier.predict_logits(texts)
    y_proba = torch_softmax(logits, classifier.temperature)
    y_proba_raw = torch_softmax(logits, 1.0)
    y_pred = y_proba.argmax(axis=1)

    # save predictions for later steps
    pred_df = df.copy()
    pred_df["y_pred"] = y_pred
    pred_df["intent_pred"] = [intent_names[i] for i in y_pred]
    pred_df["confidence"] = y_proba.max(axis=1)
    pred_df.to_parquet(OUTPUTS / "eval_predictions.parquet", index=False)
    np.save(OUTPUTS / "eval_y_proba.npy", y_proba)
    np.save(OUTPUTS / "eval_y_true.npy", y_true)

    metrics = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "mcc": float(matthews_corrcoef(y_true, y_pred)),
        "auroc_ovo": float(roc_auc_score(y_true, y_proba, multi_class="ovo", average="macro")),
        "ece_calibrated": multiclass_ece(y_true, y_proba),
        "ece_raw": multiclass_ece(y_true, y_proba_raw),
        "n_test_samples": len(y_true),
    }
    METRICS_JSON.write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

    f1_per_class = f1_score(y_true, y_pred, average=None, zero_division=0)
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.bar(range(77), f1_per_class)
    ax.set_xlabel("Class index")
    ax.set_ylabel("F1")
    ax.set_title("Per-class F1 (basal zero-shot)")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "f1_per_class.png", dpi=120)
    plt.close(fig)

    pd.DataFrame({"class_idx": range(77), "intent": intent_names, "f1": f1_per_class}).to_csv(
        OUTPUTS / "f1_per_class.csv", index=False
    )

    conf = y_proba.max(axis=1)
    correct = (y_pred == y_true).astype(float)
    fig, ax = plt.subplots(figsize=(5, 5))
    n_bins = 10
    bins = np.linspace(0, 1, n_bins + 1)
    bin_accs, bin_confs = [], []
    for low, high in zip(bins[:-1], bins[1:]):
        mask = (conf > low) & (conf <= high)
        if mask.any():
            bin_accs.append(correct[mask].mean())
            bin_confs.append(conf[mask].mean())
    ax.plot([0, 1], [0, 1], "k--", label="Perfect")
    ax.plot(bin_confs, bin_accs, "o-", label="basal (calibrated)")
    ax.set_xlabel("Confidence")
    ax.set_ylabel("Accuracy")
    ax.legend()
    ax.set_title("Multiclass calibration (top-class confidence)")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "calibration_multiclass.png", dpi=120)
    plt.close(fig)

    return metrics


def torch_softmax(logits, temperature: float) -> np.ndarray:
    import torch

    return torch.softmax(logits / temperature, dim=-1).numpy()