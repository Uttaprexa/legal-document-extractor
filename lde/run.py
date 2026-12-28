"""Run an extractor over all documents and write a table + raw predictions.

  python -m lde.run --extractor baseline
  python -m lde.run --extractor llm --prompt v1
  python -m lde.run --extractor llm --prompt v2
  python -m lde.run --extractor openai_compat --prompt v1   # Gemini free tier / Ollama / Groq
"""
import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def get_extractor(kind, prompt="v1"):
    if kind == "baseline":
        from .baseline import extract
        return extract
    if kind == "openai_compat":
        from .openai_compat import OpenAICompatExtractor
        return OpenAICompatExtractor(prompt_version=prompt, pause=6.5).extract  # ~9 req/min, under free-tier limits
    from .llm import LLMExtractor
    return LLMExtractor(prompt_version=prompt).extract


def run(kind, prompt="v1", name=None):
    name = name or (kind if kind == "baseline" else f"{kind}_{prompt}")
    extract = get_extractor(kind, prompt)
    gold = json.loads((ROOT / "data" / "gold.json").read_text())
    preds = {}
    import time
    t0 = time.time()
    for i, rec in enumerate(gold, 1):
        text = (ROOT / "data" / "docs" / f"{rec['id']}.txt").read_text()
        preds[rec["id"]] = extract(text)
        print(f"[{i}/{len(gold)}] {rec['id']} done ({time.time() - t0:.0f}s elapsed)", flush=True)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / f"preds_{name}.json").write_text(json.dumps(preds, indent=2))
    rows = [{"doc_id": k, **{**v, "injuries": "; ".join(v["injuries"] or [])}} for k, v in preds.items()]
    pd.DataFrame(rows).to_csv(out / f"table_{name}.csv", index=False)
    print(f"wrote results/table_{name}.csv and preds_{name}.json")
    return name


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--extractor", choices=["baseline", "llm", "openai_compat"], default="baseline")
    ap.add_argument("--prompt", choices=["v1", "v2"], default="v1")
    a = ap.parse_args()
    run(a.extractor, a.prompt)
