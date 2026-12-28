"""Generate 30 synthetic legal documents with ground-truth labels.

Real case files are confidential, so documents are synthetic. Ground truth is
known by construction. The documents deliberately contain the things that make
extraction hard: mixed date formats, several dollar amounts (policy limits,
offers, fees), spelled-out amounts, injury synonyms, name variants, and
documents where the letter date is not at the top.

Run:  python -m lde.generate
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

from .injuries import INJURIES

DATA = Path(__file__).resolve().parent.parent / "data"

FIRST = ["Maria", "James", "Priya", "Daniel", "Aisha", "Robert", "Linh", "Carlos", "Emily", "Marcus",
         "Sofia", "Thomas", "Grace", "Omar", "Hannah"]
LAST = ["Alvarez", "Whitfield", "Raman", "Okafor", "Nguyen", "Brennan", "Castillo", "Hargrove",
        "Lindqvist", "Mbeki", "Delgado", "Foster", "Kowalski", "Abernathy", "Tran"]
COMPANIES = ["Brightway Logistics", "Harborview Grocers", "Summit Ridge Properties", "Keystone Freight",
             "Maple Court Apartments", "Redline Delivery Services", "Cobalt Retail Group",
             "Northgate Transit", "Evergreen Home Supply", "Pinnacle Rentals"]
SUFFIXES = ["LLC", "Inc.", "Corp.", "LLC", "Inc."]
FIRMS = ["Harlan & Pierce LLP", "Okonkwo Law Group", "Brandt Whitaker, P.C.", "Even & Associates"]
LOCATIONS = ["the intersection of Main Street and 5th Avenue", "the parking lot at 410 Commerce Drive",
             "a stairwell at 88 Lakeshore Road", "Route 9 near mile marker 14",
             "the loading dock at 2200 Industrial Parkway"]
EVENTS = ["rear-end collision", "slip and fall", "multi-vehicle collision", "fall on an unmaintained walkway"]

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]

DATE_STYLES = ["long", "us_numeric", "day_first", "iso", "abbr_ord", "short_year", "legal"]
DATE_WEIGHTS = [30, 20, 10, 10, 10, 10, 10]


def ordinal(n):
    if 10 <= n % 100 <= 20:
        s = "th"
    else:
        s = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{s}"


def fmt_date(d: date, style: str) -> str:
    m = MONTHS[d.month - 1]
    return {
        "long": f"{m} {d.day}, {d.year}",
        "us_numeric": f"{d.month:02d}/{d.day:02d}/{d.year}",
        "day_first": f"{d.day} {m} {d.year}",
        "iso": d.isoformat(),
        "abbr_ord": f"{m[:3]}. {ordinal(d.day)}, {d.year}",
        "short_year": f"{d.month}/{d.day}/{str(d.year)[2:]}",
        "legal": f"the {ordinal(d.day)} day of {m}, {d.year}",
    }[style]


AMOUNT_STYLES = ["commas_cents", "commas", "words", "k", "approx"]
AMOUNT_WEIGHTS = [30, 35, 10, 10, 15]
WORDS = {5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten", 12: "twelve", 15: "fifteen",
         20: "twenty", 25: "twenty-five", 30: "thirty", 40: "forty", 45: "forty-five", 50: "fifty",
         60: "sixty", 75: "seventy-five", 80: "eighty", 90: "ninety", 100: "one hundred",
         120: "one hundred twenty", 150: "one hundred fifty", 200: "two hundred", 250: "two hundred fifty"}


def fmt_amount(a: int, style: str) -> str:
    round_k = a % 1000 == 0 and (a // 1000) in WORDS
    if style == "words" and round_k:
        return f"{WORDS[a // 1000]} thousand dollars (${a:,})"
    if style == "k" and round_k:
        return f"${a // 1000}K"
    if style == "approx":
        return f"approximately ${a:,}"
    if style == "commas_cents":
        return f"${a:,}.00" if a % 50 else f"${a:,}.00"
    return f"${a:,}"


def choose_amount_style(rng, a):
    style = rng.choices(AMOUNT_STYLES, AMOUNT_WEIGHTS)[0]
    if style in ("words", "k") and not (a % 1000 == 0 and (a // 1000) in WORDS):
        style = "commas"
    return style


def injuries_text(rng, ids):
    phrases = [rng.choice(INJURIES[i]["phrases"]) for i in ids]
    if len(phrases) == 1:
        return phrases[0]
    return ", ".join(phrases[:-1]) + " and " + phrases[-1]


def make_case(rng, idx):
    first, last = rng.choice(FIRST), rng.choice(LAST)
    plaintiff = f"{first} {last}"
    company = rng.choice(COMPANIES)
    suffix = rng.choice(SUFFIXES)
    defendant = f"{company} {suffix}"
    defendant_text = f"{company}, {suffix}" if rng.random() < 0.4 else defendant
    incident = date(2023, 1, 1) + timedelta(days=rng.randint(0, 700))
    letter = incident + timedelta(days=rng.randint(60, 400))
    inj_ids = rng.sample(list(INJURIES), rng.choice([1, 1, 2, 2, 3]))
    med = rng.choice([rng.randrange(8000, 90000, 50), rng.choice([15, 20, 25, 30, 40, 45, 50, 60, 75]) * 1000])
    demand = int(round(med * rng.uniform(2.5, 5.0), -3))
    if (demand // 1000) not in WORDS and rng.random() < 0.5:
        demand = min(WORDS, key=lambda k: abs(k - demand // 1000)) * 1000
    policy_limit = rng.choice([50, 100, 250, 500]) * 1000
    prior_offer = int(round(med * rng.uniform(0.6, 1.1), -2))
    fees = int(round(demand * 0.33, -2))
    return dict(
        plaintiff=plaintiff, last=last, defendant=defendant, defendant_text=defendant_text,
        incident=incident, letter=letter, inj_ids=inj_ids, med=med, demand=demand,
        policy_limit=policy_limit, prior_offer=prior_offer, fees=fees,
        location=rng.choice(LOCATIONS), event=rng.choice(EVENTS), firm=rng.choice(FIRMS),
        title=rng.choice(["Ms.", "Ms."]) if first in ("Maria", "Priya", "Aisha", "Linh", "Emily", "Sofia", "Grace", "Hannah") else "Mr.",
    )


def render(rng, c, doc_type):
    ds_inc = rng.choices(DATE_STYLES, DATE_WEIGHTS)[0]
    ds_let = rng.choices(DATE_STYLES, DATE_WEIGHTS)[0]
    inc_s, let_s = fmt_date(c["incident"], ds_inc), fmt_date(c["letter"], ds_let)
    am_med = choose_amount_style(rng, c["med"])
    am_dem = choose_amount_style(rng, c["demand"])
    med_s, dem_s = fmt_amount(c["med"], am_med), fmt_amount(c["demand"], am_dem)
    inj = injuries_text(rng, c["inj_ids"])
    P, D, L, T = c["plaintiff"], c["defendant_text"], c["last"], c["title"]
    meta = dict(doc_type=doc_type, incident_date_style=ds_inc, letter_date_style=ds_let,
                medical_amount_style=am_med, demand_amount_style=am_dem)

    if doc_type == "demand_letter":
        re_line = f"Re: {L} v. {D}" if rng.random() < 0.5 else f"Re: Claim of {P}"
        text = f"""{c['firm']}
Attorneys at Law

{let_s}

{re_line}

Dear Claims Adjuster:

This firm represents {P} in connection with the {c['event']} that occurred on {inc_s} at {c['location']}. Our investigation shows that {D} was responsible for the conditions that caused the incident.

As a direct result, {T} {L} sustained {inj}. {T} {L} has undergone ongoing treatment, and medical expenses to date total {med_s}. We understand that your insured carries a policy limit of ${c['policy_limit']:,}.

Accordingly, we demand {dem_s} in full settlement of all claims. This demand will remain open for thirty days.

Sincerely,
{c['firm']}"""
    elif doc_type == "incident_summary":
        end_date = f"\nPrepared on {let_s}." if rng.random() < 0.6 else f"\nDocument date: {let_s}"
        text = f"""INCIDENT SUMMARY - CONFIDENTIAL

Claimant: {P}
Responsible party: {D}

Summary: On {inc_s}, the claimant was involved in a {c['event']} at {c['location']}. Medical records indicate {inj}.

Billing: Total medical bills reviewed: {med_s}. A prior insurer offer of ${c['prior_offer']:,} was declined. Counsel has set the claimant's settlement demand at {dem_s}.
{end_date}"""
    elif doc_type == "settlement_response":
        text = f"""{let_s}

To: {c['firm']}
From: Claims Department, {D}

Regarding the claim brought by {P} arising from the {c['event']} of {inc_s}.

We have reviewed your submission describing {inj}. Your client's documented medical expenses of {med_s} have been verified. Your client's demand of {dem_s} exceeds what we consider reasonable; our prior offer of ${c['prior_offer']:,} remains available. Attorney fees of ${c['fees']:,} are not part of the covered amount.

Please respond within fourteen days."""
    else:  # intake_memo
        text = f"""INTAKE MEMO
Client: {L}, {P.split()[0]}
Adverse party: {D}
Intake date: {let_s}

Date of loss: {inc_s}. Location: {c['location']}.
Injuries reported by client: {inj}.
Medical specials so far: {med_s}. Client is asking for {dem_s}. Adverse policy limit believed to be ${c['policy_limit']:,}."""
    gold = dict(
        plaintiff=P, defendant=c["defendant"], incident_date=c["incident"].isoformat(),
        letter_date=c["letter"].isoformat(), injuries=sorted(c["inj_ids"]),
        medical_expenses=c["med"], demand_amount=c["demand"],
    )
    return text, gold, meta, dict(incident=inc_s, letter=let_s, med=med_s, demand=dem_s)


def main(seed=42):
    rng = random.Random(seed)
    types = ["demand_letter"] * 10 + ["incident_summary"] * 8 + ["settlement_response"] * 7 + ["intake_memo"] * 5
    rng.shuffle(types)
    (DATA / "docs").mkdir(parents=True, exist_ok=True)
    gold_all = []
    for i, t in enumerate(types, 1):
        case = make_case(rng, i)
        text, gold, meta, rendered = render(rng, case, t)
        doc_id = f"doc_{i:02d}"
        (DATA / "docs" / f"{doc_id}.txt").write_text(text)
        gold_all.append(dict(id=doc_id, gold=gold, meta=meta, rendered=rendered))
    (DATA / "gold.json").write_text(json.dumps(gold_all, indent=2))
    print(f"wrote {len(gold_all)} docs + gold.json to {DATA}")


if __name__ == "__main__":
    main()
