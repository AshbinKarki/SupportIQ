"""Measure a CPU baseline on the original held-out test split, without training overlap."""
import json
import re
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pyarrow.parquet as pq
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[1]


def normalize(text):
    text = re.sub(r"[\w.+-]+@[\w.-]+", " EMAIL ", text)
    text = re.sub(r"https?://\S+", " URL ", text)
    text = re.sub(r"\d+", " NUMBER ", text)
    return " ".join(re.findall(r"\w+", text.casefold()))


def load_split():
    source = ROOT / "data/raw/tasksource"
    train = pq.read_table(source / "train.parquet")
    test = pq.read_table(source / "test.parquet")
    labels = json.loads(train.schema.metadata[b"huggingface"])["info"]["features"]["label"]["names"]
    train_text = np.array([normalize(t) for t in train["text"].to_pylist()])
    test_text = [normalize(t) for t in test["text"].to_pylist()]
    # Audit near duplicates without fitting predictive features on test data.
    audit = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), binary=True, use_idf=False)
    matrix = audit.fit_transform(train_text)
    similarity = matrix @ audit.transform(test_text).T
    keep = similarity.max(axis=1).toarray().ravel() < 0.90
    return train, test, labels, train_text, test_text, keep


def main():
    train, test, labels, train_text, test_text, keep = load_split()
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                          LogisticRegression(class_weight="balanced", max_iter=500, random_state=42))
    start = perf_counter()
    model.fit(train_text[keep], np.array(train["label"].to_pylist())[keep])
    fit_seconds = perf_counter() - start
    start = perf_counter()
    pred = model.predict(test_text)
    elapsed = perf_counter() - start
    actual = test["label"].to_pylist()
    folder = ROOT / "artifacts"
    model_path = folder / "models" / "baseline.joblib"
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path, compress=3)
    report = {"dataset": "tasksource/it-support-tickets", "original_train": len(train),
              "train_rows_retained": int(keep.sum()), "unchanged_test_rows": len(test),
              "training_seconds": fit_seconds, "batch_ms_per_ticket": elapsed * 1000 / len(test),
              "compressed_model_bytes": model_path.stat().st_size, "labels": labels,
              "metrics": classification_report(actual, pred, labels=list(range(len(labels))),
                          target_names=labels, output_dict=True, zero_division=0),
              "confusion_matrix": confusion_matrix(actual, pred, labels=list(range(len(labels)))).tolist()}
    (folder / "baseline.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Retained training rows:", keep.sum(), "Test rows:", len(test))
    print("Macro F1:", report["metrics"]["macro avg"]["f1-score"])


if __name__ == "__main__":
    main()
