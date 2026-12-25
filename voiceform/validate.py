"""Validation + human-review routing.

The point of VoiceForm is not just extraction: a bad form must be
caught on the phone, before it reaches the office. Every rule that
fires adds a plain-language reason and routes the form to a human.
"""
from __future__ import annotations

from datetime import date

from .extract import REFERENCE_DATE

MANDATORY = ["asset_id", "status", "location"]
MAX_PLAUSIBLE_QUANTITY = 1000
LOW_CONFIDENCE = 0.75


def validate_form(extracted: dict,
                  reference: date = REFERENCE_DATE) -> dict:
    """Return {route: 'accepted'|'review', reasons: [...]}."""
    fields = extracted["fields"]
    conf = extracted["confidence"]
    reasons: list[str] = []

    for name in MANDATORY:
        if fields.get(name) is None:
            reasons.append(f"missing mandatory field: {name}")
        elif conf.get(name, 0) < LOW_CONFIDENCE:
            reasons.append(
                f"low confidence {name} ({conf[name]:.2f})")

    if "conflicting_status" in extracted.get("flags", []):
        reasons.append("conflicting status statements in transcript")

    qty = fields.get("quantity")
    if qty is not None and (qty < 0 or qty > MAX_PLAUSIBLE_QUANTITY):
        reasons.append(
            f"impossible quantity {qty} (plausible max "
            f"{MAX_PLAUSIBLE_QUANTITY})")
    if qty == 0 and fields.get("status") == "delivered":
        reasons.append("quantity 0 but status is delivered")

    follow = fields.get("followup_date")
    if follow:
        try:
            if date.fromisoformat(follow) < reference:
                reasons.append(f"follow-up date {follow} is in the past")
        except ValueError:
            reasons.append(f"unparseable follow-up date {follow}")

    if fields.get("severity") == "critical" \
            and fields.get("status") in ("ok", "completed", "delivered"):
        reasons.append("critical severity but status says all is well")
    if fields.get("issue_type") == "none" \
            and fields.get("severity") in ("high", "critical"):
        reasons.append("no issue reported but severity is high/critical")
    if fields.get("issue_type") not in (None, "none") \
            and fields.get("severity") is None:
        reasons.append("issue reported without a severity")

    return {"route": "review" if reasons else "accepted",
            "reasons": reasons}
