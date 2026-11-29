from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAB_ROOT = ROOT.parent
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 0
TEST_SAMPLE_SIZE = 500
LANGTEST_SAMPLE_SIZE = 100
EXPLAIN_SAMPLE_SIZE = 5
BASAL_BATCH_SIZE = 4
EMBEDDING_MODEL = "all-MiniLM-L6-v2"

TRAIN_CLEAN = OUTPUTS / "train_clean.parquet"
TEST_CLEAN = OUTPUTS / "test_clean.parquet"
METRICS_JSON = OUTPUTS / "metrics.json"