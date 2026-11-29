# Lab 06 homework report — Banking77

## Section 1 — Data

- Train: 10 003 queries; test: 3 080; labels 0–76; no nulls, no exact duplicate texts.
- Plots: `outputs/class_distribution.png`, `outputs/text_length_hist.png`.
- Classes are imbalanced (long tail of rare intents).

## Section 2 — CleanLab

| Step | Train | Test |
|------|-------|------|
| Near-duplicates removed | 181 | 36 |
| Labels corrected | 150 | 47 |
| Outliers dropped (top decile of flagged) | 13 | 3 |

- LR + MiniLM 5-fold CV macro-F1 on raw train: **0.923**.
- **Paper comparison:** Cedar et al. (ACL 2022 Insights) report widespread label noise on Banking77; our CleanLab pass flags ~1.5% train rows for label issues, consistent with “non-trivial but not majority” noise. Severity: worth fixing for training/eval hygiene, especially duplicates and high-confidence mislabels.
- Details: `outputs/cleaning_summary.json`, issue CSVs in `outputs/`.

## Section 3–4 — Basal zero-shot (500 test queries)

| Metric | Value |
|--------|-------|
| Accuracy | 0.716 |
| Macro F1 | **0.697** |
| Macro precision / recall | 0.774 / 0.716 |
| MCC | 0.714 |
| AUROC (ovo) | 0.967 |
| ECE (calibrated / raw) | 0.131 / 0.082 |

- Fine-tuned BERT/DistilBERT on Banking77 typically reaches ~93–94% macro-F1; zero-shot basal at ~70% F1 is **far below** SOTA but usable as a baseline without training.
- **Per-class spread:** several classes have F1 = 0 (e.g. `fiat currency support`, `order physical card`); many rare/similar intents collapse. Best classes reach F1 = 1.0 on this sample (`card linking`, `verify top up`, …).
- Calibration: multiclass ECE ~0.13 after temperature scaling — moderate mismatch between confidence and accuracy on 77-way choice.
- Artifacts: `outputs/metrics.json`, `outputs/f1_per_class.png`, `outputs/calibration_multiclass.png`.

## Section 5 — LangTest (100 queries)

- Tests: `uppercase`, `lowercase`, `add_typo`, `add_ocr_typo`, `add_slangs`, `add_contraction`, `strip_punctuation`, `add_abbreviation`.
- Most failures: `add_abbreviation`, `add_typo`, `add_ocr_typo`, `uppercase` (see `outputs/langtest_failed.csv`).
- Short banking queries are sensitive to typos/OCR and informal spellings; case changes matter slightly more than in the lab’s hotel reviews.
- No antonym-swap test (not a valid invariance for intent classification).

## Section 6 — Captum

- Multiclass `explain_text` attributes tokens for the **predicted** intent (`outputs/explanations.html`).
- Salient words usually match transaction verbs/nouns in the query (card, transfer, top up, …); Shapley is smoother than word ablation when words co-occur.
- Long 77-option prompts mean attributions still mix query signal with prompt context — interpret locally, not globally.

## Run

```bash
cd lab06
uv sync
./run_homework.sh --steps data,clean,eval,behavioral,explain
./run_homework.sh zip   # code only, no outputs
```