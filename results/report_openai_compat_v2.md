# Evaluation: openai_compat_v2  (30 documents)

## Field-level accuracy
- plaintiff: 100.0%
- defendant: 100.0%
- incident_date: 100.0%
- letter_date: 100.0%
- medical_expenses: 100.0%
- demand_amount: 96.7%
- injuries (F1): 100.0%
- injuries (recall): 100.0%
- injuries (precision): 100.0%
- injuries (exact set): 100.0%

## Accuracy by field group
- parties: 100.0%
- dates: 100.0%
- amounts: 98.3%
- injuries: 100.0%

## Date accuracy by date format (both date fields)
- abbr_ord: 100% (n=6)
- day_first: 100% (n=8)
- iso: 100% (n=9)
- legal: 100% (n=7)
- long: 100% (n=14)
- short_year: 100% (n=7)
- us_numeric: 100% (n=9)

## Failure types (count)
- amount not found: 1