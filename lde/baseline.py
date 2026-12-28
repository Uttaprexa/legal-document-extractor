"""Deliberately simple regex baseline.

This is the thing the LLM has to beat. It handles the common cases (a few date
formats, plain $ amounts, a handful of formal injury terms) and nothing more.
"""
import re
from datetime import datetime

MONTH_RE = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?"
DATE_PATTERNS = [
    (r"\b\d{4}-\d{2}-\d{2}\b", ["%Y-%m-%d"]),
    (r"\b\d{2}/\d{2}/\d{4}\b", ["%m/%d/%Y"]),
    (rf"\b{MONTH_RE}\s+\d{{1,2}},\s+\d{{4}}\b", ["%B %d, %Y", "%b %d, %Y", "%b. %d, %Y"]),
    (rf"\b\d{{1,2}}\s+{MONTH_RE}\s+\d{{4}}\b", ["%d %B %Y", "%d %b %Y"]),
]
AMOUNT_RE = r"\$\s?([\d,]+(?:\.\d{2})?)"
INJURY_KEYWORDS = [r"fractur\w*", r"whiplash", r"concussion", r"herniated", r"torn ACL", r"dislocat\w*", r"laceration"]


def _find_dates(text):
    found = []
    for pat, fmts in DATE_PATTERNS:
        for m in re.finditer(pat, text):
            s = m.group(0).replace("Sept", "Sep")
            for f in fmts:
                try:
                    found.append((m.start(), datetime.strptime(s, f).date().isoformat()))
                    break
                except ValueError:
                    continue
    return sorted(found)


def _amount_after(text, keywords, window=160):
    for m in re.finditer("|".join(keywords), text, flags=re.I):
        seg = text[m.end(): m.end() + window]
        a = re.search(AMOUNT_RE, seg)
        if a:
            return float(a.group(1).replace(",", ""))
    return None


def extract(text: str) -> dict:
    out = {"plaintiff": None, "defendant": None, "incident_date": None, "letter_date": None,
           "injuries": [], "medical_expenses": None, "demand_amount": None}

    # parties
    m = re.search(r"represents\s+([A-Z][a-z]+ [A-Z][a-z]+)", text) \
        or re.search(r"(?:Claimant|claim brought by)[:\s]+([A-Z][a-z]+ [A-Z][a-z]+)", text)
    if m:
        out["plaintiff"] = m.group(1)
    m = re.search(r"(?:Responsible party|Adverse party)[:\s]+([^\n]+)", text) \
        or re.search(r"From: Claims Department,\s*([^\n]+)", text) \
        or re.search(r"responsible for[^.]*?\bby\b|(?:that|insured) ([A-Z][\w ]+?,? (?:LLC|Inc\.|Corp\.))", text)
    if m and m.groups() and m.group(1):
        out["defendant"] = m.group(1).strip().rstrip(".")

    # dates: first date in the document = letter date; date after an incident cue = incident date
    dates = _find_dates(text)
    if dates:
        out["letter_date"] = dates[0][1]
    m = re.search(r"(?:occurred on|On|of|Date of loss:)\s+", text)
    for pos, iso in dates:
        ctx = text[max(0, pos - 25): pos].lower()
        if any(k in ctx for k in ("occurred on", "on ", "date of loss", "of ")) and pos != dates[0][0]:
            out["incident_date"] = iso
            break
    if out["incident_date"] is None and len(dates) > 1:
        out["incident_date"] = dates[1][1]

    # injuries
    inj = []
    for kw in INJURY_KEYWORDS:
        for m in re.finditer(kw, text, flags=re.I):
            before = text[:m.start()].split()[-1:]
            after = text[m.end():].split()[:2]
            inj.append(" ".join(before + [m.group(0)] + after))
    out["injuries"] = inj

    # amounts
    out["medical_expenses"] = _amount_after(text, [r"medical expenses", r"medical bills", r"medical specials", r"expenses of"])
    out["demand_amount"] = _amount_after(text, [r"we demand", r"demand of", r"settlement demand at", r"asking for", r"demand"])
    return out
