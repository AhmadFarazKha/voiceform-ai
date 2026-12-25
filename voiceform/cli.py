"""CLI: `python -m voiceform demo` (full synthetic evaluation) and
`python -m voiceform extract "transcript text"` (one auditable form)."""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .dataset import generate_dataset
from .evaluate import evaluate
from .extract import extract_form
from .validate import validate_form
from .visualize import (cli_capture, field_f1_chart, language_chart,
                        review_queue_chart)

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = ROOT / "outputs"
SEED = 20261225


def _report_md(r: dict) -> str:
    rq = r["review_queue"]
    lines = [
        "# VoiceForm AI - measured report (synthetic data)",
        "",
        f"Seeded synthetic transcripts: {r['forms']} "
        f"(English / Roman Urdu / mixed). Speech-to-text is upstream; "
        "input here is transcript text. No real worker or site data.",
        "",
        f"- Macro field F1: **{r['macro_f1']:.3f}**",
        f"- Exact-form rate: **{r['exact_form_rate']:.1%}** "
        f"({r['exact_forms']}/{r['forms']})",
        f"- Bad forms caught in review queue: **{rq['tp']}/"
        f"{rq['seeded_bad_forms']}** "
        f"(recall {rq['recall']:.1%}, precision {rq['precision']:.1%})",
        f"- Extraction+validation: **{r['ms_per_transcript']:.2f} "
        "ms/transcript**",
        "",
        "| Field | Precision | Recall | F1 |",
        "|---|---|---|---|",
    ]
    for name, v in r["per_field"].items():
        lines.append(f"| {name} | {v['precision']:.3f} | "
                     f"{v['recall']:.3f} | {v['f1']:.3f} |")
    lines += ["", "| Language | Forms | Exact-form | Field accuracy |",
              "|---|---|---|---|"]
    for name, v in r["language_split"].items():
        lines.append(f"| {name} | {v['forms']} | "
                     f"{v['exact_form_rate']:.1%} | "
                     f"{v['field_accuracy']:.1%} |")
    sync = r["offline_sync"]
    lines += ["",
              f"Offline queue simulation: {sync['captured']} captured, "
              f"{sync['synced']} synced in order "
              f"(order preserved: {sync['order_preserved']}), "
              f"{sync['conflicts_flagged']} same-asset status "
              "conflicts flagged instead of overwritten.",
              ""]
    return "\n".join(lines)


def _phone_card(sample: dict) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>"
        f"{html.escape(str(v)) if v is not None else '—'}</td>"
        f"<td>{sample['confidence'][k]:.2f}</td></tr>"
        for k, v in sample["fields"].items())
    badge = "review" if sample["route"] == "review" else "accepted"
    reasons = "".join(f"<li>{html.escape(x)}</li>"
                      for x in sample["reasons"])
    return f"""<div class="phone">
  <div class="notch"></div>
  <h3>VoiceForm <span class="badge {badge}">{badge}</span></h3>
  <p class="meta">{sample['form_id']} · {sample['report_type']} ·
  {sample['language']}</p>
  <p class="transcript">“{html.escape(sample['transcript'])}”</p>
  <table>{rows}</table>
  {f'<ul class="reasons">{reasons}</ul>' if reasons else ''}
</div>"""


def _report_html(r: dict) -> str:
    rq, sync = r["review_queue"], r["offline_sync"]
    cards = "".join(_phone_card(s)
                    for s in r["samples"]["accepted"][:2]
                    + r["samples"]["review"][:2])
    field_rows = "".join(
        f"<tr><td>{k}</td><td>{v['precision']:.3f}</td>"
        f"<td>{v['recall']:.3f}</td><td>{v['f1']:.3f}</td></tr>"
        for k, v in r["per_field"].items())
    queue_rows = "".join(
        f"<tr><td>{i + 1}</td><td>queued offline</td>"
        f"<td>syncs in capture order</td></tr>" for i in range(3))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>VoiceForm AI - mobile report (synthetic)</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0f141c;color:#eef2f6;
margin:0;padding:24px}}
h1{{font-size:26px}} .sub{{color:#aeb9c4;max-width:760px}}
.stats{{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0}}
.stat{{background:#1a222e;border:1px solid #2b3646;border-radius:14px;
padding:14px 18px;min-width:150px}}
.stat b{{font-size:24px;display:block;color:#4ade80}}
.phones{{display:flex;gap:18px;flex-wrap:wrap}}
.phone{{width:300px;background:#141b25;border:2px solid #334155;
border-radius:34px;padding:18px 16px 22px;box-shadow:0 12px 32px #0008}}
.notch{{width:110px;height:6px;background:#334155;border-radius:4px;
margin:0 auto 12px}}
.phone h3{{margin:4px 0}} .meta{{color:#93a4b5;font-size:12px}}
.transcript{{background:#0f141c;border-radius:10px;padding:10px;
font-size:13px;line-height:1.45}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
td,th{{padding:5px 6px;border-bottom:1px solid #263142;text-align:left}}
.badge{{font-size:11px;padding:3px 9px;border-radius:99px;vertical-align:2px}}
.accepted{{background:#14532d;color:#86efac}}
.review{{background:#713f12;color:#fde68a}}
.reasons{{color:#fbbf24;font-size:12px;padding-left:18px}}
section{{max-width:860px;margin-top:28px}}
</style></head><body>
<h1>VoiceForm AI — voice note to validated form</h1>
<p class="sub">Mobile PWA-style report from a real run on
<b>seeded synthetic transcripts</b> (English / Roman Urdu / mixed).
Speech-to-text is upstream; VoiceForm starts from the transcript and
catches bad forms on the phone, before they reach the office.</p>
<div class="stats">
<div class="stat"><b>{r['macro_f1']:.3f}</b>macro field F1</div>
<div class="stat"><b>{r['exact_form_rate']:.1%}</b>exact-form rate</div>
<div class="stat"><b>{rq['tp']}/{rq['seeded_bad_forms']}</b>
bad forms caught</div>
<div class="stat"><b>{r['ms_per_transcript']:.2f} ms</b>
per transcript</div>
<div class="stat"><b>{sync['synced']}/{sync['captured']}</b>
offline forms synced in order</div>
</div>
<div class="phones">{cards}</div>
<section><h2>Per-field precision / recall / F1</h2>
<table><tr><th>Field</th><th>Precision</th><th>Recall</th><th>F1</th></tr>
{field_rows}</table></section>
<section><h2>Offline queue</h2>
<p class="sub">Forms captured without signal wait on the phone and sync
in capture order when connectivity returns. In this run
{sync['conflicts_flagged']} same-asset status conflicts were flagged
for a human instead of silently overwriting the earlier report.</p>
<table>{queue_rows}</table></section>
</body></html>"""


def run_demo(out_dir: Path = OUTPUTS, seed: int = SEED) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    records = generate_dataset(seed=seed, n=300)
    result = evaluate(records)
    rq, sync = result["review_queue"], result["offline_sync"]
    report = {
        "project": "VoiceForm AI",
        "data": "SYNTHETIC seeded transcripts (no real worker/site "
                "data); speech-to-text is upstream, input is "
                "transcript text",
        "seed": seed,
        "reference_date": "2026-12-25",
        **result,
    }
    (out_dir / "measured.json").write_text(json.dumps(report, indent=2))
    (out_dir / "report.json").write_text(json.dumps(report, indent=2))
    (out_dir / "report.md").write_text(_report_md(report))
    (out_dir / "report.html").write_text(_report_html(report))
    field_f1_chart(result["per_field"]).save(
        out_dir / "field_f1_chart.png")
    language_chart(result["language_split"]).save(
        out_dir / "language_chart.png")
    review_queue_chart(rq, result["fault_catch_rate"]).save(
        out_dir / "review_queue_chart.png")

    lines = [
        "$ python scripts/run_demo.py",
        f"VoiceForm AI - {result['forms']} synthetic transcripts "
        "(EN / Roman Urdu / mixed)",
        f"  macro field F1 {result['macro_f1']:.3f}   "
        f"exact-form {result['exact_form_rate']:.1%}",
        f"  bad forms caught {rq['tp']}/{rq['seeded_bad_forms']} "
        f"(recall {rq['recall']:.1%}, precision {rq['precision']:.1%})",
        "  language exact-form: " + "  ".join(
            f"{k} {v['exact_form_rate']:.1%}"
            for k, v in result["language_split"].items()),
        f"  offline sync {sync['synced']}/{sync['captured']} in order, "
        f"{sync['conflicts_flagged']} conflicts flagged",
        f"  {result['ms_per_transcript']:.2f} ms/transcript "
        "(extract + validate)",
        "  outputs: measured.json report.md report.html + 3 charts",
    ]
    cli_capture(lines).save(out_dir / "cli_output.png")
    print("\n".join(lines))
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="voiceform")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="run the full synthetic evaluation")
    p_extract = sub.add_parser("extract", help="one transcript -> form")
    p_extract.add_argument("text")
    args = parser.parse_args(argv)
    if args.command == "demo":
        run_demo()
    else:
        extracted = extract_form(args.text)
        print(json.dumps({**extracted,
                          "validation": validate_form(extracted)},
                         indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
