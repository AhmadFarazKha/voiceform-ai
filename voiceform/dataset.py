"""Seeded SYNTHETIC field-report transcripts with ground truth.

No real worker, site, or customer is represented. Transcripts imitate
speech-to-text output in English, Roman Urdu, and mixed code-switching
across four report types. ~15% of forms carry a seeded fault (missing
mandatory field, impossible quantity, past follow-up date, conflicting
status) so the human-review queue can be measured, not asserted.
"""
from __future__ import annotations

import random
from datetime import timedelta

from .extract import REFERENCE_DATE
from .lexicon import LOCATIONS, NUMBER_WORDS, REPORTER_NAMES

REPORT_TYPES = ["site_inspection", "delivery", "meter_check",
                "maintenance"]
PREFIX = {"site_inspection": "SITE", "delivery": "DLV",
          "meter_check": "MTR", "maintenance": "AST"}
KEYWORD = {"SITE": "site", "DLV": "delivery", "MTR": "meter",
           "AST": "asset"}
STATUSES = {"site_inspection": ["ok", "faulty", "pending"],
            "delivery": ["delivered", "pending"],
            "meter_check": ["ok", "faulty"],
            "maintenance": ["completed", "pending", "faulty"]}
ISSUES = ["leakage", "wiring", "damage", "missing_items", "delay",
          "overheating", "noise"]
SEVERITIES = ["low", "medium", "high", "critical"]
FAULTS = ["missing_asset", "missing_status", "impossible_quantity",
          "past_date", "conflicting_status"]

_EN_WORDS = {v: k for k, v in NUMBER_WORDS.items()
             if k in {"one", "two", "three", "four", "five", "six",
                      "seven", "eight", "nine", "ten", "eleven",
                      "twelve", "thirteen", "fourteen", "fifteen",
                      "sixteen", "seventeen", "eighteen", "nineteen",
                      "twenty", "thirty", "forty", "fifty", "sixty",
                      "seventy", "eighty", "ninety"}}
_RU_WORDS: dict[int, str] = {}
for _w, _v in NUMBER_WORDS.items():
    if _w not in _EN_WORDS.values() and _w != "zero":
        _RU_WORDS.setdefault(_v, _w)

STATUS_TEXT = {
    "en": {"ok": "it is working fine", "faulty": "it is faulty",
           "pending": "work is still pending",
           "completed": "work completed",
           "delivered": "parcel delivered"},
    "ru": {"ok": "yeh theek chal raha hai", "faulty": "yeh kharab hai",
           "pending": "kaam abhi baaki hai",
           "completed": "kaam mukammal ho gaya",
           "delivered": "samaan pohcha diya hai"},
}
ISSUE_TEXT = {
    "en": {"leakage": "there is leakage near the pipe",
           "wiring": "wiring fault found",
           "damage": "the unit is damaged",
           "missing_items": "items missing in the carton",
           "delay": "the delivery delayed by hours",
           "overheating": "overheating observed on the panel",
           "noise": "loud noise coming from the motor",
           "none": "no issue found"},
    "ru": {"leakage": "paani leak ho raha hai",
           "wiring": "bijli ka masla hai",
           "damage": "purza toota hua hai",
           "missing_items": "samaan kam hai",
           "delay": "der ho gayi hai",
           "overheating": "motor bohat garam ho raha hai",
           "noise": "awaaz aa rahi hai",
           "none": "koi masla nahi hai"},
}
# Paraphrases deliberately outside the extractor lexicon (~6% of issues):
ISSUE_PARAPHRASE = {"leakage": "paani tapak raha hai",
                    "damage": "daraar par gayi hai",
                    "noise": "ghoon ghoon ki sada hai",
                    "overheating": "haath lagane se tap raha hai"}
SEVERITY_TEXT = {
    "en": {"critical": "critical severity",
           "high": "high severity",
           "medium": "medium severity", "low": "low severity"},
    "ru": {"critical": "haalat sangeen hai",
           "high": "masla bohat zyada hai",
           "medium": "masla darmiyana hai",
           "low": "halka sa masla hai"},
}
OPENERS = {
    "en": {"site_inspection": "Site inspection report",
           "delivery": "Delivery report",
           "meter_check": "Meter check report",
           "maintenance": "Maintenance report"},
    "ru": {"site_inspection": "Site inspection ki report hai",
           "delivery": "Delivery ki report hai",
           "meter_check": "Meter check ki report hai",
           "maintenance": "Maintenance ki report hai"},
}
QTY_UNIT = {"en": {"site_inspection": "units inspected",
                   "delivery": "boxes", "meter_check": "meters checked",
                   "maintenance": "parts replaced"},
            "ru": {"site_inspection": "unit check kiye",
                   "delivery": "dabbe", "meter_check": "meter check kiye",
                   "maintenance": "purze badle"}}
QTY_RANGE = {"site_inspection": (3, 120), "delivery": (5, 400),
             "meter_check": (5, 80), "maintenance": (1, 30)}


def _render_number(rng: random.Random, value: int, lang: str) -> str:
    if value <= 99 and rng.random() < 0.55:
        if lang == "ru" and value in _RU_WORDS:
            return _RU_WORDS[value]
        if lang == "en":
            if value in _EN_WORDS:
                return _EN_WORDS[value]
            tens, ones = divmod(value, 10)
            if ones and tens * 10 in _EN_WORDS:
                return f"{_EN_WORDS[tens * 10]} {_EN_WORDS[ones]}"
    return str(value)


def _followup_text(rng, offset: int, lang: str) -> str:
    if offset == 0:
        return "follow up today" if lang == "en" \
            else "aaj follow up karna hai"
    if offset == 1:
        return "follow up tomorrow" if lang == "en" \
            else "kal follow up karna hai"
    if offset == 2:
        return "follow up day after tomorrow" if lang == "en" \
            else "parso follow up hai"
    if offset == 7:
        return "follow up next week" if lang == "en" \
            else "agle haftay follow up hai"
    if offset == 14:
        return "follow up in two weeks" if lang == "en" \
            else "do haftay baad follow up hai"
    if lang == "en" and rng.random() < 0.4:
        d = REFERENCE_DATE + timedelta(days=offset)
        return f"follow up on {d.day} {d.strftime('%B').lower()}"
    if lang == "en":
        return f"follow up in {offset} days"
    return f"{_RU_WORDS.get(offset, offset)} din baad follow up hai"


def generate_dataset(seed: int = 20261225, n: int = 300) -> list[dict]:
    rng = random.Random(seed)
    bad_idx = set(rng.sample(range(n), int(n * 0.15)))
    fault_cycle = [FAULTS[i % len(FAULTS)] for i in range(len(bad_idx))]
    rng.shuffle(fault_cycle)
    fault_of = dict(zip(sorted(bad_idx), fault_cycle))

    # A field day revisits the same assets: each prefix has a pool of
    # 150 assets, so offline sync sees repeat reports (and conflicts).
    asset_pool = {prefix: [rng.randint(1000, 9899) for _ in range(150)]
                  for prefix in PREFIX.values()}
    records = []
    for i in range(n):
        rtype = rng.choice(REPORT_TYPES)
        family = rng.choices(["english", "roman_urdu", "mixed"],
                             weights=[0.40, 0.35, 0.25])[0]

        def lang() -> str:
            if family == "english":
                return "en"
            if family == "roman_urdu":
                return "ru"
            return rng.choice(["en", "ru"])

        fault = fault_of.get(i)
        status = rng.choice(STATUSES[rtype])
        if status in ("ok", "completed", "delivered"):
            issue = "none" if rng.random() < 0.85 else rng.choice(
                ["noise", "delay", "damage"])
        elif status == "faulty":
            issue = rng.choice(ISSUES) if rng.random() < 0.9 else "none"
            if issue == "none":  # faulty + "koi masla nahi" is a fault
                issue = rng.choice(ISSUES)   # of a different kind; avoid
        else:  # pending
            issue = rng.choice(["delay", "missing_items", "none", "none"])
        if fault == "missing_status" and issue == "none":
            issue = rng.choice(ISSUES)  # negation would imply status ok
        if issue == "none":
            severity = "none"
        elif status in ("ok", "completed", "delivered"):
            severity = rng.choice(["low", "medium"])
        else:
            severity = rng.choices(SEVERITIES,
                                   weights=[0.3, 0.35, 0.25, 0.10])[0]

        prefix = PREFIX[rtype]
        number = rng.choice(asset_pool[prefix])
        asset_id = f"{prefix}-{number}"
        location = rng.choice(LOCATIONS)
        qty = None
        if rng.random() < 0.78:
            lo, hi = QTY_RANGE[rtype]
            qty = rng.randint(lo, hi)
        offset = None
        if rng.random() < 0.62:
            offset = rng.choice([0, 1, 1, 2, 3, 5, 7, 7, 14])
        person = rng.choice(REPORTER_NAMES) if rng.random() < 0.72 \
            else None

        gt = {"asset_id": asset_id, "status": status, "quantity": qty,
              "issue_type": issue, "severity": severity,
              "location": location,
              "followup_date": (REFERENCE_DATE
                                + timedelta(days=offset)).isoformat()
              if offset is not None else None,
              "person_name": person}

        # ---- apply seeded fault to ground truth + transcript plan ----
        if fault == "missing_asset":
            gt["asset_id"] = None
        elif fault == "missing_status":
            gt["status"] = None
        elif fault == "impossible_quantity":
            qty = rng.randint(5000, 60000)
            gt["quantity"] = qty
        elif fault == "past_date":
            offset = rng.choice([-1, -3])
            gt["followup_date"] = (REFERENCE_DATE
                                   + timedelta(days=offset)).isoformat()

        # ---- build transcript segments --------------------------------
        seg: list[str] = [OPENERS[lang()][rtype]]
        if fault != "missing_asset":
            if rng.random() < 0.3:
                seg.append(f"{KEYWORD[prefix]} number {number}")
            else:
                seg.append(f"{asset_id} wala" if lang() == "ru"
                           else f"asset {asset_id}")
        seg.append(f"{location} mein hai" if lang() == "ru"
                   else f"at {location}")
        if rng.random() < 0.08:  # distractor number, no unit
            seg.append(f"entry from gate number {rng.randint(1, 9)}")
        if fault != "missing_status":
            seg.append(STATUS_TEXT[lang()][status])
        issue_lang = lang()
        if issue != "none" and issue in ISSUE_PARAPHRASE \
                and rng.random() < 0.10:
            seg.append(ISSUE_PARAPHRASE[issue])
        else:
            seg.append(ISSUE_TEXT[issue_lang][issue])
        if issue != "none":
            if rng.random() < 0.04:
                seg.append("haalat intehai shadeed hai")  # out-of-lexicon
            else:
                seg.append(SEVERITY_TEXT[lang()][severity])
        if qty is not None:
            qlang = lang()
            rendered = str(qty) if qty > 999 else _render_number(
                rng, qty, qlang)
            seg.append(f"{rendered} {QTY_UNIT[qlang][rtype]}")
        if offset is not None:
            if offset < 0:
                seg.append("follow up yesterday" if lang() == "en"
                           else ("guzra kal follow up tha"
                                 if offset == -1
                                 else "teen din pehle follow up tha"))
            else:
                seg.append(_followup_text(rng, offset, lang()))
        if person:
            seg.append(f"mera naam {person} hai" if lang() == "ru"
                       else f"reported by {person}")
        if fault == "conflicting_status":
            seg.append("actually it is working fine, no wait, "
                       "yeh kharab hai" if rng.random() < 0.5 else
                       "yeh theek chal raha hai, nahi, band para hai")

        records.append({
            "form_id": f"VF-{i + 1:04d}",
            "report_type": rtype,
            "language": family,
            "transcript": ". ".join(seg) + ".",
            "ground_truth": gt,
            "is_bad": fault is not None,
            "faults": [fault] if fault else [],
        })
    return records
