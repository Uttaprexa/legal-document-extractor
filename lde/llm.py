"""LLM extractor (Anthropic API, forced tool call for structured output).

Needs ANTHROPIC_API_KEY. Model is configurable via EXTRACT_MODEL.
Two prompt versions so you can show before/after prompt iteration.
"""
import os

SYSTEM_V1 = "Extract the requested fields from the legal document."

SYSTEM_V2 = """You extract structured fields from personal-injury legal documents. Rules:
- plaintiff: full name of the injured person (the claimant/client), no titles. defendant: full legal name of the company being claimed against, including LLC/Inc./Corp.
- incident_date: the date the accident/injury happened. letter_date: the date the document itself was written, prepared or dated. These are different dates; never swap them.
- Return all dates as YYYY-MM-DD. Numeric dates like 03/04/2024 are US month/day/year. Convert spelled-out and ordinal forms ("the 4th day of March, 2024").
- medical_expenses: total medical bills/expenses incurred to date. demand_amount: the amount the claimant/plaintiff is DEMANDING. Ignore policy limits, insurer offers, attorney fees and any other dollar figures.
- Amounts must be plain numbers in dollars (expand "$48K" to 48000; "forty thousand dollars" to 40000).
- injuries: list each distinct injury once, in plain words.
- If a field is not present, return null. Do not guess."""

FEW_SHOT_V2 = """Example: "Prepared on 3/9/24 ... On April 2nd, 2023 the claimant ... bills of $12,400 ... prior offer of $5,000 ... demand $40K"
-> letter_date 2024-03-09, incident_date 2023-04-02, medical_expenses 12400, demand_amount 40000 (the $5,000 offer is ignored)."""

TOOL = {
    "name": "record_fields",
    "description": "Record the extracted fields.",
    "input_schema": {
        "type": "object",
        "properties": {
            "plaintiff": {"type": ["string", "null"]},
            "defendant": {"type": ["string", "null"]},
            "incident_date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
            "letter_date": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
            "injuries": {"type": "array", "items": {"type": "string"}},
            "medical_expenses": {"type": ["number", "null"]},
            "demand_amount": {"type": ["number", "null"]},
        },
        "required": ["plaintiff", "defendant", "incident_date", "letter_date", "injuries",
                     "medical_expenses", "demand_amount"],
    },
}

FIELDS = ["plaintiff", "defendant", "incident_date", "letter_date", "injuries", "medical_expenses", "demand_amount"]


def validate(raw: dict) -> dict:
    """Coerce a tool-call payload into the canonical record shape."""
    out = {f: raw.get(f) for f in FIELDS}
    if not isinstance(out["injuries"], list):
        out["injuries"] = [] if out["injuries"] is None else [str(out["injuries"])]
    for f in ("medical_expenses", "demand_amount"):
        v = out[f]
        if isinstance(v, str):
            try:
                out[f] = float(v.replace("$", "").replace(",", ""))
            except ValueError:
                out[f] = None
    return out


class LLMExtractor:
    def __init__(self, prompt_version="v1", model=None, client=None):
        self.prompt_version = prompt_version
        self.model = model or os.environ.get("EXTRACT_MODEL", "claude-sonnet-5-5")
        if client is None:
            import anthropic  # lazy import so tests/baseline run without the SDK
            client = anthropic.Anthropic()
        self.client = client

    def system_prompt(self):
        return SYSTEM_V1 if self.prompt_version == "v1" else SYSTEM_V2 + "\n\n" + FEW_SHOT_V2

    def extract(self, text: str) -> dict:
        resp = self.client.messages.create(
            model=self.model, max_tokens=1024, temperature=0,
            system=self.system_prompt(), tools=[TOOL],
            tool_choice={"type": "tool", "name": "record_fields"},
            messages=[{"role": "user", "content": text}],
        )
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use":
                return validate(block.input)
        raise ValueError("model returned no tool_use block")
