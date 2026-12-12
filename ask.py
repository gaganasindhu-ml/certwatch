"""One entry point: does this question need the table or the passages?"""

import json
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"
PREFIX = "Represent this sentence for searching relevant passages: "

df = pd.read_csv("certs.csv")
chunks = json.load(open("data/chunks.json"))
vectors = np.load("data/vectors.npy")
model = SentenceTransformer(MODEL_NAME)

COLS = ["supplier_id", "supplier_name", "cert_type", "expiry_date", "status"]


def is_table_question(q):
    ql = q.lower()
    words = ("expir", "valid", "lack", "without", "how many", "list all")
    return any(w in ql for w in words)


def answer_table(q):
    ql = q.lower()
    if "lack" in ql or "without" in ql:
        have = set(df[df["cert_type"] == "ISO 9001:2015"]["supplier_id"])
        everyone = set(df["supplier_id"])
        return sorted(everyone - have)
    if "expired" in ql:
        return df[df["status"] == "EXPIRED"][COLS]
    if "soon" in ql or "90" in ql or "ninety" in ql:
        return df[df["status"] == "EXPIRING SOON"][COLS]
    return df[COLS]


def search(q, k=3):
    v = model.encode([PREFIX + q], normalize_embeddings=True)[0]
    s = vectors @ v
    idx = np.argsort(s)[::-1][:k]
    return [(chunks[i], float(s[i])) for i in idx]


def ask(q):
    if is_table_question(q):
        return "TABLE", answer_table(q)
    return "VECTORS", [(c["source"], round(s, 3), c["text"][:100])
                       for c, s in search(q, 3)]


if __name__ == "__main__":
    for q in ["Which suppliers lack an ISO 9001 certificate?",
              "Which certificates are expiring soon?",
              "What did the audit say about calibration stickers?",
              "Which supplier still uses hexavalent chromium?",
              "What was the audit score for Deccan Wire & Cable?"]:
        route, result = ask(q)
        print(f"\n[{route}] {q}")
        print(result)