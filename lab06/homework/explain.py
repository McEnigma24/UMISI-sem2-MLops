"""Section 6: Captum local explanations (multiclass)."""
from __future__ import annotations

import html

import numpy as np
import torch
from captum.attr import FeatureAblation, ShapleyValueSampling

from homework.basal_model import BasalIntentClassifier
from homework.config import EXPLAIN_SAMPLE_SIZE, OUTPUTS, RANDOM_STATE


def explain_text(
    text: str,
    y_true: int,
    classifier: BasalIntentClassifier,
    intent_names: list[str],
    method_class=FeatureAblation,
    **attribute_kwargs,
) -> tuple[np.ndarray, int, float]:
    words = text.split()
    y_pred_idx = int(classifier.predict_intent_indices([text])[0])
    y_proba = classifier.predict_proba([text])[0]
    target = y_pred_idx

    def forward_func(word_mask: torch.Tensor) -> torch.Tensor:
        texts = [" ".join(w for w, keep in zip(words, row) if keep) for row in word_mask.tolist()]
        return torch.from_numpy(classifier.predict_proba(texts))

    method = method_class(forward_func)
    attributions = method.attribute(
        torch.ones(1, len(words)),
        baselines=0,
        target=target,
        perturbations_per_eval=4,
        **attribute_kwargs,
    )
    attr = attributions.squeeze(0).detach().numpy()
    return attr, y_pred_idx, float(y_proba[y_pred_idx])


def run_section6(test_clean: pd.DataFrame, intent_names: list[str], classifier: BasalIntentClassifier) -> None:
    samples = test_clean.sample(n=min(EXPLAIN_SAMPLE_SIZE, len(test_clean)), random_state=RANDOM_STATE)
    rows_html: list[str] = []

    for _, row in samples.iterrows():
        text = row["text"]
        y_true = int(row["label"])
        attr, y_pred, conf = explain_text(text, y_true, classifier, intent_names)
        words = text.split()
        pairs = sorted(zip(words, attr), key=lambda x: abs(x[1]), reverse=True)
        top = pairs[:8]
        rows_html.append(
            f"<h3>true={intent_names[y_true]}, pred={intent_names[y_pred]} (p={conf:.3f})</h3>"
            f"<p>{html.escape(text)}</p>"
            f"<pre>{html.escape(str(top))}</pre>"
        )

    if samples.shape[0] >= 3:
        text = samples.iloc[0]["text"]
        y_true = int(samples.iloc[0]["label"])
        attr, y_pred, conf = explain_text(
            text, y_true, classifier, intent_names, method_class=ShapleyValueSampling, n_samples=5
        )
        rows_html.append(
            f"<h3>Shapley — pred={intent_names[y_pred]}</h3><pre>{html.escape(str(list(zip(text.split(), attr))[:10]))}</pre>"
        )

    out = OUTPUTS / "explanations.html"
    out.write_text("<html><body>" + "\n".join(rows_html) + "</body></html>", encoding="utf-8")
    print(f"Wrote {out}")