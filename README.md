# VoiceForm AI — voice note to validated inspection form (Roman Urdu aware)

A field worker finishes a meter check, delivery, site inspection, or
maintenance visit and leaves a voice note the way people actually talk:
*"MTR-2210 wala, G-11 mein hai, yeh kharab hai, bijli ka masla hai,
masla bohat zyada hai, pachaas meter check kiye, kal follow up karna
hai."* VoiceForm AI turns that transcript into a structured form —
asset, status, quantity, issue, severity, location, follow-up date,
reporter — with a confidence and evidence phrase per field, validates
it on the phone, and routes bad forms (missing asset, impossible
quantity, past follow-up date, conflicting status) to a human-review
queue **before they reach the office**. Forms captured without signal
wait in an offline queue and sync in capture order; same-asset status
conflicts are flagged, never silently overwritten.

> **Honest data statement.** Evaluation uses **300 seeded synthetic
> transcripts** (English / Roman Urdu / mixed; no real worker, site, or
> customer). **Speech-to-text is upstream and out of scope** — input is
> transcript text, so real-world accuracy also depends on the ASR
> engine feeding it. ~15% of forms carry a seeded fault so the review
> queue is measured, not asserted. Templated synthetic speech is
> cleaner than real voice notes; treat the numbers as an upper bound
> for the extraction layer, with the harness ready for real transcripts.

## Problem

Field teams in Pakistan and the Gulf report by voice note because
typing forms on site is slow — but office staff then re-type every note
into a system, and errors (wrong asset, 45,000 boxes, a follow-up date
in the past, "working fine… actually faulty") are discovered days
later, if at all. Generic form/OCR tools assume typed English.
VoiceForm is built for how these reports actually sound: Roman Urdu
number words (*pachees dabbe* = 25 boxes, *do sau* = 200), date
expressions (*kal*, *parso*, *agle haftay*, *paanch din baad* — and
*guzra kal* correctly read as yesterday, not tomorrow), severity words
in both languages, and negation (*koi masla nahi* = no issue, severity
none) — with every extraction auditable.

## Method

1. **Extract** (transparent rules, `voiceform/lexicon.py` +
   `voiceform/extract.py`): asset id (explicit `MTR-2210` or inferred
   from "meter number 2210" at lower confidence), status with
   positive-vs-faulty conflict detection, quantity as digits or
   English/Roman Urdu number words next to a unit (distractor numbers
   like "gate number 6" are ignored), issue type, severity (strongest
   first), gazetteer location (longest match), follow-up date resolved
   against a reference date, reporter name. Negation is checked first
   so "koi masla nahi" cannot become an issue. A field the transcript
   does not state stays `None` — never invented.
2. **Validate + route** (`voiceform/validate.py`): missing mandatory
   fields (asset/status/location), low confidence, impossible quantity
   (> 1000), past follow-up date, conflicting status, critical severity
   with an all-well status, issue without severity. Any rule firing
   routes the form to human review with plain-language reasons.
3. **Offline-first queue** (`voiceform/syncqueue.py`): capture on the
   phone in order, sync in order when connectivity returns, flag
   same-asset status conflicts instead of overwriting.
4. **Evaluate** (`voiceform/evaluate.py`): per-field precision/recall/F1
   vs ground truth, exact-form rate, review-queue precision/recall on
   the seeded bad forms, per-language split, ms/transcript.

## Architecture

```mermaid
flowchart LR
    A[Voice note] --> B[Speech-to-text - upstream, not in scope]
    B --> C[Transcript EN / Roman Urdu / mixed]
    C --> D[Extract 8 fields + confidence + evidence]
    D --> E{Validate}
    E -->|clean| F[Accepted form]
    E -->|bad / low confidence| G[Human-review queue with reasons]
    F --> H[Offline queue on phone]
    G --> H
    H -->|signal returns| I[Sync in capture order, conflicts flagged]
    J[300 synthetic transcripts + ground truth] --> C
    I --> K[Per-field F1, exact-form, review P/R, language split]
```

## Screenshots (real run output)

![Per-field extraction F1](outputs/field_f1_chart.png)

![Exact-form rate by language](outputs/language_chart.png)

![Bad forms caught before the office](outputs/review_queue_chart.png)

![CLI demo output](outputs/cli_output.png)

A mobile PWA-style report (phone-frame form cards, offline queue,
metrics) is generated at `outputs/report.html`.

## Measured results (synthetic transcripts, seed 20261225)

300 transcripts — 118 English, 108 Roman Urdu, 74 mixed — across site
inspection, delivery, meter check, and maintenance, with 45 seeded bad
forms (9 each: missing asset, missing status, impossible quantity,
past date, conflicting status). Reference date 2026-12-25.

| Field | Precision | Recall | F1 |
|---|---|---|---|
| asset_id | 1.000 | 1.000 | 1.000 |
| status | 1.000 | 0.969 | 0.984 |
| quantity | 1.000 | 1.000 | 1.000 |
| issue_type | 1.000 | 0.983 | 0.992 |
| severity | 1.000 | 0.987 | 0.993 |
| location | 1.000 | 1.000 | 1.000 |
| followup_date | 0.995 | 0.995 | 0.995 |
| person_name | 1.000 | 1.000 | 1.000 |

Headline results, stated plainly:

- **Macro field F1 0.996, exact-form rate 93.7% (281/300)** — every one
  of the 8 fields correct, including correctly-absent fields. The
  misses are deliberate: out-of-lexicon paraphrases seeded into the
  data ("paani tapak raha hai" for leakage) and conflicting-status
  forms where the honest answer is "ask a human", not a guess.
- **Bad forms caught before the office: 45/45 (review recall 100%,
  precision 91.8%)** — every seeded fault type caught 9/9. The 4
  false alarms are forms whose severity was phrased outside the
  lexicon, routed to review as "issue without severity": the safe
  direction to be wrong.
- **Roman Urdu holds up**: exact-form 92.6% Roman Urdu vs 96.6%
  English, 90.5% mixed; field accuracy 99.1% / 99.6% / 98.8%. The
  language workers actually speak is a first-class input, measured.
- **Offline sync**: 300/300 forms synced in capture order, 25
  same-asset status conflicts flagged for a human instead of silently
  overwriting the earlier report.
- **0.107 ms per transcript** (extract + validate, this machine) — the
  whole pipeline runs comfortably on the phone, offline.

## Run it

Windows (PowerShell):

```powershell
git clone https://github.com/AhmadFarazKha/voiceform-ai
cd voiceform-ai
py -m pip install -r requirements.txt
py scripts\run_demo.py
py -m voiceform extract "MTR-2210 wala, G-11 mein hai, yeh kharab hai, bijli ka masla hai, pachaas meter check kiye, kal follow up karna hai."
py tests\run_tests.py
```

Linux / macOS:

```bash
git clone https://github.com/AhmadFarazKha/voiceform-ai
cd voiceform-ai
python3 -m pip install -r requirements.txt
python3 scripts/run_demo.py
python3 -m voiceform extract "MTR-2210 wala, G-11 mein hai, yeh kharab hai, bijli ka masla hai, pachaas meter check kiye, kal follow up karna hai."
python3 tests/run_tests.py
```

`run_demo.py` regenerates everything in `outputs/` (`measured.json`,
`report.json`, `report.md`, `report.html`, three charts,
`cli_output.png`). Pure Python stdlib + Pillow for charts; no API keys.
42 tests, also runnable under pytest.

## Limitations (stated, not hidden)

- Synthetic templated transcripts are cleaner than real voice notes:
  no ASR errors, no mid-sentence self-corrections beyond the seeded
  conflicts, no background-noise truncations. Real accuracy will be
  lower; the evaluation harness is built to re-measure on real
  transcripts unchanged.
- Rule/lexicon extraction misses paraphrases outside the lexicon
  (measured above: that is exactly where issue/severity recall goes).
  Production should pair it with a learned extractor and keep the
  validation/review layer as the safety net.
- Location and reporter matching use a gazetteer/name list; unseen
  places and names need the list extended or a fuzzy matcher.
- "Kal" is genuinely ambiguous (tomorrow/yesterday); VoiceForm reads
  bare "kal" as tomorrow at reduced confidence (0.78) and only
  "guzra kal" as yesterday — a worker meaning yesterday with bare
  "kal" would be misread, and the confidence says so.
- The offline queue is a simulation of capture/sync ordering and
  conflict flagging, not a shipped mobile app; `report.html` shows the
  intended PWA form factor.

## Roadmap

- Whisper-class ASR front end with Roman Urdu fine-tuning, measured
  end-to-end (audio -> form), not transcript -> form.
- Learned sequence-labelling extractor trained on reviewed forms,
  with the rule layer as fallback and the same review routing.
- Real PWA: installable, IndexedDB queue, background sync, photo
  attachment per form.
- Per-asset history: flag quantity/status jumps against the asset's
  own past reports, not just fixed plausibility limits.

## Author

**Ahmad Faraz Khan** — Senior Full-Stack AI Engineer, Islamabad,
Pakistan. Open to AI Engineer / ML Engineer / Full-Stack AI roles —
remote worldwide, and in Islamabad, Rawalpindi and across Pakistan.

## License

MIT. Synthetic transcripts only; no real worker or site data is
included.
