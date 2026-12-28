"""Canonical injury catalogue.

Each injury has several surface phrasings used by the document generator, and a
regex used by the scorer to map ANY free-text injury string (from any
extractor) back to a canonical id. This is what makes "broken wrist" and
"wrist fracture" count as the same injury.
"""
import re

INJURIES = {
    "wrist_fracture": {
        "phrases": ["a fractured wrist", "a broken wrist", "a wrist fracture"],
        "pattern": r"wrist",
    },
    "whiplash": {
        "phrases": ["whiplash", "a cervical strain", "a neck sprain consistent with whiplash"],
        "pattern": r"whiplash|cervical\s+(sprain|strain)|neck\s+(sprain|strain)",
    },
    "concussion": {
        "phrases": ["a concussion", "a mild traumatic brain injury", "head trauma with concussive symptoms"],
        "pattern": r"concuss|traumatic brain|\btbi\b|head\s+(trauma|injury)",
    },
    "herniated_disc": {
        "phrases": ["a herniated disc", "a slipped disc", "a disc herniation at L4-L5"],
        "pattern": r"herniat|slipped\s+disc|disc\s+(bulge|rupture)",
    },
    "torn_acl": {
        "phrases": ["a torn ACL", "an anterior cruciate ligament tear", "a ruptured ACL"],
        "pattern": r"\bacl\b|anterior\s+cruciate",
    },
    "rib_fracture": {
        "phrases": ["fractured ribs", "broken ribs", "two cracked ribs"],
        "pattern": r"\bribs?\b",
    },
    "shoulder_dislocation": {
        "phrases": ["a dislocated shoulder", "a shoulder dislocation"],
        "pattern": r"shoulder",
    },
    "facial_laceration": {
        "phrases": ["a facial laceration", "a deep cut to the face requiring stitches"],
        "pattern": r"lacerat|\bface\b|\bfacial\b|stitches",
    },
}


def classify(text: str) -> set:
    """Map a free-text injury string to the set of canonical injury ids it mentions."""
    t = (text or "").lower()
    return {k for k, v in INJURIES.items() if re.search(v["pattern"], t)}
