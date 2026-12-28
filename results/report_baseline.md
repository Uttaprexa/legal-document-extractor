# Evaluation: baseline  (30 documents)

## Field-level accuracy
- plaintiff: 83.3%
- defendant: 100.0%
- incident_date: 30.0%
- letter_date: 63.3%
- medical_expenses: 96.7%
- demand_amount: 93.3%
- injuries (F1): 40.8%
- injuries (recall): 37.8%
- injuries (precision): 46.7%
- injuries (exact set): 26.7%

## Accuracy by field group
- parties: 91.7%
- dates: 46.7%
- amounts: 95.0%
- injuries: 40.8%

## Date accuracy by date format (both date fields)
- abbr_ord: 0% (n=6)
- day_first: 75% (n=8)
- iso: 56% (n=9)
- legal: 0% (n=7)
- long: 57% (n=14)
- short_year: 0% (n=7)
- us_numeric: 100% (n=9)

## Failure types (count)
- date not found: 21
- incident/letter date swapped: 11
- missed: herniated_disc: 5
- party not found: 5
- missed: torn_acl: 4
- amount mis-scaled, K/thousand notation: 3
- missed: rib_fracture: 3
- missed: facial_laceration: 3
- missed: concussion: 2
- missed: facial_laceration,rib_fracture,torn_acl: 1
- missed: herniated_disc,torn_acl,whiplash: 1
- missed: facial_laceration,torn_acl: 1
- missed: rib_fracture,torn_acl: 1
- missed: facial_laceration,herniated_disc: 1