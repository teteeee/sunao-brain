"""Pure local routing. Replace classify/rank independently of the note format."""

import json
import re
import unicodedata
from pathlib import Path

SHARED = "@domain"


def norm(text):
    return unicodedata.normalize("NFKC", text).casefold()


def tags(values):
    values = sorted(set(values))
    if len(values) > 12 or any(
        not re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", v) for v in values
    ):
        raise ValueError("Use up to 12 lowercase domain slugs")
    return values


def classify(text):
    text = norm(text)
    rules = json.loads(
        Path(__file__).with_name("domains.json").read_text(encoding="utf8")
    )

    def match(term):
        term = norm(term)
        if term.isascii():
            return re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", text)
        return term in text

    return tags(k for k, words in rules.items() if any(match(w) for w in [k, *words]))


def allowed(meta, scope, active):
    if meta["scope"] == SHARED:
        return bool(active.intersection(meta.get("domains", [])))
    if scope == SHARED or meta["scope"] not in (scope, "global"):
        return False
    return (
        not active
        or not meta.get("domains")
        or bool(active.intersection(meta["domains"]))
    )


def rank(m, body, terms, active, scope):
    text = norm(m["key"] + " " + body)
    hits = sum(t in text for t in terms)
    overlap = len(active.intersection(m.get("domains", [])))
    if (terms or active) and not (hits or overlap):
        return None
    return (hits, overlap, m["scope"] == scope, m["level"] == "VERIFIED", m["date"])
