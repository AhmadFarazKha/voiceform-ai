"""Transcript -> structured inspection form, transparent rule/NLP style.

Input is a speech-to-text transcript (English, Roman Urdu, or mixed);
speech recognition itself is upstream and honestly out of scope. Every
field carries a confidence and the evidence phrase that produced it, so
a human reviewer can see *why* the form says what it says.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from .lexicon import (ASSET_KEYWORDS, ASSET_PREFIXES, ENGLISH_MARKERS,
                      ISSUE_PHRASES, LOCATIONS, MULTIPLIERS,
                      NEGATION_PHRASES, NUMBER_WORDS, POSITIVE_STATUSES,
                      QUANTITY_UNITS, REPORTER_NAMES, ROMAN_URDU_MARKERS,
                      SEVERITY_PHRASES, STATUS_PHRASES)

FIELDS = ["asset_id", "status", "quantity", "issue_type", "severity",
          "location", "followup_date", "person_name"]
REFERENCE_DATE = date(2026, 12, 25)


def detect_language(text: str) -> str:
    tokens = set(re.findall(r"[a-z]+", text.lower()))
    ru = len(tokens & ROMAN_URDU_MARKERS)
    en = len(tokens & ENGLISH_MARKERS)
    if ru >= 3 and en >= 3:
        return "mixed"
    if ru > en:
        return "roman_urdu"
    if en > 0:
        return "english"
    return "roman_urdu" if ru else "english"


def parse_number_words(tokens: list[str], i: int) -> tuple[int, int] | None:
    """Parse a number starting at tokens[i]: digits, number words,
    compounds like 'pachees' (25), 'do sau' (200), 'twenty five' (25).
    Returns (value, next_index) or None."""
    if i >= len(tokens):
        return None
    tok = tokens[i]
    if tok.isdigit():
        return int(tok), i + 1
    if tok not in NUMBER_WORDS:
        return None
    value = NUMBER_WORDS[tok]
    j = i + 1
    # tens + ones: "twenty five" / Roman Urdu compounds are single words,
    # but "tees paanch" style also occurs in speech.
    if value in (20, 30, 40, 50, 60, 70, 80, 90) and j < len(tokens) \
            and NUMBER_WORDS.get(tokens[j], 99) < 10:
        value += NUMBER_WORDS[tokens[j]]
        j += 1
    # multiplier: "do sau" = 200, "teen hazaar" = 3000
    if j < len(tokens) and tokens[j] in MULTIPLIERS:
        value = value * MULTIPLIERS[tokens[j]]
        j += 1
        # remainder: "do sau pachaas" = 250
        rest = parse_number_words(tokens, j)
        if rest and rest[0] < MULTIPLIERS[tokens[j - 1]]:
            value += rest[0]
            j = rest[1]
    return value, j


def _find_phrase(text: str, phrases: list[str]) -> str | None:
    for p in phrases:
        if p.strip() and p in text:
            return p.strip()
    return None


def extract_form(text: str, reference: date = REFERENCE_DATE) -> dict:
    """Extract one structured form from a transcript.

    Returns {fields, confidence, evidence, flags, language}. A field is
    None when the transcript does not state it (never invented).
    """
    low = " " + text.lower().strip() + " "
    fields: dict = {f: None for f in FIELDS}
    conf: dict = {f: 0.0 for f in FIELDS}
    evidence: dict = {}
    flags: list[str] = []

    def set_field(name, value, confidence, ev):
        fields[name] = value
        conf[name] = confidence
        evidence[name] = ev

    # --- negation first: "koi masla nahi" overrides issue/severity ----
    negation = _find_phrase(low, NEGATION_PHRASES)

    # --- asset id ------------------------------------------------------
    m = re.search(r"\b(site|dlv|mtr|ast|gen|pmp)[-\s]?(\d{3,5})\b", low)
    if m:
        set_field("asset_id", f"{m.group(1).upper()}-{m.group(2)}",
                  0.98, m.group(0))
    else:
        m2 = re.search(
            r"\b(meter|site|delivery|asset|generator|pump)\s+"
            r"(?:number|no\.?|id)?\s*(\d{3,5})\b", low)
        if m2:
            prefix = ASSET_KEYWORDS[m2.group(1)]
            set_field("asset_id", f"{prefix}-{m2.group(2)}", 0.82,
                      m2.group(0) + " (prefix inferred)")

    # --- status (with conflict detection) ------------------------------
    found: dict[str, str] = {}
    for status, phrases in STATUS_PHRASES.items():
        hit = _find_phrase(low, phrases)
        if hit:
            found[status] = hit
    cats = set(found)
    if cats & POSITIVE_STATUSES and "faulty" in cats:
        flags.append("conflicting_status")
        evidence["status"] = "; ".join(
            f"{s}: '{p}'" for s, p in sorted(found.items()))
        conf["status"] = 0.35
    elif found:
        # A specific completion/delivery beats a generic "ok".
        for pref in ("delivered", "completed", "faulty", "pending", "ok"):
            if pref in found:
                set_field("status", pref, 0.93, found[pref])
                break
    elif negation:
        set_field("status", "ok", 0.78, negation + " (negation)")

    # --- quantity: number adjacent to a unit word ----------------------
    tokens = re.findall(r"[a-z]+|\d+", low)
    best = None  # (value, confidence, evidence)
    for i, tok in enumerate(tokens):
        parsed = parse_number_words(tokens, i)
        if not parsed:
            continue
        value, nxt = parsed
        window_after = " ".join(tokens[nxt:nxt + 3])
        window_before = " ".join(tokens[max(0, i - 3):i])
        unit_hit = next((u for u in QUANTITY_UNITS
                         if window_after.startswith(u)
                         or u in window_before), None)
        if unit_hit:
            is_digit = tok.isdigit()
            cand = (value, 0.95 if is_digit else 0.90,
                    f"{' '.join(tokens[i:nxt])} {unit_hit}")
            if best is None:
                best = cand
            break
    if best:
        set_field("quantity", best[0], best[1], best[2])

    # --- issue type -----------------------------------------------------
    if negation:
        set_field("issue_type", "none", 0.90, negation)
    else:
        for issue, phrases in ISSUE_PHRASES.items():
            hit = _find_phrase(low, phrases)
            if hit:
                set_field("issue_type", issue, 0.92, hit)
                break

    # --- severity --------------------------------------------------------
    if negation:
        set_field("severity", "none", 0.88, negation)
    else:
        for sev in ("critical", "high", "medium", "low"):
            hit = _find_phrase(low, SEVERITY_PHRASES[sev])
            if hit:
                set_field("severity", sev, 0.90, hit)
                break

    # --- location (gazetteer, longest first) -----------------------------
    for loc in sorted(LOCATIONS, key=len, reverse=True):
        if loc.lower() in low:
            set_field("location", loc, 0.94, loc)
            break

    # --- follow-up date ---------------------------------------------------
    follow = _extract_date(low, tokens, reference)
    if follow:
        value, confidence, ev = follow
        set_field("followup_date", value.isoformat(), confidence, ev)

    # --- reporter name -----------------------------------------------------
    for name in REPORTER_NAMES:
        if name.lower() in low:
            set_field("person_name", name, 0.94, name)
            break
    if fields["person_name"] is None:
        m3 = re.search(r"(?:reported by|mera naam|main)\s+"
                       r"([A-Z][a-z]+ [A-Z][a-z]+)", text)
        if m3:
            set_field("person_name", m3.group(1), 0.80, m3.group(0))

    return {"fields": fields, "confidence": conf, "evidence": evidence,
            "flags": flags, "language": detect_language(text)}


def _extract_date(low: str, tokens: list[str],
                  reference: date) -> tuple[date, float, str] | None:
    # Past first: "guzra kal" / "yesterday" must not read as tomorrow.
    if "guzra kal" in low or "guzray kal" in low or "yesterday" in low:
        return reference - timedelta(days=1), 0.90, "guzra kal/yesterday"
    if "teen din pehle" in low or "three days ago" in low:
        return reference - timedelta(days=3), 0.90, "teen din pehle"
    if "agle haftay" in low or "aglay haftay" in low \
            or "next week" in low:
        return reference + timedelta(days=7), 0.92, "agle haftay/next week"
    if "do haftay" in low or "two weeks" in low:
        return reference + timedelta(days=14), 0.92, "do haftay/two weeks"
    if "parso" in low or "day after tomorrow" in low:
        return reference + timedelta(days=2), 0.90, "parso"
    # "N din baad" / "in N days" (digits or number words)
    for i, tok in enumerate(tokens):
        parsed = parse_number_words(tokens, i)
        if not parsed:
            continue
        value, nxt = parsed
        after = tokens[nxt:nxt + 2]
        if after[:1] == ["din"] or after == ["days", "later"] \
                or (i >= 1 and tokens[i - 1] == "in"
                    and after[:1] == ["days"]):
            if 0 < value <= 60:
                return (reference + timedelta(days=value), 0.90,
                        f"{' '.join(tokens[i:nxt])} din baad/days")
    # Explicit "28 december" / "december 28"
    months = {"january": 1, "february": 2, "march": 3, "april": 4,
              "may": 5, "june": 6, "july": 7, "august": 8,
              "september": 9, "october": 10, "november": 11,
              "december": 12}
    m = re.search(r"\b(\d{1,2})\s+(" + "|".join(months) + r")\b", low)
    if m:
        d = date(reference.year, months[m.group(2)], int(m.group(1)))
        return d, 0.95, m.group(0)
    if " kal " in low or "tomorrow" in low:
        # "kal" alone is tomorrow in a follow-up context, but it is the
        # most ambiguous expression in the set: lower confidence.
        return reference + timedelta(days=1), 0.78, "kal/tomorrow"
    if " aaj " in low or "today" in low:
        return reference, 0.88, "aaj/today"
    return None
