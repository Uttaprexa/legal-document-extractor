import json
from types import SimpleNamespace

import pytest

from lde import baseline, evaluate, generate
from lde.injuries import classify
from lde.llm import LLMExtractor, validate
from lde.scoring import (amounts_match, dates_match, injury_scores, names_match, parse_amount,
                         score_doc)

ROOT = evaluate.ROOT


@pytest.fixture(scope="module")
def gold():
    return json.loads((ROOT / "data" / "gold.json").read_text())


def doc(rec):
    return (ROOT / "data" / "docs" / f"{rec['id']}.txt").read_text()


# ---- data integrity: labels must actually be recoverable from the documents ----
def test_thirty_docs(gold):
    assert len(gold) == 30


def test_gold_values_appear_in_text(gold):
    for rec in gold:
        t, r = doc(rec), rec["rendered"]
        first, last = rec["gold"]["plaintiff"].split()
        assert (rec["gold"]["plaintiff"] in t) or (f"{last}, {first}" in t)  # intake memos use "Last, First"
        assert r["incident"] in t and r["letter"] in t
        assert r["med"] in t and r["demand"] in t


def test_generator_is_deterministic(tmp_path, gold):
    again = []
    import random
    rng = random.Random(42)
    # first case drawn must match first stored case's plaintiff
    types = ["demand_letter"] * 10 + ["incident_summary"] * 8 + ["settlement_response"] * 7 + ["intake_memo"] * 5
    rng.shuffle(types)
    case = generate.make_case(rng, 1)
    assert case["plaintiff"] == gold[0]["gold"]["plaintiff"]


# ---- scoring helpers ----
def test_name_matching_ignores_titles_suffixes_punctuation():
    assert names_match("Brightway Logistics, LLC", "Brightway Logistics LLC")
    assert names_match("Ms. Maria Alvarez", "Maria Alvarez")
    assert not names_match("Alvarez", "Maria Alvarez")


def test_amount_parsing():
    assert parse_amount("$48,250.00") == 48250
    assert parse_amount("$60K") == 60000
    assert parse_amount(None) is None
    assert amounts_match(48250.0, 48250)
    assert not amounts_match(48.0, 48000)


def test_date_matching():
    assert dates_match("2024-03-04", "2024-03-04")
    assert not dates_match("03/04/2024", "2024-03-04")  # extractor must emit ISO
    assert not dates_match(None, "2024-03-04")


def test_injury_synonyms_map_to_same_id():
    assert classify("a broken wrist") == classify("wrist fracture") == {"wrist_fracture"}
    assert classify("slipped disc") == {"herniated_disc"}
    s = injury_scores(["broken wrist", "whiplash"], ["wrist_fracture", "whiplash", "concussion"])
    assert s["recall"] == pytest.approx(2 / 3) and s["precision"] == 1.0


# ---- baseline behavior ----
def test_baseline_handles_plain_case():
    text = "Re: Foo\nMarch 4, 2024\nThis firm represents Jane Doe ... occurred on 03/01/2024 ... medical expenses to date total $1,000.00. we demand $5,000 in full."
    out = baseline.extract(text)
    assert out["plaintiff"] == "Jane Doe"
    assert out["medical_expenses"] == 1000 and out["demand_amount"] == 5000


def test_baseline_regression_floor(gold):
    """Guard against silently breaking the baseline. Numbers recorded from the first real run."""
    preds = {r["id"]: baseline.extract(doc(r)) for r in gold}
    res = evaluate.evaluate(preds, gold)
    assert res["group_accuracy"]["amounts"] >= 0.90
    assert res["group_accuracy"]["parties"] >= 0.85
    assert res["group_accuracy"]["dates"] < 0.60   # dates are the known weak spot of regex


# ---- LLM extractor (mocked client; no network) ----
class FakeClient:
    def __init__(self, payload):
        self.payload = payload
        self.messages = SimpleNamespace(create=self._create)
        self.last_kwargs = None

    def _create(self, **kw):
        self.last_kwargs = kw
        return SimpleNamespace(content=[SimpleNamespace(type="tool_use", input=self.payload)])


def test_llm_extractor_parses_tool_call_and_forces_tool():
    payload = dict(plaintiff="Jane Doe", defendant="Foo LLC", incident_date="2024-03-01", letter_date="2024-09-01",
                   injuries=["broken wrist"], medical_expenses="$1,000", demand_amount=5000)
    c = FakeClient(payload)
    out = LLMExtractor(prompt_version="v2", client=c).extract("some doc")
    assert out["medical_expenses"] == 1000.0           # string amount coerced
    assert c.last_kwargs["tool_choice"]["name"] == "record_fields"
    assert c.last_kwargs["temperature"] == 0
    assert "never swap" in c.last_kwargs["system"]    # v2 rules present


def test_validate_fills_missing_fields():
    out = validate({"plaintiff": "A"})
    assert out["injuries"] == [] and out["demand_amount"] is None


def test_perfect_predictions_score_100(gold):
    from lde.injuries import INJURIES
    preds = {r["id"]: dict(r["gold"], injuries=[INJURIES[i]["phrases"][0] for i in r["gold"]["injuries"]]) for r in gold}
    res = evaluate.evaluate(preds, gold)
    assert all(v == 1.0 for v in res["field_accuracy"].values())
    assert res["failures"] == []


# ---- OpenAI-compatible extractor (Gemini / Ollama / Groq), mocked ----
def _fake_openai(content):
    msg = SimpleNamespace(content=content)
    create = lambda **kw: SimpleNamespace(choices=[SimpleNamespace(message=msg)], _kw=kw)
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return client


def test_openai_compat_parses_fenced_json():
    from lde.openai_compat import OpenAICompatExtractor
    content = '```json\n{"plaintiff":"Jane Doe","defendant":"Foo LLC","incident_date":"2024-03-01","letter_date":"2024-09-01","injuries":["broken wrist"],"medical_expenses":1000,"demand_amount":"5,000"}\n```'
    out = OpenAICompatExtractor(prompt_version="v2", client=_fake_openai(content), pause=0).extract("doc")
    assert out["plaintiff"] == "Jane Doe" and out["demand_amount"] == 5000.0


def test_openai_compat_prompt_has_schema_and_v2_rules():
    from lde.openai_compat import OpenAICompatExtractor
    e = OpenAICompatExtractor(prompt_version="v2", client=_fake_openai("{}"))
    assert "YYYY-MM-DD" in e.system_prompt() and "never swap" in e.system_prompt()


def test_openai_compat_retries_then_fails():
    from lde import openai_compat
    from lde.openai_compat import OpenAICompatExtractor
    openai_compat.time.sleep = lambda s: None
    e = OpenAICompatExtractor(client=_fake_openai("not json at all"), max_retries=2)
    with pytest.raises(RuntimeError):
        e.extract("doc")
