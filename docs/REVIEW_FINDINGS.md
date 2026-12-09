# Astra 6.2 main-branch findings

[English](REVIEW_FINDINGS.md) · [Čeština](cs/REVIEW_FINDINGS.md) · [Slovenčina](sk/REVIEW_FINDINGS.md) · [Русский](ru/REVIEW_FINDINGS.md)

Recorded from the Astra 6.2 low-effort review of v0.18.0 at `252acc588700e46f0df5f76c9a31879104924fa2`. Keep this file as the resolution record; change a status only after its fix is verified. Fix branch: `fix/main-review-findings`. No merge or release is authorized by this record.

| ID | Priority | Status | Finding | Required behavior |
| --- | --- | --- | --- | --- |
| A62-01 | P2 | Released in v0.18.1 | An older subject form silently overwrites another window’s description or exam-date changes. | Compare the original editable snapshot under the write lock; preserve the rejected draft. |
| A62-02 | P2 | Released in v0.18.1 | A pending question-delete confirmation removes a question edited in another window. The topic path has the same confirmation pattern. | Recheck the displayed snapshot atomically before deleting; changed content requires a new confirmation. |
| A62-03 | P2 | Released in v0.18.1 | Returning to the same subject’s question bank loses an unfinished question draft. | Preserve the active editor, original identity and draft when revisiting the same subject. |
| A62-04 | P3 | Released in v0.18.1 | A backup failure banner remains after another window successfully creates today’s backup. | Reconcile a newer success receipt and clear only the superseded failure indicators. |

## Resolution and validation

All four findings were fixed on `fix/main-review-findings`, merged through [PR #38](https://github.com/turcinv/SOSkuska/pull/38) and released in [v0.18.1](https://github.com/turcinv/SOSkuska/releases/tag/v0.18.1). This file remains the resolution and validation record.

Local Docker/Xvfb: **306 unit tests** (two platform skips), **18 GUI scripts** passed. Independent Sol review at medium effort found no remaining blockers. Native hardware/manual acceptance remains separate.

- A62-01: `test_subject_draft_does_not_overwrite_concurrent_description_or_exam`; `check_state_fixes.py`.
- A62-02: `test_question_deletion_requires_reconfirmation_after_changed_answers`, `test_topic_rename_invalidates_delete_warning_without_removing_questions`, `test_disappearing_record_clears_old_confirmation_and_does_not_retry_delete`; `check_state_fixes.py`.
- A62-03: `check_state_fixes.py` — new/edit drafts, initial read retry, topic rename/deletion/recreation, explicit cancel and subject switching.
- A62-04: `test_real_external_worker_success_reconciles_failed_window`, `test_older_or_invalid_receipt_does_not_clear_unresolved_failure`; `check_scheduled_backups.py`.

[Unit tests](../tests/test_review_findings.py) · [GUI state checks](../soskuska/check_state_fixes.py) · [Backup GUI checks](../soskuska/check_scheduled_backups.py).


## Full main review · 26 November 2026 · Astra 6.2 medium

`main` · v0.26.0 · `db38e08802058480bbed250c16eeffc23bad143b`

| ID | Priority | Status | Finding | Reproduction / location | Required behavior |
| --- | --- | --- | --- | --- | --- |
| A62-05 | P2 | Released in v0.26.1 | A stale deck editor silently restores the old description when saving a title after another window saved a new description. | `flashcard_page.py:291`, `storage.py:713`. Open Edit deck, save a changed description from another Store/window, then change only the original title and press Save: both succeed; the newer description is lost. | Compare the original editable deck snapshot under the write lock; retain the rejected draft. |
| A62-06 | P2 | Released in v0.26.1 | A stale topic rename form silently replaces a newer rename from another window. | `question_bank.py:284`, `storage.py:402`. Open Rename topic, rename elsewhere, then Save from the original form: the later database name is overwritten without a conflict warning. | Compare the original topic identity/name atomically before saving; retain the rejected draft. |
| A62-07 | P3 | Released in v0.26.1 | A restored flashcard with an accepted non-UTC timestamp can be hidden or rejected despite already being due. | `storage.py:687,811,823`, `flashcard_page.py:388`. Store a due time five minutes ago encoded as `+10:00`, then back up, validate, restore and reopen: due queue is empty and rating says the card is not due. | Compare parsed instants consistently in deck counts, queues, UI checks and rating validation. |
| A62-08 | P3 | Released in v0.26.1 | Statistics drops a restored completion whose accepted UTC offset includes seconds. | `study_statistics.py:42,45`, `backup_validation.py:28`. Restore a completion encoded with `+03:00:07`: history counts 1; All time Statistics counts 0 because SQLite date parsing returns NULL. | Align Statistics timestamp parsing with the accepted backup/history domain for practice and reviews. |
| A62-09 | P3 | Released in v0.26.1 | Restore instructions in Tutor history and UI language guides still claim schema 9. | `docs/TUTOR_HISTORY.md:31`, `docs/UI_LANGUAGES.md:13` and all translations; `backup.py:102` requires schema 10. | Correct present-tense restore requirements in all four languages while preserving historical migration descriptions. |

Existing exact-commit CI passed all five jobs: 322 unit tests on each platform and all 23 Linux GUI scripts. Targeted disposable-data probes reproduced both stale forms through actual Save buttons in Docker/Xvfb and both timestamp cases through backup validation, restore and reopening; the parent independently repeated those probes. Timestamp findings require accepted encodings different from ordinary app UTC writes. Broader source coverage included runtime, storage/migrations, study flows, Tutor/modes, preferences, transfers, CI/Windows packaging and documentation. These are findings, not fixes; application code is unchanged. Real-model testing remains deferred, and native hardware/manual platform acceptance was not performed.


## Resolution on the fix branch

A62-05 and A62-06 compare original editable snapshots under BEGIN IMMEDIATE. Conflict warnings keep drafts; reloading is explicit. Committed deck saves consume their write before display refresh, disable the saved form and expose read-only Refresh deck retry, including after an external edit. A62-07 uses exact integer UTC microseconds for due counts/ordering and aware datetime comparisons for ratings/review. A62-08 shares local-day parsing with history and keeps all report reads in one transaction, without rewriting timestamps or changing schema 10. Accepted extreme dates remain queryable and render with a bounded fallback when the host cannot convert local time. A62-09 corrects present-tense restore requirements in all eight guides.

Focused verification: eight cases in `tests/test_astra026_fixes.py` (also checked in three time zones), existing Statistics regressions, and `check_astra026_fixes.py` in Docker/Xvfb across four languages at 100/150% startup scaling. These checks cover preserved external changes/drafts, explicit reload, failed postcommit refresh, immutable restored rows, due ordering and offsets with seconds. Full-suite and hosted evidence is recorded in the fix PR. No merge or release is authorized by this record; real-model and native hardware/manual testing remain deferred.


## Release record · v0.26.1

A62-05–A62-09 were merged through PR #62 and released in v0.26.1. Independent Sol medium review passed; 330 unit tests (two Linux platform skips), all 24 container GUI scripts and all five feature CI jobs passed. Original reviewed commit and reproduction evidence above remain historical. Real-model and manual platform acceptance remain deferred.

## Repository review · 27 November 2026 · Sol (codex backend)

Read-only review of `main` at `b1591d7` (v0.31.1) requested from a different model family. It ran on the Kiro Crew `codex` backend, but the spawn receipt named `claude-sonnet-5.5`, so the model family is not confirmed. The report was cut off after finding 7. Each finding below was checked against the code by reading it; the reviewer's own two-Store reproductions were not re-run. Status changes only after a fix is verified.

| ID | Priority | Status | Finding | Required behavior |
| --- | --- | --- | --- | --- |
| S27-01 | P2 | Released in v0.31.2 | An open AI-drafting panel keeps showing the old server/model after Settings change; Generate refreshes the label and sends the notes in the same click. | Refresh open panels when AI settings change; if the destination differs from the one shown, require another click. |
| S27-02 | P2 | Released in v0.31.2 | Discarding (and finishing) a practice test ignores answers saved by another window after the confirmation opened. | Compare an answer revision under `BEGIN IMMEDIATE`; on conflict keep the test and ask again. |
| S27-03 | P2 | Released in v0.31.2 | Subject and deck deletion confirmations compare names and counts only; replacing a card keeps the count and the old confirmation deletes the replacement. | Confirm against child identities/revisions (or a content revision) for both cascades. |
| S27-04 | P3 | Released in v0.31.2 | Saving a card commits before the deck refresh; if the refresh fails, Save stays enabled and a second click updates again and resets the schedule twice. | Use the post-commit refresh-only retry pattern. |
| S27-05 | P3 | Released in v0.31.2 | MCP clips answer options to 300 characters although authoring allows 500, so distinct options can look identical. | Return whole options within the response budget; consider an exact-ID question lookup. |
| S27-06 | P3 | Released in v0.31.2 | The note parser still accepts the legacy model-chosen answer letter and silently truncates overlong topics. | Require the current shape; report overlong topics as validation errors. |
| S27-07 | P3 | Released in v0.31.2 | If the drafting worker thread fails to start, the panel stays busy and blocks AI settings changes and restore. | Catch the start failure, clear the task and show an error. |

### Resolution · branch `fix/review-s27`

All seven were fixed with regression coverage: `tests/test_review_s27.py` (S27-02, S27-03, S27-05), `tests/test_note_generation.py` (S27-06), `tests/test_mcp_server.py` (exact lookup), and GUI checks in `check_note_generation.py` (S27-01, S27-07), `check_flashcards.py` (S27-04) and `check_practice.py` (S27-02 UI). Reverting each fix made its test fail (11 of 11 mutants killed). Linux container: 393 unit tests (two platform skips) and all 26 GUI scripts passed.

Re-review of `8fbaea9` on the codex backend: S27-01 and S27-04 to S27-07 verified. Two follow-ups were fixed: when the reload after a practice conflict fails, the page now keeps its controls locked and shows a reload error instead of claiming current answers are shown; exact-ID lookups return a `version` (keyed per server process, so it cannot be used to test candidate answers) that Quiz me compares before scoring. Two suggestions were declined by design: an answer changed A → B → A, or a card edited and then restored, still matches its confirmation, because confirmations compare the content the user saw, not edit history. What gets deleted is exactly what was shown, and a revision counter would need a schema change.

## v0.33 review · 2 December 2026 · Opus and Sonnet subagents

Six read-only reviewers (three Opus, three Sonnet) covered v0.32.0..v0.33.1: storage and practice, UI and runtime, AI drafting, PDF and helpers, docs and translations, and test effectiveness (undo-the-fix runs in a separate worktree). Same model family as the per-step reviews; no cross-model review was possible. Each finding below was reproduced or traced in code before it was recorded. Not fixed: an unmeasured study-today query cost and a double label-wrap rule in the Tutor header.

| ID | Priority | Status | Finding | Fix |
| --- | --- | --- | --- | --- |
| R33-01 | P2 | Released in v0.33.1 | The exam suggestion opens another subject's question bank and drops its open question, topic or AI drafts. | Refuse while that bank has an open form or drafts; say so there. |
| R33-02 | P2 | Released in v0.33.1 | A 32 KB PDF decompressed to 735 MB in the reader (2.75 GB for 128 KB). | Cap pypdf's decoded stream output (8 MB). |
| R33-03 | P2 | Released in v0.33.1 | The PDF reader checks its limit only between pages and keeps running after the app is gone. | A watchdog returns the pages read at 45 s and exits when the parent is gone. |
| R33-04 | P2 | Released in v0.33.1 | The duplicate-draft key ignores accents and symbols, so different questions merge and one is dropped. | NFKC + casefold; ignore only spacing, quotes and sentence punctuation. |
| R33-05 | P2 | Released in v0.33.1 | A fenced model reply backtracks for seconds to hours on a long run of spaces, on the Tk thread. | Strip the fence without a regex. |
| R33-06 | P3 | Released in v0.33.1 | "Asks two things" flags the English article "a", relative clauses and quoted words, and misses some cs/sk/ru forms and two question marks. | Language groups, relative-pronoun and quote handling, more prepositions and question words. |
| R33-07 | P3 | Released in v0.33.1 | A dropped minus sign and part of a decimal pass the number check; en dashes, dates and times are misread. | Offer parts only for lists and dates; read en dashes and ranges; accept a date or time whose parts are stated. |
| R33-08 | P3 | Released in v0.33.1 | The exam shortcut writes the setup message over a result or a read error; a confirmed Submit of a test submitted elsewhere says "Result saved". | Write only on a visible, successfully read setup; raise PracticeCompletedError for a confirmed Submit. |
| R33-09 | P3 | Released in v0.33.1 | PDF helper edge cases: FIFO blocks, no text before a limit says "scanned", non-object helper output stalls polling, notes can close their fence. | Regular-file check, own message, JSON-object check, escaped fence. |
| R33-10 | P3 | Released in v0.33.1 | Translations: English button names in cs/sk/ru guides, cs/sk plural after 2–4, wrong Dashboard name, undocumented 7-day limit. | Localized labels and neutral number phrases; document the limit. |

Regression tests: `tests/test_v033_review.py`, plus GUI checks in `check_question_bank.py` (original edit snapshot after Cancel) and `check_study_today.py` (exam shortcut keeps another subject's draft).

## Full repository review · 2 December 2026 · Opus subagents

`main` · v0.33.1 · `4a0957a` · branch `fix/review-f52`

Nine read-only Opus reviewers each covered one unit of the whole repository: Store and domain rules; backup, restore and locks; imports and helper processes; shell and lifecycle; study pages; background panels; AI, network and MCP; presentation and translations; CI, packaging and tools. Documentation labels were checked by script against `APP_VERSION` and the schema version. Same model family throughout; no cross-model review was requested. Baseline before the review: 466 unit tests and all 32 GUI script runs passed in the Linux container.

Every P2 below was reproduced by the reviewer and run again by the lead session, on disposable databases or in the Linux container (Tk 8.6). Two carry a limit: for F52-08 the failing reads after restore were run, but the startup failure they imply is a code trace (`app.py:138` → `:516`); for F52-09 the 30-second cut-off was run against a loopback server, while the assumption that a real Ollama sends no headers before its first token was not checked. P3 findings were run where a probe is named in the reviewer's notes and otherwise rest on the code path. Nothing was run on native macOS, Tk 9 or Windows, and no real model was used. No finding reached P1. These are findings, not fixes: application code is unchanged at this commit, and the undo-the-fix runs planned for this review have not been done yet. No merge or release is authorized by this record.

| ID | Priority | Status | Finding | Required behavior |
| --- | --- | --- | --- | --- |
| F52-01 | P2 | Released in v0.33.2 | Ctrl+K, the search shortcut, first runs Tk's built-in "delete to end of line" in the focused entry or text box (`app.py:127`); the cut text cannot be undone. | Handle the shortcut before the built-in binding in entries and text boxes; keep the text. |
| F52-02 | P2 | Released in v0.33.2 | In Flashcards, + New card, Edit, Delete → Cancel, Study due or Edit deck in the same deck discard its AI drafts and stop a running generation (`flashcard_page.py:94`). | Keep drafts while the same deck stays open, or refuse the action as the Dashboard shortcut does. |
| F52-03 | P2 | Released in v0.33.2 | The Flashcards header buttons All decks and Review history destroy an open card or deck form without asking, although Refresh refuses (`flashcard_page.py:67`). | Give them the same draft guard as Refresh. |
| F52-04 | P2 | Released in v0.33.2 | In My Subjects, Delete on another subject hides the open edit form and clears its snapshot; Cancel does not restore it (`subjects.py:146`). | Starting a deletion never clears an open editor, as in the question bank. |
| F52-05 | P2 | Released in v0.33.2 | In the question bank, + New topic or Rename topic hides an open question draft; Cancel does not bring it back and + New question blanks it (`question_bank.py:263`). | Keep the question form, or restore it when the topic form closes. |
| F52-06 | P2 | Released in v0.33.2 | Create your first subject on the Dashboard clears an open new-subject draft (`app.py:922`). | Reuse the Add subject guard: never call `show_form` over an open draft. |
| F52-07 | P2 | Released in v0.33.2 | An 8.5 KB PDF that calls one form XObject repeatedly takes the PDF helper to 1 GB in 5 seconds and past 4 GB before the watchdog; each stream stays under the 8 MB cap (`pdf_text.py:26`). | Bound form invocations and the text built per page; keep what was read. |
| F52-08 | P2 | Released in v0.33.2 | Backup validation accepts a padded exam date and unbounded session seconds. A hand-edited backup with either is restored, and the Dashboard reads then raise (`backup_validation.py`). | Decided on 2 December: reject only what breaks reads. A non-canonical exam date and session seconds above 10^9 are refused; names and texts with extra spaces stay accepted, as since the focus-recovery review. A database that already holds a padded exam date from an earlier restore is not repaired. |
| F52-09 | P2 | Released in v0.33.2 | The 30-second socket limit also bounds the wait for the first response byte, so the 300-second drafting limit and the 180-second Tutor limit cannot apply before the stream starts (`ollama_client.py:93,184`). | Wait up to 120 seconds for the first byte within the total request limit, and keep the 30-second idle limit thereafter. |
| F52-10 | P2 | Released in v0.33.2 | Topic and subject names in dropdowns go through reverse translation: a topic named "Exam questions" is shown as "Topic: Exam otázek" in Czech, Slovak and Russian. The saved value is correct (`localization_widgets.py:25`). | Build these labels with explicit placeholders; never pass user names to the pattern fallback. |
| F52-11 | P2 | Released in v0.33.2 | The CSV wrong-header message and Ollama HTTP errors are built by concatenation, match no catalog pattern and stay English (`csv_import.py:84`, `ollama_client.py:213`). | Use placeholder keys in all four catalogs; remove the dead fragment keys. |
| F52-12 | P3 | Open | Failed reads leave no retry: moving to the Dashboard raises with `refresh_pending` unset; subject and question lists are destroyed before they are read; a failed refresh after a committed save shows no message (`app.py:722,774`, `subjects.py:133,178`, `question_bank.py:423`). No write is repeated. | Read before destroying; catch the error, show a notice and schedule the read retry. |
| F52-13 | P3 | Open | Opening another question's editor while a read fails silently sets the open question's topic to No topic; Save then drops the topic (`question_bank.py:307`). | Read first, then change form state; report the error. |
| F52-14 | P3 | Released in v0.33.2 | After a committed card deletion, a failed deck read leaves the confirmation panel with a dead Confirm button and no word that the card was deleted (`flashcard_page.py:446`). | Replace the confirmation once the delete commits; say so. |
| F52-15 | P3 | Released in v0.33.2 | After a failed Statistics load caused by a period change, the selector names the new period over the old report (`statistics_page.py:26`). Not run. | Restore the period of the report on screen. |
| F52-16 | P3 | Released in v0.33.2 | `create_topic` and `create_question` validate outside the write lock: a concurrent delete gives "topic name already exists" or a raw `IntegrityError` (`storage.py:432,488`). | Validate and insert under `BEGIN IMMEDIATE`. |
| F52-17 | P3 | Released in v0.33.2 | Saved Tutor conversations are ordered by raw `updated_at` text, the remaining case of A62-07/08 (`storage.py:268`). | Order by `study_utc_key`. |
| F52-18 | P3 | Released in v0.33.2 | Opening a current-schema database always takes the write lock and rewrites the file; a reader held for five seconds makes the launch fail with "database is locked" (`storage.py:122`). | Take the write lock only when a migration is needed. |
| F52-19 | P3 | Released in v0.33.2 | Restored counters have no upper bound: at the maximum, Settings Save raises `OverflowError`, a rated card's revision or review count becomes a float and later backups of that database are rejected, and an ID sequence makes the next insert fail (`backup_validation.py`). | The preferences revision, card revision and review count, and saved ID sequences above 2^62 are refused. A revision copied into review history is never incremented and is not bounded. |
| F52-20 | P3 | Open | A backup or restore that times out inside an SQL statement reports "interrupted" instead of the timeout message (`backup.py:54`). | Report the timeout message. |
| F52-21 | P3 | Open | On Windows a destination ending in a dot or space can pass `protect_path` for a companion file that does not exist yet (`backup.py:34`). Not run. | Normalize or reject such names. |
| F52-22 | P3 | Open | Lease errors mislead: an unwritable folder raises a raw `PermissionError`, every lock error says "close other windows", startup reports only database and value errors, and the MCP server returns a generic tool error (`database_lock.py:12,36`, `app.py:1214`, `mcp_server.py:59`). | Map only "busy" to that message; report the rest for what it is. |
| F52-23 | P3 | Open | Daily backups to a volume without hard links fail every day with "check the folder and free space"; the schedule guide does not state the requirement (`backup.py:63`). Not run. | Document it in four languages or add a no-overwrite fallback. |
| F52-24 | P3 | Open | On Windows the schedule panel's unlocked plan read can collide with the helper's receipt replace (`automatic_backup.py:80`). Not run. | Retry the replace briefly or read under the plan lease. |
| F52-25 | P3 | Open | One control character anywhere in a CSV rejects the whole file with no record number (`csv_import.py:66`, `flashcard_csv_import.py:39`). | Let the per-record check name the record. |
| F52-26 | P3 | Open | `WorkerJob` raises `ValueError`, not the documented `OSError`, for an argument containing NUL; names may contain NUL (`worker_job.py:17`). | Raise the documented error; reject control characters in names. |
| F52-27 | P3 | Open | Backup and schedule panels unpack helper output without checking its shape; a scalar leaves `busy` set and Quit refused. The CSV panel's poll stops for good if `complete()` raises. The real helpers do not produce such output (`backup_panel.py:171`, `scheduled_backups.py:117`, `csv_import_panel.py:199`). R33-09 fixed this only in `WorkerJob`. | Check the shape; always re-arm the poll. |
| F52-28 | P3 | Released in v0.33.2 | Tutor Connect does not handle a thread that fails to start; Connect, Send, AI settings and restore stay blocked (`tutor_page.py:224`). Same class as S27-07. | Clear the task and show an error. |
| F52-29 | P3 | Open | A failed first read of the backup schedule is never retried, and the first Reload asks to replace a draft that does not exist (`scheduled_backups.py:48`). | Treat a missing baseline as not dirty. |
| F52-30 | P3 | Released in v0.33.2 | Stop racing with a finished drafting request still shows drafts (`ai_generation_panel.py:433`). Not run. | Treat a result that arrives after Stop as stopped. |
| F52-31 | P3 | Open | `csv_import_panel.py:78` reaches into CustomTkinter's private canvas outside `scrolling.py`. | Use the scrolling adapter. |
| F52-32 | P3 | Open | Closing from another page while a manual backup runs shows nothing; the message goes to the hidden Settings status (`app.py:1181`). | Show it in the root notice, as the schedule branch does. |
| F52-33 | P3 | Released in v0.33.2 | A reply that ends with `done_reason: "length"` is saved as complete and reused as context (`ollama_client.py:294`). | Treat it as a cut-off reply. |
| F52-34 | P3 | Open | Drafting sends no `num_ctx`; with a small default context long notes may push out the instructions (`note_generation.py:24`). Not run. | Send a context size or cap notes by estimated tokens. |
| F52-35 | P3 | Open | Draft checks: a year followed by a three-digit count is read as one number, and Russian "а" is not treated as a conjunction (`note_generation.py:109,208`). R33-06 is incomplete for Russian. | Offer the space-separated parts; add the conjunction. |
| F52-36 | P3 | Open | MCP: the resource turns busy, missing and schema errors into a generic resource error, an id beyond 64 bits becomes "internal error", and Quiz me is offered under `--no-answers` although it needs answers (`mcp_server.py:164,180`). | Raise clear errors; do not offer the prompt. |
| F52-37 | P3 | Open | The notes fence escape misses full-width, Cyrillic and zero-width look-alikes of the closing tag (`note_generation.py:91`). Effect on a model not run. | Normalize before matching or use a per-request tag. |
| F52-38 | P3 | Released in v0.34.1 | Two translated messages name buttons by their English labels ("Use Tutor choices", "Connect"). R33-10 fixed the guides, not the catalogs. | Use the localized labels. |
| F52-39 | P3 | Open | Counts use one noun form, so Czech, Slovak and Russian read wrongly after 2–4 and 21–24 ("3 témat", "21 вопросов"). | Use neutral count phrasing. |
| F52-40 | P3 | Open | The Czech exam badge shows "ČER" for both June and July (`app.py:517`). | Use distinct abbreviations. |
| F52-41 | P3 | Released in v0.33.2 | `tools/compare_ai_eval.py` calls `long_answer` without the wrong options, so it never counts long answers for questions. Recorded evaluation runs are unaffected. | Pass the wrong options. |
| F52-42 | P3 | Open | CI: `tools/` is never compiled; the GUI job's 10 minutes include an unbounded apt step (two older `main` runs were cancelled there); a new push cancels a running `main` build; the Windows bundle is built on an older Python patch level than Linux tests (`ci.yml`). | Compile `tools`; bound the apt step; do not cancel `main`; record the gap. |
| F52-43 | P3 | Open | Windows bundle evidence: licence notices are copied only if present and never checked, the report names no commit, digest or versions, and callback errors in the windowed app are invisible to the check (`build_windows.py:30`, `check_windows_bundle.py`). Bundle contents not inspected. | Fail on missing notices; record commit, digest and versions. |
| F52-44 | P3 | Open | Unpinned build inputs (Pillow range, transitive packages, hooks, base image) let a re-run of the same commit produce a different bundle. | Constrain the build or record `pip freeze`. |
| F52-45 | P3 | Open | The MCP sample-database guard compares paths exactly; another letter case or a subfolder of the data folder passes. The normal database is still refused (`make_mcp_acceptance_db.py:42`). | Compare case-insensitively and refuse the whole folder. |
| F52-46 | P3 | Released in v0.33.2 | `.codegraph/`, `.claude/`, `.agent/` and `*.db` are not in the repository `.gitignore`. | Add them. |
| F52-47 | P3 | Open | Guides state old values as current in all four languages: "Schema remains 8", "Current schema is 9", "Published version is v0.18.1", checklist "targets v0.19.0"; the Czech, Slovak and Russian session lessons lack four English sections; three guides contain one developer's machine paths. | Align with the code; add the sections; use neutral paths. |
| F52-48 | P3 | Open | Split from F52-08. A restored question or card whose text has extra spaces is not recognized as a duplicate by CSV import, which matches the stored text exactly (`storage.py:510,882`). Backup validation keeps accepting such text by the 2 December decision. | Compare trimmed text in the import's duplicate check. |

### Resolution · branch `fix/review-f52`

This part grows as fixes land; a status above changes only after its fix is verified.

F52-08 and F52-19 are fixed in `backup_validation.py`, with regression tests in `tests/test_review_f52.py`. A first, stricter version of F52-08 also refused names and texts that were not in their saved form. It broke `test_accepted_backup_subject_spacing_survives_focus_snapshot` in `tests/test_focus.py`, which requires a double-spaced subject name to stay accepted, and it would have made a database that already holds such a name unable to restore its own new backups. The narrower rule was then chosen: refuse only what breaks reads. The tests cover both sides: a padded exam date, overflowing session seconds and counters at the integer limit are refused; padded names and texts, a 24-hour session, large usable counters and every frozen schema fixture after migration are still accepted. Removing each new check in turn made its own test fail. The three new refusal messages have keys in all four interface catalogs, and a test fails if one is missing. Local macOS run: 476 unit tests passed (12 skipped without the optional MCP SDK). The container suite and GUI scripts have not been run again for these changes.

The original Opus mutation run reported 106 trials on `cee0359`: 74 caught, 31 survived and one equivalent. The continuation caught 21 targeted reversals of the fixes above. Three previously surviving mutations now fail the strengthened tests for unfinished Statistics attempts, persistent database lease files and model-supplied answer positions.

F52-07 bounds the text collected and XObject draws on a page. An interrupted page keeps the extracted text. F52-09 separates the first byte (up to 120 seconds) from subsequent socket reads (30 seconds), within the original request limit. F52-11 localizes CSV header errors and HTTP status messages while preserving technical details. F52-33 leaves a length-limited reply incomplete. Tutor keeps the received text and the drafting panel suggests asking for fewer items.

- Ctrl+K focuses search without deleting text. Subject, question, deck and card editors keep their drafts when the affected buttons are used. AI drafting survives work in the same deck (F52-01–06).
- Topic and subject dropdowns keep saved names verbatim. Statistics keeps the visible report's period during a failed load and retries the requested period. A committed card deletion offers a read-only refresh (F52-10, F52-14–15).
- Topic and question creation check relationships under the write lock. Opening a database at the current schema needs no write lock. Tutor history sorts exact instants across time zones (F52-16–18).
- Tutor Connect recovers from a worker that fails to start. Stop discards even queued AI drafts. The evaluation tool checks relative option lengths and Git ignores local agent metadata and database files (F52-28, F52-30, F52-41, F52-46).

Continuation verification on Linux: 487 unit tests with two platform skips, and all 32 GUI scripts under Xvfb. The local test server exercised Ollama protocol handling. Native macOS GUI, Tk 9 input, Windows and a real Ollama model remain unverified. Sol 6.2 reviewed `3b16262`. The follow-up closes the editor after deletion of the edited subject, gives drafting its own length-limit feedback, and focuses the active deck search with Ctrl/Cmd+K.

The 22 fixes in this batch were merged through [PR #101](https://github.com/turcinv/SOSkuska/pull/101) and released in v0.33.2. The table tracks the remaining P3 findings.
