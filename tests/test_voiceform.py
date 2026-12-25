"""VoiceForm AI tests: extraction (EN/Roman Urdu/mixed), negation,
dates, validation/review routing, offline queue, dataset, evaluation,
and the demo pipeline. Stdlib only; run via tests/run_tests.py."""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from voiceform.cli import run_demo
from voiceform.dataset import generate_dataset
from voiceform.evaluate import evaluate
from voiceform.extract import detect_language, extract_form, \
    parse_number_words
from voiceform.syncqueue import OfflineQueue, simulate_offline_day
from voiceform.validate import validate_form

REF = date(2026, 12, 25)


def fields(text):
    return extract_form(text, reference=REF)["fields"]


# --- number words -------------------------------------------------------
def test_roman_urdu_number_word():
    assert parse_number_words(["pachees", "dabbe"], 0) == (25, 1)


def test_roman_urdu_hundreds():
    assert parse_number_words(["do", "sau", "dabbe"], 0) == (200, 2)


def test_roman_urdu_hundreds_with_remainder():
    assert parse_number_words(["do", "sau", "pachaas"], 0) == (250, 3)


def test_english_compound_number():
    assert parse_number_words(["twenty", "five", "boxes"], 0) == (25, 2)


def test_digit_number():
    assert parse_number_words(["129", "boxes"], 0) == (129, 1)


def test_non_number_returns_none():
    assert parse_number_words(["dabbe"], 0) is None


# --- extraction: English -------------------------------------------------
def test_english_full_form():
    f = fields("Delivery report. asset DLV-4821. at Gulberg. "
               "parcel delivered. no issue found. 40 boxes. "
               "follow up tomorrow. reported by Ahmed Raza.")
    assert f == {"asset_id": "DLV-4821", "status": "delivered",
                 "quantity": 40, "issue_type": "none",
                 "severity": "none", "location": "Gulberg",
                 "followup_date": "2026-12-26",
                 "person_name": "Ahmed Raza"}


def test_english_faulty_with_issue():
    f = fields("Meter check report. asset MTR-2210. at Saddar. "
               "it is faulty. wiring fault found. high severity. "
               "30 meters checked.")
    assert f["status"] == "faulty"
    assert f["issue_type"] == "wiring"
    assert f["severity"] == "high"
    assert f["quantity"] == 30


# --- extraction: Roman Urdu ----------------------------------------------
def test_roman_urdu_full_form():
    f = fields("Meter check ki report hai. MTR-2210 wala. "
               "G-11 mein hai. yeh kharab hai. bijli ka masla hai. "
               "masla bohat zyada hai. pachaas meter check kiye. "
               "kal follow up karna hai. mera naam Bilal Hussain hai.")
    assert f["asset_id"] == "MTR-2210"
    assert f["status"] == "faulty"
    assert f["issue_type"] == "wiring"
    assert f["severity"] == "high"
    assert f["quantity"] == 50
    assert f["location"] == "G-11"
    assert f["followup_date"] == "2026-12-26"
    assert f["person_name"] == "Bilal Hussain"


def test_roman_urdu_negation():
    f = fields("Site inspection ki report hai. SITE-1102 wala. "
               "Bani Gala mein hai. koi masla nahi hai.")
    assert f["issue_type"] == "none"
    assert f["severity"] == "none"
    assert f["status"] == "ok"


def test_english_negation():
    f = fields("asset AST-9001 at Clifton, no problem at all")
    assert f["issue_type"] == "none"
    assert f["severity"] == "none"


def test_mixed_language_form():
    f = fields("Delivery report. DLV-3311 wala. Johar Town mein hai. "
               "samaan pohcha diya hai. items missing in the carton. "
               "low severity. pachees dabbe.")
    assert f["status"] == "delivered"
    assert f["issue_type"] == "missing_items"
    assert f["quantity"] == 25


def test_inferred_asset_prefix_lower_confidence():
    e = extract_form("meter number 4821 at Saddar, it is working fine")
    assert e["fields"]["asset_id"] == "MTR-4821"
    assert e["confidence"]["asset_id"] < 0.9


def test_missing_fields_are_none_not_invented():
    f = fields("yeh kharab hai")
    assert f["asset_id"] is None
    assert f["quantity"] is None
    assert f["person_name"] is None


def test_distractor_gate_number_not_quantity():
    f = fields("asset DLV-6179 at Faisalabad. entry from gate number 6. "
               "parcel delivered. 129 boxes.")
    assert f["quantity"] == 129


def test_longest_location_wins():
    assert fields("asset SITE-1 at G-11 Markaz")["location"] \
        == "G-11 Markaz"


# --- dates ----------------------------------------------------------------
def test_kal_is_tomorrow():
    assert fields("kal follow up karna hai")["followup_date"] \
        == "2026-12-26"


def test_guzra_kal_is_yesterday_not_tomorrow():
    assert fields("guzra kal follow up tha")["followup_date"] \
        == "2026-12-24"


def test_parso_is_plus_two():
    assert fields("parso follow up hai")["followup_date"] \
        == "2026-12-27"


def test_agle_haftay_is_plus_seven():
    assert fields("agle haftay follow up hai")["followup_date"] \
        == "2027-01-01"


def test_n_din_baad_number_word():
    assert fields("paanch din baad follow up hai")["followup_date"] \
        == "2026-12-30"


def test_explicit_december_date():
    assert fields("follow up on 28 december")["followup_date"] \
        == "2026-12-28"


def test_aaj_is_reference_date():
    assert fields("aaj follow up karna hai")["followup_date"] \
        == "2026-12-25"


# --- language detection ----------------------------------------------------
def test_detect_roman_urdu():
    assert detect_language("yeh kharab hai aur masla bhi hai") \
        == "roman_urdu"


def test_detect_english():
    assert detect_language("the status is pending, follow up tomorrow") \
        == "english"


# --- validation / review routing -------------------------------------------
def _verdict(text):
    return validate_form(extract_form(text, reference=REF), reference=REF)


def test_clean_form_accepted():
    v = _verdict("asset MTR-2210 at Saddar. it is working fine. "
                 "no issue found. 30 meters checked.")
    assert v["route"] == "accepted" and v["reasons"] == []


def test_missing_asset_routes_to_review():
    v = _verdict("at Saddar. it is faulty. wiring fault found. "
                 "high severity.")
    assert v["route"] == "review"
    assert any("asset_id" in r for r in v["reasons"])


def test_impossible_quantity_routes_to_review():
    v = _verdict("asset DLV-1 at Saddar. parcel delivered. "
                 "45000 boxes.")
    assert v["route"] == "review"
    assert any("impossible quantity" in r for r in v["reasons"])


def test_past_date_routes_to_review():
    v = _verdict("asset MTR-2210 at Saddar. it is faulty. "
                 "guzra kal follow up tha.")
    assert v["route"] == "review"
    assert any("past" in r for r in v["reasons"])


def test_conflicting_status_flagged_and_reviewed():
    e = extract_form("asset MTR-2210 at Saddar. it is working fine. "
                     "yeh kharab hai.", reference=REF)
    assert "conflicting_status" in e["flags"]
    assert e["fields"]["status"] is None
    assert validate_form(e, reference=REF)["route"] == "review"


def test_critical_but_ok_is_conflict():
    v = _verdict("asset AST-9 at Clifton. it is working fine. "
                 "overheating observed. critical severity.")
    assert v["route"] == "review"


def test_issue_without_severity_reviewed():
    v = _verdict("asset AST-9 at Clifton. it is faulty. "
                 "paani leak ho raha hai.")
    assert v["route"] == "review"
    assert any("severity" in r for r in v["reasons"])


# --- offline queue ----------------------------------------------------------
def test_offline_queue_syncs_in_capture_order():
    q = OfflineQueue()
    for i in range(5):
        q.capture(f"VF-{i}", {"asset_id": f"MTR-{i}", "status": "ok"},
                  "accepted")
    assert q.pending == 5
    synced = q.sync()
    assert [r["form_id"] for r in synced] == [f"VF-{i}" for i in range(5)]
    assert q.pending == 0


def test_offline_conflict_flagged_not_overwritten():
    q = OfflineQueue()
    q.capture("VF-1", {"asset_id": "MTR-7", "status": "ok"}, "accepted")
    q.capture("VF-2", {"asset_id": "MTR-7", "status": "faulty"},
              "accepted")
    synced = q.sync()
    assert synced[0]["conflict"] is None
    assert synced[1]["conflict"] is not None
    assert synced[0]["fields"]["status"] == "ok"


def test_same_status_repeat_is_not_conflict():
    q = OfflineQueue()
    q.capture("VF-1", {"asset_id": "MTR-7", "status": "ok"}, "accepted")
    q.capture("VF-2", {"asset_id": "MTR-7", "status": "ok"}, "accepted")
    assert all(r["conflict"] is None for r in q.sync())


# --- dataset + evaluation ----------------------------------------------------
def test_dataset_is_deterministic_and_sized():
    a, b = generate_dataset(), generate_dataset()
    assert a == b and len(a) == 300


def test_dataset_bad_form_share():
    records = generate_dataset()
    bad = [r for r in records if r["is_bad"]]
    assert len(bad) == 45
    assert {r["faults"][0] for r in bad} == {
        "missing_asset", "missing_status", "impossible_quantity",
        "past_date", "conflicting_status"}


def test_dataset_covers_languages_and_types():
    records = generate_dataset()
    assert {r["language"] for r in records} == {
        "english", "roman_urdu", "mixed"}
    assert {r["report_type"] for r in records} == {
        "site_inspection", "delivery", "meter_check", "maintenance"}


def test_evaluation_headline_metrics():
    result = evaluate(generate_dataset())
    assert result["macro_f1"] > 0.95
    assert result["exact_form_rate"] > 0.85
    assert result["review_queue"]["recall"] == 1.0
    assert result["review_queue"]["precision"] > 0.8
    assert result["offline_sync"]["order_preserved"] is True
    assert result["offline_sync"]["synced"] == 300
    assert result["ms_per_transcript"] < 50


def test_evaluation_language_split_present():
    result = evaluate(generate_dataset())
    for lang in ("english", "roman_urdu", "mixed"):
        assert result["language_split"][lang]["forms"] > 50
        assert result["language_split"][lang]["field_accuracy"] > 0.95


def test_simulate_offline_day_counts():
    records = [{"form_id": f"VF-{i}",
                "fields": {"asset_id": f"MTR-{i % 3}",
                            "status": "ok" if i % 2 else "faulty"},
                "route": "accepted"} for i in range(30)]
    out = simulate_offline_day(records, batch_size=10)
    assert out["captured"] == out["synced"] == 30
    assert out["pending_after"] == 0
    assert out["conflicts_flagged"] > 0


# --- demo pipeline ------------------------------------------------------------
def test_demo_writes_all_outputs(tmp_path):
    report = run_demo(out_dir=tmp_path)
    for name in ("measured.json", "report.json", "report.md",
                 "report.html", "field_f1_chart.png",
                 "language_chart.png", "review_queue_chart.png",
                 "cli_output.png"):
        assert (tmp_path / name).exists(), name
    measured = json.loads((tmp_path / "measured.json").read_text())
    assert measured["forms"] == 300
    assert "SYNTHETIC" in measured["data"]
    assert report["macro_f1"] == measured["macro_f1"]
    html_text = (tmp_path / "report.html").read_text()
    assert "phone" in html_text and "synthetic" in html_text.lower()
