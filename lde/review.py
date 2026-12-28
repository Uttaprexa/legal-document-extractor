"""Side-by-side spot check: read the document, compare to its gold label.

  python -m lde.review 5      # review 5 random docs
Hand-verify a sample so you can truthfully say the labels were checked by hand.
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    gold = json.loads((ROOT / "data" / "gold.json").read_text())
    for rec in random.sample(gold, k):
        print("=" * 70, rec["id"], rec["meta"]["doc_type"])
        print((ROOT / "data" / "docs" / f"{rec['id']}.txt").read_text())
        print("-" * 30, "GOLD")
        print(json.dumps(rec["gold"], indent=2))
