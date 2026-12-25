# VoiceForm AI — research & uniqueness note

Protocol: `RESEARCH-UNIQUENESS-PROTOCOL.md` (evidence first, no
"nobody can build this" claims). Caveat: competitor rows below are the
well-known prior-art categories for field-data capture and document/
voice AI, described generically from established knowledge of the
field; no live market search was run for this build, so treat
demand/gap scores as reasoned estimates, not audited market data.

## Demand

Utilities, logistics, telecom field ops, and facilities teams across
Pakistan/Gulf run on voice notes because typing structured forms on
site is slow and error-prone — then pay office staff to re-type them,
discovering bad data days later. Voice agents, document AI, and
mobile/offline-first AI are recurring hiring themes; the scarce
combination is multilingual (Roman Urdu) extraction *plus* validation
*plus* offline sync, measured end to end. VoiceForm's angle: catch the
bad form on the phone, in the language the worker actually speaks,
before it reaches the office.

## Competitors / prior art
| Tool / category | What it does well | Where it stops for this use |
|---|---|---|
| Mobile form builders (typed forms, dropdowns, offline sync) | Structured capture, mature sync | Assumes workers will type; slow on site, English-first UIs, no voice, validation is field-format only |
| Speech-to-text APIs | Strong ASR incl. Urdu models | Stop at transcript: no field extraction, no validation, no review routing, Roman Urdu code-switching still weak |
| LLM extraction prompts | Flexible free-text -> JSON | Needs connectivity + per-call cost, non-deterministic, no calibrated confidence, silent on impossible values unless prompted, hard to audit offline |
| Document AI / OCR form parsers | Typed/printed form extraction | Wrong input entirely: these reports are spoken, not written |
| **VoiceForm AI** | Transparent EN/Roman Urdu/mixed extraction (number words, date expressions, negation, conflict detection), per-field confidence + evidence, validation rules routing bad forms to human review with reasons, offline-first queue with conflict flagging, measured per-field F1 + review P/R + language split, 42 tests, runs on-device at 0.107 ms/transcript | Synthetic transcripts; no ASR; lexicon misses paraphrases; gazetteer locations; queue is a simulation, not a shipped app |

Gap statement: no small, dependency-light tool was identified that
combines Roman Urdu voice-report extraction, on-device validation with
human-review routing, and offline-first sync conflict flagging with a
published ground-truth evaluation; form builders don't listen, ASR
doesn't structure, and LLM extraction doesn't run offline or audit
itself.

## Scorecard (/100)
| Criterion | Score | Justification |
|---|---|---|
| Demand evidence /25 | 20 | Voice-note field reporting is the lived workflow for utilities/logistics/facilities in Pakistan/Gulf; re-typing cost and late error discovery are standing pains; voice/mobile AI is a current hiring theme |
| Gap vs existing tools /25 | 18 | Named prior art above; gap is the measured Roman-Urdu extraction + validation + offline package, not a new ASR or NLP theory |
| Real integration depth /20 | 15 | Real extractor/validator/queue + CLI on arbitrary transcripts + mobile report + charts; no ASR front end or shipped PWA yet |
| Measured proof /20 | 17 | Macro F1 0.996, exact-form 93.7%, bad forms caught 45/45 (precision 91.8%), Roman Urdu exact-form 92.6% vs English 96.6%, 300/300 offline sync in order with 25 conflicts flagged; synthetic templated data caps this |
| Ahmad-edge fit /10 | 9 | Voice/mobile AI + Roman Urdu localization + full-stack product sense; scarce combination for Pakistan/Gulf employers |
| **Total** | **79** | Ships (>=70); honestly below the 85 flagship bar because data is synthetic and ASR is upstream — real transcripts + an ASR front end measured end-to-end would earn the remaining points |

## Reviewer attacks, answered
- "F1 0.996 is too good — you generated data your rules already
  know." -> Partly true and stated in the README: templated synthetic
  speech is an upper bound. The dataset deliberately seeds
  out-of-lexicon paraphrases, distractor numbers, inferred asset ids,
  and conflicting statements, which is exactly where the measured
  misses land (status recall 0.969, issue 0.983, severity 0.987).
  The harness re-measures unchanged on real transcripts.
- "Where is the speech recognition?" -> Upstream, honestly out of
  scope for this build; input is transcript text. The roadmap pairs a
  Whisper-class front end and measures audio -> form end to end.
- "Review precision is only 91.8%." -> The 4 false alarms are forms
  with out-of-lexicon severity phrasing routed as "issue without
  severity" — a human glance, not a lost form. Recall on seeded bad
  forms is 45/45; for data quality, that is the right direction to
  err, and both numbers are published.
- "'Kal' handling will misread workers." -> Bare "kal" is read as
  tomorrow at reduced confidence 0.78, "guzra kal" as yesterday;
  the ambiguity is documented as a limitation, not hidden.
- "Offline queue is just a simulation." -> Yes, stated: it proves
  capture-order sync and conflict flagging logic (300/300 in order,
  25 conflicts flagged, none overwritten); the PWA shell is shown in
  `outputs/report.html` and is roadmap work.
