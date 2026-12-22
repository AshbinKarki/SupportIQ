"""Fine-tune a two-layer pretrained BERT on the unchanged baseline split (CPU only)."""
import json
from time import perf_counter

import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix
from transformers import BertForSequenceClassification, BertTokenizer

from ml.train_baseline import ROOT, load_split


def main():
    torch.manual_seed(42)
    torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    train, test, labels, train_text, test_text, keep = load_split()
    folder = ROOT / "artifacts/models/bert-tiny"
    tokenizer = BertTokenizer.from_pretrained(folder, local_files_only=True)
    model = BertForSequenceClassification.from_pretrained(folder, num_labels=len(labels),
                                                         local_files_only=True)
    def encode(texts):
        return tokenizer(list(texts), padding="max_length", truncation=True, max_length=80,
                         return_tensors="pt")

    examples = encode(train_text[keep])
    targets = torch.tensor(np.asarray(train["label"])[keep], dtype=torch.long)
    counts = torch.bincount(targets, minlength=len(labels))
    weights = torch.sqrt(len(targets) / counts.clamp(min=1))
    loss_fn = torch.nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.AdamW(model.parameters(), lr=8e-5)
    model.train()
    start = perf_counter()
    for epoch in range(4):
        for batch in torch.randperm(len(targets)).split(16):
            optimizer.zero_grad(set_to_none=True)
            logits = model(**{key: tensor[batch] for key, tensor in examples.items()}).logits
            loss_fn(logits, targets[batch]).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1)
            optimizer.step()
        print(f"Completed epoch {epoch + 1}/4", flush=True)
    fit_time = perf_counter() - start
    model.eval()
    start = perf_counter()
    predictions = []
    with torch.inference_mode():
        for i in range(0, len(test_text), 16):
            predictions.extend(model(**encode(test_text[i:i+16])).logits.argmax(dim=1).tolist())
    elapsed = perf_counter() - start
    output = ROOT / "artifacts/models/ticket-bert"
    model.save_pretrained(output)
    tokenizer.save_pretrained(output)
    actual = test["label"].to_pylist()
    indices = list(range(len(labels)))
    report = {"model": "google/bert_uncased_L-2_H-128_A-2", "epochs": 4, "cpu_threads": 2,
              "seed": 42, "original_train": len(train), "train_rows_retained": int(keep.sum()),
              "unchanged_test_rows": len(test), "labels": labels, "training_seconds": fit_time,
              "model_bytes": sum(f.stat().st_size for f in output.glob("*.safetensors")),
              "batch_ms_per_ticket": elapsed * 1000 / len(test),
              "metrics": classification_report(actual, predictions, labels=indices, target_names=labels,
                                                output_dict=True, zero_division=0),
              "confusion_matrix": confusion_matrix(actual, predictions, labels=indices).tolist()}
    (ROOT / "artifacts/bert.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("Macro F1:", report["metrics"]["macro avg"]["f1-score"])


if __name__ == "__main__":
    main()
