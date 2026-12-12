# certwatch

Ask questions across supplier certificates, audit reports and ESG disclosures — and get an answer with the document it came from.

Built to answer the questions a compliance team actually asks:

- Which tier-1 suppliers currently lack a valid ISO 9001 certificate?
- Which certificates expire in the next 90 days?
- What did the audit say about calibration records at a specific supplier?

---

## The problem

A manufacturer sits on hundreds of supplier certificates, audit reports and ESG disclosures, scattered across emails and supplier portals. Answering "which suppliers have an expired certificate" means opening files one at a time, and the answer is out of date the moment someone signs a new one.

Two different questions get asked, and they need two different systems:

1. **Counting and filtering** — "which suppliers", "how many", "which expire soon". These have exact answers and must be exact.
2. **Finding a passage** — "what did the audit say about X". These are fuzzy by nature and need search.

Most RAG demos only build the second and then try to answer the first with it. That produces confident, wrong answers, which is the worst possible failure in a compliance context.

---

## Architecture

```
explore.py   what is inside the PDFs (page counts, text layers, layout)
chunk.py     PDFs -> chunks with metadata (doc_id, supplier_id, page, section)
index.py     chunks -> vectors, cached to disk
retrieval.py dense search, BM25 keyword search, reciprocal rank fusion
query.py     filters over certs.csv (the structured path)
ask.py       router: does this question need the table or the passages?
evaluate.py  measures retrieval against a hand-written gold set
generate.py  writes the answer and attaches the sources it used
debug_one.py is the answer in the index, and where did the right chunk rank?
```

Two paths, one entry point:

```
question
   |
   +-- router ---> structured path (pandas over certs.csv) --> exact rows
   |
   +-------------> retrieval path (dense + BM25, fused)     --> top-k chunks
                                                               |
                                                               v
                                                    generator + attached citations
```

The router sends counting questions to the table and passage questions to the search. Anything the table cannot express falls back to search rather than returning a wrong answer.

---

## Chunking

Four document types, two strategies, chosen after inspecting the documents rather than guessing:

| Document type | Structure | Strategy |
|---|---|---|
| Certificate | one record, label/value pairs, ~2000 chars | one chunk per document |
| Audit report | numbered sections + findings table, 2 pages | split on numbered headings |
| ESG disclosure | numbered sections, prose | same section splitter |
| Code of conduct | numbered clauses | same section splitter |

Result: 160 chunks from 40 documents, average 483 characters.

Three findings from building this:

- **Document ids must be the filename, not the supplier id.** A supplier has several documents, so a supplier id as primary key produced 61 duplicate chunk ids and made retrieval results untraceable.
- **Sections cross page boundaries.** A heading at the bottom of page 1 with its body on page 2 produced orphaned chunks with no section name. Fixed by carrying the heading forward across pages.
- **Table headers are noise.** Every audit's findings table begins with the same six words, which dominated the embeddings and pulled near-identical chunks to the top for unrelated questions.

---

## Evaluation

Twenty questions with hand-written gold answers, written before any retrieval code, split by what they actually test:

- 8 metadata questions (counting/filtering)
- 8 passage questions (semantic retrieval)
- 2 questions whose answer lives in a scanned PDF
- 2 negative questions that must be refused

Three metrics:

- **Vector path:** did the expected document appear in the top 5? (recall@5)
- **Structured path:** did the returned supplier ids exactly match the expected set?
- **Generation:** how many questions got an answer, and how many negatives were refused?

Exact set matching matters. A filter that returns `{SUP-005, SUP-011}` when only `{SUP-005}` is correct is wrong, and a looser "did it return something" check would have hidden that bug.

### Retrieval results

| Question type | dense only | + BM25 hybrid | + structured path |
|---|---|---|---|
| metadata (filter/count) | 0/8 (0%) | 1/8 (12%) | 4/8 (50%) |
| passage (semantic) | 6/7 (86%) | 8/8 (100%) | 8/8 (100%) |
| scanned documents | 0/2 (0%) | 0/2 (0%) | 0/2 (0%) |
| overall | 6/18 (33%) | 9/18 (50%) | 12/18 (67%) |

Every step had a named cause:

- **Hybrid retrieval** fixed rare exact phrases. Dense embeddings blur "calibration stickers" into general meaning; BM25 weights it by rarity and finds it. Passage recall went 86% → 100%.
- **The structured path** fixed counting questions. Similarity search cannot count across eighteen documents; a filter can.
- **The remaining gaps** are two: three audit reports are image-only scans with no text layer, so nothing from them is indexed; and the router has no intent for date ranges, issuers or "earliest", so four metadata questions are still unanswerable.

---

## Generation

| | local qwen2.5:3b | Groq gpt-oss-120b |
|---|---|---|
| answered | 6/18 | 10/18 |
| over-refused | 12/18 | 8/18 |
| refused negatives | 2/2 | 2/2 |

Of the 8 remaining refusals: 3 are router gaps (no intent for date ranges, issuers or "earliest"), 2 are the scanned documents, and 3 are the model declining despite the correct chunk being present.

Citations are attached programmatically from the retrieved chunks, never generated by the model, so a citation cannot be hallucinated or omitted.

---

## Rejected approaches

**Dense-score threshold for refusal.** Top-1 cosine scores across the 20-question set ranged 0.157–0.285 for answerable questions, while the two deliberately unanswerable questions scored 0.190 and 0.191 — inside that range. No cut-off separates them, and a threshold of 0.19 would reject a question that hybrid retrieval answers correctly. Refusal is therefore delegated to the generator via prompt instruction.

---

## What is deliberately not built

- **No vector database.** 160 chunks is a single matrix multiply — milliseconds. Brute force was measured, not assumed, and a database would add a server, a schema and a new class of failure for no gain at this size. It becomes worth it in the tens of thousands of chunks.
- **No LLM field extraction.** Certificate expiry dates are hand-labelled in `certs.csv`, which is the ground truth. The extractor, when built, will be measured against those labels rather than trusted.
- **No reranker yet.** It would improve ranking, not coverage — the scanned documents need OCR, which is a separate problem.
- **No UI.** The pipeline is the point.

---

## Known limitations

- Three scanned PDFs are not indexed at all. Documented, not hidden.
- The router is rules over four intents. It covers half the metadata questions; the rest need date-range and issuer filters, or a model that emits a structured filter.
- Certificate chunks (~2000 characters) sit at the edge of the 512-token window. Expiry metadata survives because the template puts it in the first 20% of the text; the boilerplate tail is not searchable. Verified with a question whose answer lives in that tail.
- Single-document questions only. Cross-document comparison is not implemented.

---

## Data

40 synthetic PDFs for a fictional manufacturer and twelve fictional suppliers: 18 certificates, 12 audit reports, 6 ESG disclosures, 4 codes of conduct. Every page carries a synthetic-data footer. Not real certificates.

Ground truth lives in three CSVs: `suppliers.csv`, `certs.csv`, `audits.csv`. The eval set is `eval_questions_20.csv`.

Deliberate traps in the corpus: three image-only scans, seven expired certificates, three expiring within ninety days, one supplier with no ISO 9001 at all, and near-identical boilerplate across all eighteen certificates.

---

## Running it

```
python chunk.py            # PDFs -> data/chunks.json
python index.py            # chunks -> data/vectors.npy
python ask.py              # interactive: routes and answers
python evaluate.py         # recall@5 by question type
python generate.py --check # answers and refusals across the eval set
python debug_one.py Q11    # is the answer in the index, and where did it rank?
```

Requires Python 3.12 and `pymupdf`, `sentence-transformers`, `rank_bm25`, `pandas`, `requests`.

Embeddings: `BAAI/bge-small-en-v1.5` — 384 dimensions, 512-token window, query instruction prefix.
Generation: any OpenAI-compatible endpoint; measured with local `qwen2.5:3b` and Groq `openai/gpt-oss-120b`. The model is a single constant in `generate.py`, and the API key is read from `GROQ_API_KEY`.
