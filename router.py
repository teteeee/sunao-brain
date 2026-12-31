"""Open facets and scope policy; no domain dictionary or model dependencies."""

import re
import unicodedata

PERSONAL = "global"  # keep old paths stable
UNIVERSAL = "@domain"
AXES = ("subject", "action", "tool", "purpose", "constraint", "type")


def norm(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def layer(scope):
    return {PERSONAL: "personal", UNIVERSAL: "universal"}.get(scope, "project")


def tags(values):
    values = sorted(set(values))
    if len(values) > 12 or any(
        not re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", v) for v in values
    ):
        raise ValueError("Use up to 12 lowercase tag slugs")
    return values


def facets(values):
    out = {}
    for field in values:
        key, _, value = field.partition("=")
        value = norm(value)
        if key not in AXES or not 1 <= len(value) <= 64:
            raise ValueError("Expected AXIS=value; axes: " + ", ".join(AXES))
        out.setdefault(key, set()).add(value)
    if sum(map(len, out.values())) > 24:
        raise ValueError("At most 24 facet values")
    return {k: sorted(v) for k, v in sorted(out.items())}


def visible(scope):
    if scope in (PERSONAL, UNIVERSAL):
        return (scope,)
    return (scope, PERSONAL, UNIVERSAL)


def compatible(m, filters, requested):
    if requested and not requested.intersection(m.get("domains", [])):
        return False
    return all(
        set(values).intersection(m.get("facets", {}).get(k, []))
        for k, values in filters.items()
    )


def score(meta, hits, expanded, facet_hits, local, feedback):
    # Feedback breaks ties; it cannot qualify unrelated or expired notes.
    return (
        hits,
        facet_hits,
        expanded,
        local,
        meta["level"] == "VERIFIED",
        feedback,
        meta["date"],
    )
