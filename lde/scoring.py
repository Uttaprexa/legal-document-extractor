"""Field-level scoring against gold labels + automatic failure typing."""
import re
from datetime import date

from .injuries import classify

TITLES = {"mr", "ms", "mrs", "dr"}
SUFFIXES = {"llc", "inc", "corp", "co", "ltd"}


def norm_name(s):
    if not s:
        return frozenset()
    s = re.sub(r"[^\w\s]", " ", s.lower())
    return frozenset(t for t in s.split() if t not in TITLES and t not in SUFFIXES)


def names_match(pred, gold):
    return bool(pred) and norm_name(pred) == norm_name(gold)


def parse_amount(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).lower().replace("$", "").replace(",", "").strip()
    m = re.match(r"^([\d.]+)\s*(k|thousand)?$", s)
    if not m:
        return None
    x = float(m.group(1))
    return x * 1000 if m.group(2) else x


def amounts_match(pred, gold):
    p = parse_amount(pred)
    return p is not None and abs(p - float(gold)) < 1.0


def dates_match(pred, gold):
    if not pred:
        return False
    try:
        return date.fromisoformat(str(pred)) == date.fromisoformat(gold)
    except ValueError:
        return False


def injury_scores(pred_list, gold_ids):
    pred = set()
    for s in pred_list or []:
        pred |= classify(s)
    g = set(gold_ids)
    tp = len(pred & g)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(g) if g else 1.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return dict(precision=p, recall=r, f1=f1, missed=sorted(g - pred), extra=sorted(pred - g), exact=pred == g)


def classify_failure(field, pred, gold_rec):
    """Return a human-readable failure type for a wrong/missing prediction."""
    gold = gold_rec["gold"]
    meta = gold_rec["meta"]
    if field in ("incident_date", "letter_date"):
        style = meta[f"{field}_style"]
        other = "letter_date" if field == "incident_date" else "incident_date"
        if not pred:
            return f"date not found (format: {style})"
        if str(pred) == gold[other]:
            return "incident/letter date swapped"
        return f"wrong date (format: {style})"
    if field in ("medical_expenses", "demand_amount"):
        style = meta["medical_amount_style" if field == "medical_expenses" else "demand_amount_style"]
        if parse_amount(pred) is None:
            return f"amount not found (format: {style})"
        other = "demand_amount" if field == "medical_expenses" else "medical_expenses"
        if amounts_match(float(parse_amount(pred)) * 1000, gold[field]):
            return f"amount mis-scaled, K/thousand notation (format: {style})"
        if amounts_match(pred, gold[other]):
            return "medical/demand amount swapped"
        return f"wrong amount selected, distractor figure (format: {style})"
    if field in ("plaintiff", "defendant"):
        if not pred:
            return "party not found"
        return "party name partial or wrong"
    return "other"


def score_doc(pred, gold_rec):
    g = gold_rec["gold"]
    res = {
        "plaintiff": names_match(pred.get("plaintiff"), g["plaintiff"]),
        "defendant": names_match(pred.get("defendant"), g["defendant"]),
        "incident_date": dates_match(pred.get("incident_date"), g["incident_date"]),
        "letter_date": dates_match(pred.get("letter_date"), g["letter_date"]),
        "medical_expenses": amounts_match(pred.get("medical_expenses"), g["medical_expenses"]),
        "demand_amount": amounts_match(pred.get("demand_amount"), g["demand_amount"]),
    }
    inj = injury_scores(pred.get("injuries"), g["injuries"])
    return res, inj
