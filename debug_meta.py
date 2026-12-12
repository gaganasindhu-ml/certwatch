import csv
from query import answer_table, table_ids

rows = list(csv.DictReader(open("eval_questions_20.csv")))
for r in rows:
    if r ["question_type"] == "metadata":
        got = set(table_ids(answer_table(r["question"])))
        want = set(r["gold_ids"].split(";"))
        print(f'{r["qid"]}  {"OK  " if got == want else "DIFF"}')
        if got != want:
          print("   got :", sorted(got))
          print("   want:", sorted(want))