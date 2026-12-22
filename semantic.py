"""Exact cosine search for the small demo corpus; optional local ONNX reranking."""
import os
import re
from pathlib import Path

import httpx
import numpy as np

from knowledge import search


class Reranker:
    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        tokenizer.enable_padding()
        tokenizer.enable_truncation(max_length=384)
        self.tokenizer = tokenizer
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(folder / "model_quint8_avx2.onnx"),
                                            options, providers=["CPUExecutionProvider"])

    def score(self, question, passages):
        pairs = self.tokenizer.encode_batch([(question, p) for p in passages])
        keys = {"input_ids": "ids", "attention_mask": "attention_mask", "token_type_ids": "type_ids"}
        inputs = {node.name: np.array([getattr(p, keys[node.name]) for p in pairs], dtype=np.int64)
                  for node in self.session.get_inputs()}
        return self.session.run(None, inputs)[0].ravel()


def chunks(text):
    words = list(re.finditer(r"\S+", text))
    for start in range(0, len(words), 140):
        end = min(start + 160, len(words))
        yield text[words[start].start():words[end - 1].end()]
        if end == len(words):
            break


class SemanticIndex:
    def __init__(self, model, reranker=None):
        self.model = model
        self.base = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.reranker = reranker

    def embed(self, texts):
        response = httpx.post(self.base + "/api/embed", json={"model": self.model, "input": texts,
                              "truncate": False}, timeout=30)
        response.raise_for_status()
        matrix = np.asarray(response.json()["embeddings"], dtype=np.float32)
        if matrix.ndim != 2 or len(matrix) != len(texts) or not np.isfinite(matrix).all():
            raise ValueError("Invalid embedding response")
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        if not np.all(norms > 0):
            raise ValueError("Empty embedding")
        return matrix / norms

    def sync(self, db):
        response = httpx.get(self.base + "/api/tags", timeout=10)
        response.raise_for_status()
        tags = response.json()["models"]
        self.digest = next((m["digest"] for m in tags if m["name"] in {self.model, self.model + ":latest"}), "")
        if not self.digest:
            raise ValueError("Configured embedding model is not installed locally")
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS vectors(
                digest TEXT, path TEXT, version INTEGER, n INTEGER, passage TEXT NOT NULL, vector BLOB NOT NULL,
                PRIMARY KEY(digest,path,version,n))""")
            rows = db.execute("""SELECT path,version,body FROM current_index c WHERE NOT EXISTS
                (SELECT 1 FROM vectors v WHERE v.digest=? AND v.path=c.path AND v.version=c.version)""",
                              (self.digest,)).fetchall()
            for path, version, body in rows:
                passages = list(chunks(body))
                for start in range(0, len(passages), 16):
                    batch = passages[start:start + 16]
                    vectors = self.embed(["search_document: " + part for part in batch])
                    db.executemany("INSERT OR IGNORE INTO vectors VALUES(?,?,?,?,?,?)",
                                   [(self.digest, path, version, start + i, p, v.tobytes())
                                    for i, (p, v) in enumerate(zip(batch, vectors, strict=True))])

    def query(self, db, question, mode, document=None):
        if mode not in {"dense", "hybrid", "rerank"}:
            raise ValueError("Unknown retrieval mode")
        query = self.embed(["search_query: " + question])[0]
        best = {}
        for path, version, n, passage, blob in db.execute("""SELECT v.path,v.version,v.n,v.passage,v.vector
                FROM vectors v JOIN current_index c ON c.path=v.path AND c.version=v.version
                WHERE v.digest=? AND (? IS NULL OR v.path=?) ORDER BY v.path,v.n""",
                (self.digest, document, document)):
            doc = f"{path}@v{version}"
            cosine = float(query @ np.frombuffer(blob, dtype=np.float32))
            if doc not in best or cosine > best[doc][0]:
                best[doc] = (cosine, f"{doc}#chunk-{n+1}", passage)
        dense = sorted(best, key=lambda d: -best[d][0])
        candidates = [d for d in dense if best[d][0] >= 0.55][:10]
        if mode != "dense":
            lexical = [ref for _, ref, _ in search(db, question, document) if ref in best]
            scores = {}
            for ranking in (lexical, candidates):
                for rank, doc in enumerate(ranking, 1):
                    scores[doc] = scores.get(doc, 0) + 1 / (60 + rank)
            candidates = sorted(scores, key=lambda d: -scores[d])[:10]
        if mode == "rerank" and candidates:
            scores = self.reranker.score(question, [best[d][2] for d in candidates])
            candidates = [d for score, d in sorted(zip(scores, candidates), reverse=True) if score > 0]
        return [best[d] for d in candidates[:5]]


MODEL_FOLDER = Path(__file__).resolve().parent / "artifacts/models/reranker"
