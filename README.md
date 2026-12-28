# Legal Document Field Extractor with Measured Accuracy

Extracts **parties, dates, injuries, and amounts** from 30 synthetic personal-injury documents
(demand letters, incident summaries, settlement responses, intake memos) into a table, then
scores each field against ground-truth labels and categorizes the failures.

## Pipeline
`lde/generate.py` -> data/docs/*.txt + data/gold.json  
`lde/run.py` -> extractor (regex baseline or LLM) -> results/table_<name>.csv  
`lde/evaluate.py` -> field-level accuracy, accuracy by date format, failure types -> results/report_<name>.md, failures_<name>.csv

## Run
    pip install -r requirements.txt
    python -m lde.generate                 # (data already included, seed 42)
    python -m lde.run --extractor baseline && python -m lde.evaluate baseline
    export ANTHROPIC_API_KEY=...           # optional: EXTRACT_MODEL=claude-sonnet-5-5 (default)
    python -m lde.run --extractor llm --prompt v1 && python -m lde.evaluate llm_v1
    python -m lde.run --extractor llm --prompt v2 && python -m lde.evaluate llm_v2
    # free option: Google Gemini (key from aistudio.google.com) or local Ollama
    export GEMINI_API_KEY=...
    python -m lde.run --extractor openai_compat --prompt v1 && python -m lde.evaluate openai_compat_v1
    python -m lde.run --extractor openai_compat --prompt v2 && python -m lde.evaluate openai_compat_v2
    python -m pytest                       # 15 tests, no network needed
    python -m lde.review 5                 # hand spot-check labels

## Design notes
- No training: this is prompting + evaluation (30 docs is far too few to fine-tune).
- LLM output is forced into a JSON schema via a tool call, temperature 0.
- v1 prompt = one line; v2 adds explicit rules (ISO dates, ignore offers/limits, never swap letter/incident date) and one example.
- Injuries are scored by mapping free text to canonical ids (broken wrist == wrist fracture).
- Documents are synthetic (real case files are confidential). Labels are known by construction; spot-check with `lde.review`.

## Status
Baseline (regex) results are measured and in results/. LLM extractors (Anthropic, and OpenAI-compatible for Gemini/Ollama/Groq) are implemented and unit-tested with mocked clients; record live results here once run.
