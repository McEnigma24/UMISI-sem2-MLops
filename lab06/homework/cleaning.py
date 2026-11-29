"""Section 2: CleanLab on Banking77 train/test."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
from cleanlab import Datalab
from sentence_transformers import SentenceTransformer
from sklearn.linear_model import LogisticRegressionCV
from sklearn.metrics import f1_score
from sklearn.model_selection import cross_val_predict

from homework.config import EMBEDDING_MODEL, OUTPUTS, RANDOM_STATE, TEST_CLEAN, TRAIN_CLEAN


def embed_texts(model: SentenceTransformer, texts: np.ndarray) -> np.ndarray:
    return model.encode(texts, show_progress_bar=True, batch_size=64)


def get_cv_probs(embeddings: np.ndarray, labels: np.ndarray) -> np.ndarray:
    clf = LogisticRegressionCV(
        cv=5,
        class_weight="balanced",
        max_iter=2000,
        n_jobs=-1,
        random_state=RANDOM_STATE,
    )
    return cross_val_predict(clf, embeddings, labels, method="predict_proba", cv=5, n_jobs=-1)


def fit_full_clf(embeddings: np.ndarray, labels: np.ndarray) -> LogisticRegressionCV:
    clf = LogisticRegressionCV(
        cv=5,
        class_weight="balanced",
        max_iter=2000,
        n_jobs=-1,
        random_state=RANDOM_STATE,
    )
    clf.fit(embeddings, labels)
    return clf


def apply_cleanlab_fixes(df: pd.DataFrame, texts: np.ndarray, labels: np.ndarray, pred_probs: np.ndarray, embeddings: np.ndarray) -> tuple[pd.DataFrame, dict]:
    data_dict = {"texts": texts, "labels": labels}
    lab = Datalab(data_dict, label_name="labels", task="classification")
    lab.find_issues(pred_probs=pred_probs, features=embeddings)

    summary: dict = {}
    df_out = df.copy()

    dup = lab.get_issues("near_duplicate")
    dup = dup[dup["is_near_duplicate_issue"]]
    to_drop: set[int] = set()
    for idx, row in dup.iterrows():
        if idx not in to_drop:
            to_drop.update(row["near_duplicate_sets"])
    df_out = df_out.drop(index=sorted(to_drop), errors="ignore")
    summary["near_duplicates_dropped"] = len(to_drop)

    label_issues = lab.get_issues("label")
    label_issues = label_issues[label_issues["is_label_issue"]]
    label_issues = label_issues[label_issues.index.isin(df_out.index)]
    for idx, row in label_issues.iterrows():
        df_out.at[idx, "label"] = int(row["predicted_label"])
    summary["labels_fixed"] = len(label_issues)

    outlier_issues = lab.get_issues("outlier")
    outlier_issues = outlier_issues[outlier_issues["is_outlier_issue"]]
    outlier_issues = outlier_issues[outlier_issues.index.isin(df_out.index)]
    outlier_drop = outlier_issues.sort_values("outlier_score").head(max(1, len(outlier_issues) // 10)).index.tolist()
    df_out = df_out.drop(index=outlier_drop, errors="ignore")
    summary["outliers_dropped"] = len(outlier_drop)

    df_out = df_out.reset_index(drop=True)
    label_issues.head(50).to_csv(OUTPUTS / "train_label_issues.csv")
    dup.head(50).to_csv(OUTPUTS / "train_duplicate_issues.csv")
    outlier_issues.head(20).to_csv(OUTPUTS / "train_outlier_issues.csv")
    return df_out, summary


def run_section2(train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    embedder = SentenceTransformer(EMBEDDING_MODEL)
    train_texts = train["text"].values
    train_labels = train["label"].values.astype(int)
    train_emb = embed_texts(embedder, train_texts)
    train_probs = get_cv_probs(train_emb, train_labels)

    y_pred = train_probs.argmax(axis=1)
    baseline_f1 = f1_score(train_labels, y_pred, average="macro")
    print(f"LR+MiniLM CV macro-F1 (before cleaning): {baseline_f1:.4f}")

    train_clean, train_summary = apply_cleanlab_fixes(train, train_texts, train_labels, train_probs, train_emb)
    train_clean.to_parquet(TRAIN_CLEAN, index=False)

    test_texts = test["text"].values
    test_labels = test["label"].values.astype(int)
    test_emb = embed_texts(embedder, test_texts)
    clf = fit_full_clf(embed_texts(embedder, train_clean["text"].values), train_clean["label"].values.astype(int))
    test_probs = clf.predict_proba(test_emb)
    test_clean, test_summary = apply_cleanlab_fixes(test, test_texts, test_labels, test_probs, test_emb)
    test_clean.to_parquet(TEST_CLEAN, index=False)

    summary = {
        "baseline_train_macro_f1": float(baseline_f1),
        "train": train_summary,
        "test": test_summary,
        "train_rows_after": len(train_clean),
        "test_rows_after": len(test_clean),
    }
    (OUTPUTS / "cleaning_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return train_clean, test_clean, summary