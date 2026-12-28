# Evaluation: openai_compat_v1  (30 documents)

## Field-level accuracy
- plaintiff: 100.0%
- defendant: 96.7%
- incident_date: 100.0%
- letter_date: 93.3%
- medical_expenses: 100.0%
- demand_amount: 76.7%
- injuries (F1): 100.0%
- injuries (recall): 100.0%
- injuries (precision): 100.0%
- injuries (exact set): 100.0%

## Accuracy by field group
- parties: 98.3%
- dates: 96.7%
- amounts: 88.3%
- injuries: 100.0%

## Date accuracy by date format (both date fields)
- abbr_ord: 100% (n=6)
- day_first: 100% (n=8)
- iso: 100% (n=9)
- legal: 100% (n=7)
- long: 100% (n=14)
- short_year: 86% (n=7)
- us_numeric: 89% (n=9)

## Failure types (count)
- wrong amount selected, distractor figure: 7
- date not found: 1
- wrong date: 1
- party name partial or wrong: 1