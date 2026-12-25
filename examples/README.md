# Examples

Three synthetic transcripts and the exact form VoiceForm extracts from
each (regenerate with `python -m voiceform extract "<transcript>"`):

- `sample_roman_urdu.json` -> `sample_roman_urdu_form.json`
  (Roman Urdu meter check, faulty + wiring, quantity as number word)
- `sample_english.json` -> `sample_english_form.json`
  (clean English delivery, accepted)
- `sample_bad_form_review.json` -> `sample_bad_form_review_form.json`
  (missing asset id, impossible quantity, past follow-up date:
  routed to human review with reasons, before it reaches the office)
