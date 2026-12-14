"""Embed chunks and cache vectors to disk."""

import json
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"

chunks = json.load(open("data/chunks.json"))
texts = [c['text'] for c in chunks]

model = SentenceTransformer(MODEL_NAME)
print("max_seq_length:", model.max_seq_length)

vectors = model.encode(texts, batch_size=32, show_progress_bar=True,
                       normalize_embeddings=True)

assert len(vectors) == len(chunks), f"{len(vectors)} vectors vs {len(chunks)} chunks"
np.save("data/vectors.npy", vectors)
print("shape:", vectors.shape, "dims:", vectors.shape[1])
