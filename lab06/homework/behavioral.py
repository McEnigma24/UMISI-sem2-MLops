"""Section 5: LangTest behavioral testing."""
from __future__ import annotations

import pandas as pd
from langtest import Harness

from homework.basal_model import BasalIntentClassifier
from homework.config import LANGTEST_SAMPLE_SIZE, OUTPUTS, RANDOM_STATE


class BasalIntentWrapper:
    def __init__(self, classifier: BasalIntentClassifier):
        self.classifier = classifier
        self.intent_names = classifier.intent_names

    def predict(self, text: str) -> str:
        idx = int(self.classifier.predict_intent_indices([text])[0])
        return self.intent_names[idx]


def run_section5(test_clean: pd.DataFrame, intent_names: list[str], classifier: BasalIntentClassifier) -> None:
    df = test_clean.sample(n=min(LANGTEST_SAMPLE_SIZE, len(test_clean)), random_state=RANDOM_STATE).copy()
    df["label"] = df["label"].map(lambda i: repr(intent_names[int(i)]))
    csv_path = OUTPUTS / "langtest_data.csv"
    df[["text", "label"]].to_csv(csv_path, index=False)

    wrapper = BasalIntentWrapper(classifier)

    harness = Harness(
        task="text-classification",
        model={"model": wrapper, "hub": "custom"},
        data={"data_source": str(csv_path)},
        config={
            "tests": {
                "defaults": {"min_pass_rate": 0.85},
                "robustness": {
                    "uppercase": {"min_pass_rate": 0.85},
                    "lowercase": {"min_pass_rate": 0.85},
                    "add_typo": {"min_pass_rate": 0.85},
                    "add_ocr_typo": {"min_pass_rate": 0.8},
                    "add_slangs": {"min_pass_rate": 0.85},
                    "add_contraction": {"min_pass_rate": 0.85},
                    "strip_punctuation": {"min_pass_rate": 0.85},
                    "add_abbreviation": {"min_pass_rate": 0.85},
                },
            }
        },
    )
    harness.generate(seed=RANDOM_STATE).run()
    harness.report(save_dir=str(OUTPUTS / "langtest_report"))

    results = harness.generated_results()
    failed = results[~results["pass"].astype(bool)]
    failed.to_csv(OUTPUTS / "langtest_failed.csv", index=False)
    print(f"LangTest failed cases: {len(failed)} / {len(results)}")
    if len(failed):
        print(failed.groupby("test_type").size().sort_values(ascending=False))