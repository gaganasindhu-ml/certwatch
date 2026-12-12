"""Every search path: dense, keyword, and fused."""

import json
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


MODEL_NAME = "BAAI/bge-small-en-v1.5"
PREFIX = "Represent this sentence for searching relevant passages: "

CHUNKS = json.load(open("data/chunks.json"))
VECTORS = np.load("data/vectors.npy")
MODEL = SentenceTransformer(MODEL_NAME)
BM25 = BM25Okapi([c["text"].lower().split() for c in CHUNKS])

def dense_search(q, k=5):
    v = MODEL.encode([PREFIX + q], normalize_embeddings=True)[0]
    s = VECTORS @ v
    return [(CHUNKS[i], float(s[i])) for i in np.argsort(s)[::-1][:k]]

def keyword_search(q, k=5):
    s = BM25.get_scores(q.lower().split())
    return [(CHUNKS[i], float(s[i])) for i in np.argsort(s)[::-1][:k]]

def hybrid_search(q, k=5, pool=20):
    fused = {}
    for results in (dense_search(q, pool), keyword_search(q, pool)):
        for rank, (c, score) in enumerate(results):
            fused[c["id"]] = fused.get(c['id'], 0.0) + 1.0 / (60 + rank)
    by_id = {c["id"]: c for c in CHUNKS}
    order = sorted(fused, key=fused.get, reverse=True)[:k]
    return [(by_id[i], fused[i]) for i in order]