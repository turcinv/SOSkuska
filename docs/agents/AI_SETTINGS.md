# AI Tutor and Settings safeguards

English instructions for development agents, referenced by [AGENTS.md](../../AGENTS.md). Read this file when its routing rule applies. Paths and commands in this file are relative to the repository root.

## AI Tutor safeguards

- tutor_page.py owns locally saved chat; tutor.py builds bounded context and runs daemon jobs; ollama_client.py uses direct standard-library HTTP/HTTPS. Schema 7 persists local conversation/turn snapshots on the Tk thread. Keep explicit server/model ownership and interruption/save-retry states.
- No request on startup/navigation. Connect loads /api/tags; Send streams /api/chat to the visible endpoint. Never automatically attach database records/files or fall back to a cloud service. Endpoint changes require clearing the prior chat. Backend/model processing is determined by the selected server.
- Workers must never call Tk or SQLite; queue events are handled by the main-thread after poll. Hidden updates must not scroll shared pages or alter another screen's draft. Shutdown cancels networking without joining a worker on the UI thread; failed focus saves must still keep the window open.
- Stop sets a cancellation event; nonblocking reads/writes/TLS handshakes poll it at most every100ms. Only the worker may mutate or close sockets/TLS state. Preserve partial text but exclude stopped/failed turns from future context. Keep one task active until its terminal event; do not consume events from an old task as a new answer. System DNS/TCP setup can delay cancellation.
- Prompt max4000 chars, answer max16000, session max12 turns; context max6 complete pairs/24000 chars. Chat waits up to 120 seconds for the first response byte, then uses a 30-second socket idle limit inside a 180-second wall-clock timer. Keep the 30-second connection and model-list timeouts. Bound streamed JSON lines and model lists. A reply with `done_reason: "length"` keeps its partial text and stays out of completed context.
- HTTPS verification stays enabled; reject URL credentials, paths, queries and fragments. Do not follow redirects or use environment HTTP proxies. No authenticated servers or automatic model downloads.
- Tests use loopback FakeOllama, not real downloads/cloud services. Run test_tutor.py and check_tutor.py plus the full suite; model quality/hardware performance is not established by the fixture. CI includes the eighth GUI check. AI Tutor was released in v0.7.0.

## Settings safeguards

- preferences.py validates focus 1–180 minutes, daily goal 1–1440, Ollama URL/model and AI answer language. settings_page.py saves explicitly through Store; schema 6 adds the singleton preferences row and revision. Migration is transactional and must preserve schema 5 content/history; use the frozen schema_v5.sql fixture.
- Never connect on startup, navigation or Settings Save. Use Tutor choices copies into a draft; only Save persists it. UI language applies after restart; AI answer language remains independent. Conversations save separately in the local database.
- Active/paused/unsaved focus sessions retain their original target; next session uses saved duration. Goal changes immediately without changing history. Applying committed settings must not depend on another SQLite read.
- Reject stale revision under the write lock. Failed Save/Reload and navigation preserve drafts, including a failed initial load. Reload needs confirmation when dirty. Invalid saved preferences fall back safely and repair only on explicit Save.
- AI preference changes wait for an idle Tutor. Different servers require New chat when chat exists. Remembering the already-connected server must retain its connection identity and chat isolation. Prefer the saved model when available; never silently substitute an unavailable preferred model. Study-only saves preserve temporary Tutor choices when persisted AI fields are unchanged.
- Changes from another window apply in this window on Save/restart, not live; Save applies the whole loaded form, so AI guards can also apply after reloading another window's changes.
- Run test_preferences.py and check_settings.py with disposable databases; CI includes the ninth native check. English Settings guide lives under docs/; translations are under docs/cs/, docs/sk/, docs/ru/.

- Persistent Settings was released in v0.8.0. Switching servers resolves the saved model preference afresh; a same-server refresh preserves an available manual model choice.

- English-primary documentation with Czech/Slovak/Russian translations was introduced in v0.8.1. Keep published version labels aligned across the app footer, root README, all localized READMEs and changelogs.


## Local history safeguards (v0.12.0)

- Schema 7 adds tutor_conversations/tutor_turns. A chat's endpoint/model are immutable; new owner requires New chat. Opening history never connects. Use the displayed saved owner even before a connection exists. Send stores a pending question before starting HTTP, then terminal reply saves atomically with a conversation revision check. No worker SQLite/Tk calls.
- New chat keeps history; delete confirms and checks revision. Keep drafts on failed writes/reads and same-conversation reload. A terminal save failure retains reply text, blocks Send/history changes and normal Quit until Retry save reply or confirmed Discard unsaved. Discard keeps the next prompt. Quit brings hidden save errors to AI Tutor.
- After a chat deletion commits, remove its history choice and clear any current export options before reloading the history list. If the read fails, let Refresh retry the read while keeping other chats and the prompt draft.
- Normal close saves visible partial text as interrupted. Abrupt crashes can leave pending questions and lose uncheckpointed stream text. Recovery is explicit, confirms that another window may be active and invalidates late writers. Never feed pending/stopped/failed/interrupted text into model context. Validate chunks before enqueue so unsupported controls cannot create an unsaveable reply.
- After a recovery write succeeds, replace the pending status in the transcript and update only the matching history row’s revision. Preserve the current history page and selection, because the saved chat moves in SQLite’s sort order. Keep the pending status visible until a failed write is retried successfully.
- Titles trim after truncation. Backup validation includes text, exact ordered 1–12 turns, pending-only-last/empty-answer and revision = 2*turn_count - pending_last. Preserve both new tables and sequences on backup/restore. Restore accepts current schema 10 only; migrate a separate copy of an older trusted backup via startup before exporting a current backup.
- Run test_tutor_history.py, check_tutor_history.py and affected Tutor/Settings/backup checks. CI includes fourteen native scripts. Keep TUTOR_HISTORY.md and related user guides aligned in all four languages; Local Tutor history was released in v0.12.0; keep published labels aligned.

## Interface language safeguards (v0.13.0)

- Schema 8 adds preferences.ui_language; preserve answer_language, prior revision and all study/chat rows. Frozen schema_v7.sql verifies migration/rollback. Schema-6 initialization must insert only its original columns before the later ALTER; preference saves name columns explicitly.
- Translator is fixed for the process at launch. Settings Save persists the choice but never rebuilds screens, replaces drafts, interrupts a task, changes the global locale or starts networking. UI and AI answer languages are independent. English is the migration/default fallback.
- LocalizedOptionMenu owns a display variable and traces the canonical variable. Translate only known domain choices. Raw subject/history/model names remain opaque; sentinels are explicit empty_text, never inferred from user text. Empty lists remain empty; unknown stale dropdown callbacks are ignored. Remove traces on destroy.
- Use explicit tr boundaries for UI copy, keeping fields such as question/card text, user names, models, paths and CSV headers unmodified. Keep all four catalogs' keys and placeholder format contracts aligned. Unknown technical errors fall back to their original text; do not run machine translation at runtime.
- Run test_localization.py/check_ui_languages.py and full regression checks. CI includes fourteen GUI scripts. Cover all four languages at 1024×700, draft retention, independent answer language, restart persistence, domain IDs, raw sentinel-like names and dropdown trace cleanup. Maintain UI_LANGUAGES.md in all four documentation languages.

## Appearance safeguards (v0.16.0)

Schema 9 adds appearance_mode Light/Dark/System with Dark default. Keep migration/revisions atomic; preserve language/history. Save applies to existing paired-color widgets through appearance.apply_appearance, never by screen reconstruction or I/O. Theme changes must not reset drafts, focus/practice, or an active Tutor request. Linux System deliberately resolves to Light: pinned darkdetect otherwise starts gsettings synchronously at CTk's 30ms polling cadence. Windows/macOS System uses native detection; use only public CTk APIs. Caption/checkmark/disabled-on-primary/placeholder colors have distinct roles; audit contrast on real widget backgrounds. Maintain all four catalogs/guides, frozen startup checks and schema-8 migration fixture. The baseline-testing gate was satisfied by the user on 22 November 2026 and PR #32 merged; retain normal per-PR merge/release authorization for future work.

## Tutor feedback placement

Tutor `set_status` updates both the header and the feedback beside recovery controls. Keep copy-before-discard and other-window interruption warnings visible near their confirmation buttons after scrolling. The model selector needs a full-width row for localized instructions; preserve its canonical value and explicit connection semantics. Geometry changes only reposition existing setup/recovery widgets.

## Completed-question explanation safeguards

Only completed result snapshots may prepare a Tutor draft, identified by `(attempt_id, position)`. Preview and prepare perform no HTTP or chat writes; Send retains the normal persist-before-request path. Reject complete prompts over 4,000 characters without truncation. Capture the exact preview identity in consent callbacks, invalidate it on navigation, and revalidate the completed snapshot before handoff. Require an idle, clean New chat with a literally empty prompt, no unsaved reply and no pending confirmation; preserve all existing work. Reveal the draft only while Tutor still owns that exact content and the shared viewport. `test_question_explanation.py` and `check_question_explanation.py` cover the shortcut; real-model explanation quality remains manual.


Study modes retain the exact v0.25 default prompt for Explain answer, including its length budget. Other modes add explicit prompt instructions. Hint shares only question/choices and omits selected answer, answer key and saved explanation; never attach these via another automatic context path. Mode changes replace the preview and invalidate old Prepare and dropdown callbacks. Mode labels are localized but their values remain canonical. Mode following is model-dependent, not automatic grading; real-model evaluation was deferred by the user on 26 November 2026.

## AI drafting from notes safeguards

Notes leave the machine only on an explicit Generate, to the saved endpoint/model displayed in the panel; never on open, navigation or Save. Saving AI settings refreshes open panels, and Generate refuses (sending nothing) when the current destination differs from the one the label last showed (S27-01). A worker that fails to start clears the busy state (S27-07). Parse only the current `correct_answer` + `wrong_answers` shape and report overlong topics; never accept a model-chosen answer letter (S27-06). The prompt delimits notes as data and asks for facts from the notes only. Requests use the shared `TutorTask` worker (no Tk/SQLite in the worker) with Ollama structured `format`, a 40,000-character reply bound and a 5-minute wall clock; ordinary Tutor payloads must stay free of `format`/`options`. Parse replies into the same canonical rows as CSV import; invalid items are listed and skipped, never silently repaired. A new Generate, Stop, Close or a different deck/subject discards drafts; the same target keeps them across search, refresh and navigation. Save selected uses the existing atomic import (identity/name and duplicate recheck under BEGIN IMMEDIATE) and consumes the batch before any refresh read; refresh failures must never trigger another write. Notes are not persisted. AI preference changes and restore are refused while a generator is busy; app close cancels without joining. Run `tests/test_note_generation.py` and `check_note_generation.py`; real-model quality remains manual.

## Real-model evaluation lessons · 26 November 2026

`tools/evaluate_ai.py` runs the production prompts against a real Ollama model without Tk or a database. See the [evaluation record](design/ai-note-generation/EVALUATION.md). The first run with a 4B model taught three lessons.

- Never let the model choose the answer letter. The question schema asks for `correct_answer` plus three `wrong_answers`, and `answer_position` places the correct answer.
- Repeat the task after the notes and declare embedded instructions to be data. Small models otherwise followed injected text.
- Keep the `note_support` flag as an unticked-by-default warning, not a rejection. Calibrate thresholds on saved real replies, not only fixture text.

Non-default study modes must name the Question text's language explicitly. Keep the exact v0.25 Explain answer prompt unchanged. Re-run the evaluation tool after prompt or schema changes and record results.

## Concise Tutor prompts (v0.33)

The Tutor system prompt asks for the direct answer first, a few short steps and one concrete example, hints one step at a time and quizzes one question at a time; `tests/test_tutor.py` pins those phrases. Explain simply, Give me a hint and Quiz me have tighter instructions (pinned in `tests/test_study_modes.py`); Explain answer stays byte-identical to v0.25. Longer instructions reduce the room left for question text under the 4,000-character prompt bound, so keep mode instructions compact (Quiz me is about 400 characters). A real-model check found the first draft of Quiz me repeating the original question; "a different detail ... its answer must not be a choice above" fixed it (since v0.33.1 "one of the choices listed below", because the choices follow the instructions). Re-run `tools/evaluate_ai.py` after any prompt change and record it in `design/ai-note-generation/EVALUATION.md`.

## Draft quality checks (v0.33)

`parse_generated(kind, text, count, notes, same_language=...)` gives every row `warnings` (codes `weak_support`, `two_questions`, `long_answer`, `missing_numbers`) and, for items with the same `question_key` (fold + spacing, keeping signs and operators; for questions also the correct answer), keeps the copy with fewer warnings and reports the others as "Item n: Same question as item m." After review, `missing_numbers` reads each written number in every plausible way (1 500 / 1,500 / 1500, 2,5 / 2.50) and skips digits glued to letters (CO2), but a changed sign counts; `asks_two_things` needs a question word right after the conjunction (or after one preposition), so articles, lists and relative clauses do not trigger it. The word-support check needs same-language drafts; the number check runs in every language and skips wrong options, which may invent numbers on purpose. `two_questions` exists because a 4B model kept writing "Where … and what …?" cards despite the prompt (2 of 29 cards in both the v0.32.0 and v0.33 runs); it looks for a question word on both sides of a conjunction in the four interface languages. Any warning unticks the draft; the atomic import and review flow are unchanged. Compare evaluation runs with `tools/compare_ai_eval.py`, which recomputes the draft measures from saved items so older runs are scored with the current checks.

## PDF notes in the drafting panel (v0.33)

**Load text from PDF…** only fills the notes editor; it never sends, generates or saves. While the helper runs, the editor, Generate and the PDF button are disabled and Stop cancels the read (a late result is discarded). Existing notes are replaced only after the inline **Replace notes** confirmation. Close, a different target and app close cancel the read like a generation. See DATA_TRANSFER.md for the helper rules; `check_pdf_notes.py` covers the flow in two languages.

The drafting request uses the same first-byte and idle limits as Tutor chat, with a five-minute total deadline. Treat Stop as authoritative until the UI processes the terminal event, including when a finished worker has already queued its result. A failed Tutor Connect worker start leaves the previously displayed connection and controls usable.

## Draft heuristics after the v0.33 review

`question_key` is NFKC + casefold with only spacing, quotes and sentence punctuation removed; never build it with `text_search.fold` (it merged "být"/"byt" and "A ∪ B"/"A ∩ B"). `asks_two_things` groups question words by language (`en`, `cs` for Czech and Slovak, `ru`) and maps each conjunction to its group, so the English article "a" is never the Czech "a"; it skips quoted words, a repeated relative pronoun and a bare final question word paired with a question word right before the conjunction ("who and whom"), and a second sentence ("?" then a capitalised word) counts, while operators such as "a?.b" and "?:" do not. `missing_numbers` treats en and figure dashes as minus, accepts both values after a range dash, offers parts only for lists and dates (two or more separators) and accepts a draft list or date whose parts are all stated and a draft "10.30" only for a stated "10:30" (a decimal made of stated integers, 1.5 vs "1 and 5", still counts). `parse_generated` computes `known_numbers(notes)` once; the range look-back is bounded, because the check runs on the Tk thread. `long_answer(kind, answer, others)` also flags a correct option over 60 characters and more than twice the longest wrong one. `generation_messages` escapes `<notes`/`</notes` inside the notes. `_items` strips a code fence without a regex. Quiz me now says "one of the choices listed below" (the choices follow the instructions); re-run `tools/evaluate_ai.py` after any prompt change.
