"""Measure retrieval: does the correct document reach the top 5?"""

import csv
from collections import defaultdict
from retrieval import dense_search, hybrid_search
from query import answer_table, table_ids


SEARCH = hybrid_search      

rows = list(csv.DictReader(open("eval_questions_20.csv")))
hits, scored = 0, 0
stat = defaultdict(lambda: [0, 0])

for r in rows:
    if r["question_type"] == "negative":
        c, s = dense_search(r["question"], 1)[0]
        print(f'{r["qid"]}  NEGATIVE  top_score={s:.3f}  {c["source"]}')
        continue

    scored += 1
    if r["question_type"] == "metadata":
        got = set(table_ids(answer_table(r["question"])))
        want = set(r["gold_ids"].split(";"))
        ok = got == want
    else:
        docs = [c["source"] for c, _ in SEARCH(r["question"], 5)]
        ok = r["source_file"] in docs

    hits += ok

    stat[r["question_type"]][1] += 1
    stat[r["question_type"]][0] += ok

    print(f'{r["qid"]}  {"HIT " if ok else "MISS"}  {r["question"][:55]}')

print(f"\nrecall@5: {hits}/{scored} = {hits / scored:.1%}\n")
for t, (h, n) in stat.items():
    print(f"{t:16} {h}/{n} = {h / n:.0%}")
