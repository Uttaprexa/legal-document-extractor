"""Score predictions against gold labels and write a report + failure list.

  python -m lde.evaluate baseline
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from .scoring import classify_failure, score_doc

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["plaintiff", "defendant", "incident_date", "letter_date", "medical_expenses", "demand_amount"]
GROUPS = {"parties": ["plaintiff", "defendant"], "dates": ["incident_date", "letter_date"],
          "amounts": ["medical_expenses", "demand_amount"]}


def evaluate(preds, gold):
    n = len(gold)
    correct = Counter()
    inj_f1, inj_rec, inj_prec, inj_exact = [], [], [], 0
    failures = []
    by_style = defaultdict(lambda: [0, 0])
    for rec in gold:
        pred = preds[rec["id"]]
        res, inj = score_doc(pred, rec)
        for f in FIELDS:
            correct[f] += res[f]
            if not res[f]:
                failures.append(dict(doc_id=rec["id"], doc_type=rec["meta"]["doc_type"], field=f,
                                     gold=rec["gold"][f], predicted=pred.get(f),
                                     failure_type=classify_failure(f, pred.get(f), rec)))
        for f in ("incident_date", "letter_date"):
            s = rec["meta"][f"{f}_style"]
            by_style[s][0] += res[f]
            by_style[s][1] += 1
        inj_f1.append(inj["f1"]); inj_rec.append(inj["recall"]); inj_prec.append(inj["precision"])
        inj_exact += inj["exact"]
        if inj["missed"] or inj["extra"]:
            failures.append(dict(doc_id=rec["id"], doc_type=rec["meta"]["doc_type"], field="injuries",
                                 gold=rec["gold"]["injuries"], predicted=pred.get("injuries"),
                                 failure_type=("missed: " + ",".join(inj["missed"]) if inj["missed"] else "")
                                 + (" extra: " + ",".join(inj["extra"]) if inj["extra"] else "")))
    acc = {f: correct[f] / n for f in FIELDS}
    acc["injuries (F1)"] = sum(inj_f1) / n
    acc["injuries (recall)"] = sum(inj_rec) / n
    acc["injuries (precision)"] = sum(inj_prec) / n
    acc["injuries (exact set)"] = inj_exact / n
    groups = {g: sum(acc[f] for f in fs) / len(fs) for g, fs in GROUPS.items()}
    groups["injuries"] = acc["injuries (F1)"]
    date_style_acc = {s: v[0] / v[1] for s, v in sorted(by_style.items())}
    date_style_n = {s: v[1] for s, v in by_style.items()}
    return dict(n=n, field_accuracy=acc, group_accuracy=groups, date_accuracy_by_format=date_style_acc,
                date_format_counts=date_style_n, failures=failures)


def report(name, result):
    lines = [f"# Evaluation: {name}  ({result['n']} documents)", "", "## Field-level accuracy"]
    for f, v in result["field_accuracy"].items():
        lines.append(f"- {f}: {v:.1%}")
    lines += ["", "## Accuracy by field group"] + [f"- {g}: {v:.1%}" for g, v in result["group_accuracy"].items()]
    lines += ["", "## Date accuracy by date format (both date fields)"]
    for s, v in result["date_accuracy_by_format"].items():
        lines.append(f"- {s}: {v:.0%} (n={result['date_format_counts'][s]})")
    ft = Counter(f["failure_type"].split(" (format")[0] for f in result["failures"])
    lines += ["", "## Failure types (count)"] + [f"- {k}: {c}" for k, c in ft.most_common()]
    return "\n".join(lines)


def main(name):
    gold = json.loads((ROOT / "data" / "gold.json").read_text())
    preds = json.loads((ROOT / "results" / f"preds_{name}.json").read_text())
    result = evaluate(preds, gold)
    md = report(name, result)
    (ROOT / "results" / f"report_{name}.md").write_text(md)
    pd.DataFrame(result["failures"]).to_csv(ROOT / "results" / f"failures_{name}.csv", index=False)
    (ROOT / "results" / f"metrics_{name}.json").write_text(json.dumps(
        {k: v for k, v in result.items() if k != "failures"}, indent=2))
    print(md)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "baseline")
