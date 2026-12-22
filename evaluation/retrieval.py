"""Run locally: python -m evaluation.retrieval (requires the two local models)."""
import json
import math
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import mean
from time import perf_counter

from knowledge import ROOT, ingest, search
from semantic import MODEL_FOLDER, Reranker, SemanticIndex


def main():
    cases = json.loads(Path(__file__).with_name("retrieval_cases.json").read_text(encoding="utf-8-sig"))
    index = SemanticIndex(os.environ["SUPPORTIQ_EMBED_MODEL"], Reranker(MODEL_FOLDER))
    with closing(sqlite3.connect(":memory:")) as db:
        ingest(db, ROOT)
        index.sync(db)
        report = {"fixture": "synthetic retrieval probe, single relevant document; not production traffic",
                  "model": index.model, "embedding_digest": index.digest, "modes": {}}
        for mode in ("lexical", "dense", "hybrid", "rerank"):
            results = []
            for label, questions in cases.items():
                for q in questions:
                    start = perf_counter()
                    hits = search(db, q) if mode == "lexical" else index.query(db, q, mode)
                    elapsed = perf_counter() - start
                    refs = [ref.split("@v")[0] for _, ref, _ in hits]
                    target = label + ".md"
                    rank = refs.index(target) + 1 if target in refs else 0
                    results.append({"query": q, "target": label, "documents": refs,
                                    "rank": rank, "ms": round(elapsed * 1000, 3)})
            ranks = [r["rank"] for r in results if r["target"]]
            report["modes"][mode] = {
                "recall_at_5": mean(bool(r) for r in ranks),
                "precision_at_5": mean(bool(r) / 5 for r in ranks),
                "mrr": mean(1 / r if r else 0 for r in ranks),
                "ndcg_at_5": mean(1 / math.log2(1 + r) if r else 0 for r in ranks),
                "irrelevant_query_abstention": mean(not r["documents"] for r in results if not r["target"]),
                "mean_query_ms": mean(r["ms"] for r in results), "cases": results}
            print(mode, "Recall@5:", report["modes"][mode]["recall_at_5"], flush=True)
    dest = ROOT.parents[1] / "artifacts/retrieval.json"
    dest.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
