# Legal Document Field Extractor with Measured Accuracy

Extracts **parties, dates, injuries, and amounts** from 30 synthetic personal-injury documents
(demand letters, incident summaries, settlement responses, intake memos) into a table, then
scores each field against ground-truth labels and categorizes the failures.

The point of the project is the **measurement**: comparing a regex baseline with a small local
LLM under two prompts, field by field, and seeing exactly where each one fails.

## Results

30 synthetic documents, **one run per extractor**. The LLM is Llama 3.1 8B served locally through
Ollama (temperature 0, JSON mode), run on 14 Dec 2026. v1 is a one-line prompt; v2 adds explicit rules
and one worked example. Same model, settings and documents for both.

| Field | Regex baseline | LLM v1 | LLM v2 |
|---|---|---|---|
| Plaintiff | 83.3% | 100.0% | 100.0% |
| Defendant | 100.0% | 96.7% | 100.0% |
| Incident date | 30.0% | 100.0% | 100.0% |
| Letter date | 63.3% | 93.3% | 100.0% |
| Medical expenses | 96.7% | 100.0% | 100.0% |
| Demand amount | 93.3% | 76.7% | 96.7% |
| Injuries (F1) | 40.8% | 100.0% | 100.0% |
| Injuries (recall) | 37.8% | 100.0% | 100.0% |
| Injuries (precision) | 46.7% | 100.0% | 100.0% |
| Injuries (exact set) | 26.7% | 100.0% | 100.0% |

| Group | Regex baseline | LLM v1 | LLM v2 |
|---|---|---|---|
| Parties | 91.7% | 98.3% | 100.0% |
| Dates | 46.7% | 96.7% | 100.0% |
| Amounts | 95.0% | 88.3% | 98.3% |
| Injuries | 40.8% | 100.0% | 100.0% |

Full per-run reports are in `results/` (`report_*.md`, `failures_*.csv`, `metrics_*.json`).

**What stands out:** the LLM with the one-line prompt was *worse* than regex on the demand amount
(it sometimes took the prior offer, or returned a number that is not in the document). The v2 rules fixed that on this set.

## Pipeline
`lde/generate.py` -> data/docs/*.txt + data/gold.json (seed 42)  
`lde/run.py` -> extractor (regex baseline or LLM) -> results/preds_<name>.json, table_<name>.csv  
`lde/evaluate.py` -> field-level accuracy, accuracy by date format, failure types -> results/report_<name>.md, failures_<name>.csv, metrics_<name>.json

Every extractor returns the same 7 fields: plaintiff, defendant, incident_date, letter_date,
injuries, medical_expenses, demand_amount.

## Run
    pip install -r requirements.txt
    python -m lde.generate                 # (data already included, seed 42)
    python -m lde.run --extractor baseline && python -m lde.evaluate baseline

    # Local model (what the results above used): install Ollama, then
    ollama pull llama3.1:8b
    unset GEMINI_API_KEY                   # if a Gemini key is set it takes priority over local Ollama
    python -m lde.run --extractor openai_compat --prompt v1 && python -m lde.evaluate openai_compat_v1
    python -m lde.run --extractor openai_compat --prompt v2 && python -m lde.evaluate openai_compat_v2

    # Optional, not run for the results above: Anthropic extractor
    export ANTHROPIC_API_KEY=...           # EXTRACT_MODEL=claude-sonnet-5-5 (default)
    python -m lde.run --extractor llm --prompt v2 && python -m lde.evaluate llm_v2

    python -m pytest                       # 15 tests, no network needed
    python -m lde.review 5                 # print 5 documents next to their answer keys

## Design notes
- No training: this is prompting + evaluation (30 documents is far too few to fine-tune).
- Local-model path: JSON mode, temperature 0, a tolerant JSON parser, up to 6 retries with growing waits, and a `validate()` step that fills missing fields and converts amounts. The Anthropic path forces a JSON schema through a tool call instead.
- Running and scoring are separate commands, so saved answers can be re-scored without calling the model again.
- Scoring: names compared as word sets (ignoring titles and LLC/Inc), amounts must match the key (whole dollars), dates must equal the key as YYYY-MM-DD. Injuries are free text mapped to 8 canonical names (broken wrist == wrist fracture), then precision/recall/F1.
- Documents are synthetic because real case files are confidential. Labels are known by construction.

## Limitations
- All data is synthetic, short and templated. No scans, long documents, or multiple values per field.
- One run per extractor on 30 documents; no repeat runs, so run-to-run variation is unmeasured.
- The v2 prompt's rules target traps built into this generator and there is no held-out set, so v2's scores are likely optimistic.
- The documents, answer key, scorer and prompts were written by the same author. Injury matching is loose and covers only 8 injury types.
- Predictions are saved only after all documents finish; a crash mid-run loses the run.
- The results files do not record the model name or settings (they are stated above).

## Status
Regex baseline and the OpenAI-compatible LLM extractor (Llama 3.1 8B via Ollama, prompts v1 and v2) are measured and in `results/`.
The Anthropic extractor is implemented and unit-tested with mocked clients but has not been run.
