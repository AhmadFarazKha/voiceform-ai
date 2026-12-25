# VoiceForm AI - measured report (synthetic data)

Seeded synthetic transcripts: 300 (English / Roman Urdu / mixed). Speech-to-text is upstream; input here is transcript text. No real worker or site data.

- Macro field F1: **0.996**
- Exact-form rate: **93.7%** (281/300)
- Bad forms caught in review queue: **45/45** (recall 100.0%, precision 91.8%)
- Extraction+validation: **0.10 ms/transcript**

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

| Language | Forms | Exact-form | Field accuracy |
|---|---|---|---|
| english | 118 | 96.6% | 99.6% |
| mixed | 74 | 90.5% | 98.8% |
| roman_urdu | 108 | 92.6% | 99.1% |

Offline queue simulation: 300 captured, 300 synced in order (order preserved: True), 25 same-asset status conflicts flagged instead of overwritten.
