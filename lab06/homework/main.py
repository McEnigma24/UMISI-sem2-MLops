"""Run Banking77 homework steps."""
from __future__ import annotations

import argparse

import pandas as pd

from homework import config
from homework.behavioral import run_section5
from homework.cleaning import run_section2
from homework.data import run_section1
from homework.evaluation import run_section4
from homework.explain import run_section6


def load_or_run_data():
    if config.OUTPUTS.joinpath("train_raw.parquet").exists():
        train = pd.read_parquet(config.OUTPUTS / "train_raw.parquet")
        test = pd.read_parquet(config.OUTPUTS / "test_raw.parquet")
        names = pd.read_csv(config.OUTPUTS / "intent_names.csv")["intent_name"].tolist()
        return train, test, names
    return run_section1()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--steps",
        default="data,clean,eval,behavioral,explain",
        help="Comma-separated: data,clean,eval,behavioral,explain",
    )
    args = parser.parse_args()
    steps = {s.strip() for s in args.steps.split(",")}

    train, test, names = load_or_run_data() if "data" in steps or any(
        s in steps for s in ("clean", "eval", "behavioral", "explain")
    ) else (None, None, None)

    if "data" in steps:
        train, test, names = run_section1()

    if "clean" in steps:
        train, test, names = load_or_run_data() if train is None else (train, test, names)
        train_clean, test_clean, _ = run_section2(train, test)
    elif config.TRAIN_CLEAN.exists():
        train_clean = pd.read_parquet(config.TRAIN_CLEAN)
        test_clean = pd.read_parquet(config.TEST_CLEAN)
    else:
        train_clean = test_clean = None

    classifier = None
    if any(s in steps for s in ("eval", "behavioral", "explain")):
        if test_clean is None:
            test_clean = pd.read_parquet(config.TEST_CLEAN)
        if not names:
            names = pd.read_csv(config.OUTPUTS / "intent_names.csv")["intent_name"].tolist()
        from homework.basal_model import BasalIntentClassifier

        classifier = BasalIntentClassifier(names, batch_size=config.BASAL_BATCH_SIZE)

    if "eval" in steps and test_clean is not None and classifier is not None:
        run_section4(test_clean, names, classifier)

    if "behavioral" in steps and test_clean is not None and classifier is not None:
        run_section5(test_clean, names, classifier)

    if "explain" in steps and test_clean is not None and classifier is not None:
        run_section6(test_clean, names, classifier)


if __name__ == "__main__":
    main()