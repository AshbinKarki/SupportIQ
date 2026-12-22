"""Triage suggestions from the locally trained baseline; not an authorization input."""
import json
from functools import lru_cache
from pathlib import Path

import joblib

from ml.train_baseline import normalize

ROOT = Path(__file__).resolve().parent / "artifacts"


@lru_cache(maxsize=1)
def load_baseline():
    path = ROOT / "models" / "baseline.joblib"
    if not path.is_file():
        return None
    return joblib.load(path), json.loads((ROOT / "baseline.json").read_text())["labels"]


def category(subject):
    baseline = load_baseline()
    if not baseline:
        return "Unclassified"
    model, labels = baseline
    return labels[int(model.predict([normalize(subject)])[0])]


IMPACT_PRIORITY = {"single user": "Normal", "team blocked": "High", "company blocked": "Critical"}
