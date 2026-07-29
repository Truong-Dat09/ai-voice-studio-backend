# AI Voice Studio Backend 7.0.0 — Sprints 44–53

## Voice Studio production foundation

1. Speaking style domain: neutral, narration, conversation, news, podcast, audiobook, advertisement.
2. Emotion controls: neutral, happy, sad, angry, excited, calm, serious.
3. Advanced tuning: pitch, stability, similarity boost, style intensity and speaker boost.
4. Pause profiles for short, sentence and long pauses.
5. Pronunciation dictionary CRUD.
6. Priority-based pronunciation rules with literal, whole-word and regex matching.
7. Pronunciation preview API before synthesis.
8. Advanced Voice Studio profile CRUD with one default profile per user.
9. Immutable job voice configuration snapshots for reproducible queued jobs.
10. Engine readiness API and pipeline propagation of advanced tuning.

New tables are created automatically in development:

- `pronunciation_dictionaries`
- `pronunciation_rules`
- `voice_studio_profiles`
- `job_voice_configurations`
