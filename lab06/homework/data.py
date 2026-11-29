"""Section 1: load Banking77, exploration plots."""
from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd
from datasets import load_dataset

from homework.config import OUTPUTS, RANDOM_STATE


def intent_names(ds) -> list[str]:
    return [n.replace("_", " ") for n in ds["train"].features["label"].names]


def load_banking77() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    ds = load_dataset("PolyAI/banking77")
    names = intent_names(ds)
    train = ds["train"].to_pandas()
    test = ds["test"].to_pandas()
    return train, test, names


def explore_and_plot(train: pd.DataFrame, test: pd.DataFrame) -> dict:
    report: dict = {}
    for split_name, df in ("train", train), ("test", test):
        report[f"{split_name}_rows"] = len(df)
        report[f"{split_name}_dtypes"] = {k: str(v) for k, v in df.dtypes.items()}
        report[f"{split_name}_nulls"] = df.isnull().sum().to_dict()
        report[f"{split_name}_exact_dup_text"] = int(df["text"].duplicated().sum())

    print("=== Banking77 exploration ===")
    for k, v in report.items():
        print(f"{k}: {v}")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    train["label"].value_counts().sort_index().plot(kind="bar", ax=axes[0], title="Train class distribution")
    test["label"].value_counts().sort_index().plot(kind="bar", ax=axes[1], title="Test class distribution")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "class_distribution.png", dpi=120)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    train["text"].str.len().plot.hist(bins=50, ax=axes[0], title="Train text lengths")
    test["text"].str.len().plot.hist(bins=50, ax=axes[1], title="Test text lengths")
    fig.tight_layout()
    fig.savefig(OUTPUTS / "text_length_hist.png", dpi=120)
    plt.close(fig)

    pd.DataFrame([report]).T.to_csv(OUTPUTS / "exploration_summary.csv", header=["value"])
    return report


def run_section1() -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    train, test, names = load_banking77()
    explore_and_plot(train, test)
    train.to_parquet(OUTPUTS / "train_raw.parquet", index=False)
    test.to_parquet(OUTPUTS / "test_raw.parquet", index=False)
    pd.Series(names, name="intent_name").to_csv(OUTPUTS / "intent_names.csv", index=False)
    return train, test, names