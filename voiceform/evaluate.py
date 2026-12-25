"""Evaluation vs ground truth: per-field P/R/F1, exact-form rate,
review-queue precision/recall on seeded bad forms, language split,
and extraction latency. All on the seeded synthetic dataset."""
from __future__ import annotations

import time
from collections import Counter, defaultdict

from .extract import FIELDS, extract_form
from .syncqueue import simulate_offline_day
from .validate import validate_form


def _prf(tp: int, fp: int, fn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) \
        if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4), "f1": round(f1, 4)}


def evaluate(records: list[dict]) -> dict:
    counts = {f: Counter() for f in FIELDS}
    exact = 0
    review_tp = review_fp = review_fn = 0
    by_lang: dict[str, dict] = defaultdict(
        lambda: {"forms": 0, "exact": 0, "fields_correct": 0,
                 "fields_total": 0})
    by_fault: dict[str, dict] = defaultdict(
        lambda: {"forms": 0, "caught": 0})
    route_counts = Counter()
    reason_counts = Counter()
    processed = []
    samples = {"accepted": [], "review": []}

    t0 = time.perf_counter()
    for rec in records:
        extracted = extract_form(rec["transcript"])
        verdict = validate_form(extracted)
        pred, gt = extracted["fields"], rec["ground_truth"]
        route_counts[verdict["route"]] += 1
        for reason in verdict["reasons"]:
            reason_counts[reason.split(" (")[0].split(":")[0]] += 1

        form_exact = True
        lang = by_lang[rec["language"]]
        lang["forms"] += 1
        for field in FIELDS:
            lang["fields_total"] += 1
            if pred[field] == gt[field]:
                lang["fields_correct"] += 1
                if gt[field] is not None:
                    counts[field]["tp"] += 1
            else:
                form_exact = False
                if pred[field] is not None:
                    counts[field]["fp"] += 1
                if gt[field] is not None:
                    counts[field]["fn"] += 1
        if form_exact:
            exact += 1
            lang["exact"] += 1

        routed_review = verdict["route"] == "review"
        if rec["is_bad"] and routed_review:
            review_tp += 1
        elif rec["is_bad"]:
            review_fn += 1
        elif routed_review:
            review_fp += 1
        for fault in rec["faults"]:
            by_fault[fault]["forms"] += 1
            if routed_review:
                by_fault[fault]["caught"] += 1

        processed.append({"form_id": rec["form_id"], "fields": pred,
                          "route": verdict["route"]})
        bucket = samples[verdict["route"]]
        if len(bucket) < 3:
            bucket.append({
                "form_id": rec["form_id"],
                "report_type": rec["report_type"],
                "language": rec["language"],
                "transcript": rec["transcript"],
                "fields": pred,
                "confidence": extracted["confidence"],
                "route": verdict["route"],
                "reasons": verdict["reasons"],
                "seeded_faults": rec["faults"],
            })
    elapsed_ms = (time.perf_counter() - t0) * 1000

    per_field = {f: _prf(counts[f]["tp"], counts[f]["fp"],
                         counts[f]["fn"]) for f in FIELDS}
    macro_f1 = round(sum(v["f1"] for v in per_field.values())
                     / len(per_field), 4)
    bad_total = sum(1 for r in records if r["is_bad"])
    language_split = {
        name: {"forms": v["forms"],
               "exact_form_rate": round(v["exact"] / v["forms"], 4),
               "field_accuracy": round(
                   v["fields_correct"] / v["fields_total"], 4)}
        for name, v in sorted(by_lang.items())}

    return {
        "forms": len(records),
        "per_field": per_field,
        "macro_f1": macro_f1,
        "exact_forms": exact,
        "exact_form_rate": round(exact / len(records), 4),
        "review_queue": {
            "seeded_bad_forms": bad_total,
            "routed_to_review": route_counts["review"],
            "accepted": route_counts["accepted"],
            **_prf(review_tp, review_fp, review_fn),
        },
        "fault_catch_rate": {
            fault: {**v, "rate": round(v["caught"] / v["forms"], 4)
                    if v["forms"] else None}
            for fault, v in sorted(by_fault.items())},
        "language_split": language_split,
        "review_reasons": dict(reason_counts.most_common()),
        "offline_sync": simulate_offline_day(processed),
        "ms_per_transcript": round(elapsed_ms / len(records), 3),
        "samples": samples,
    }
