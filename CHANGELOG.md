# Changelog

[English](CHANGELOG.md) · [Čeština](docs/cs/CHANGELOG.md) · [Slovenčina](docs/sk/CHANGELOG.md) · [Русский](docs/ru/CHANGELOG.md)

## Unreleased

- Style fenced code in AI Study Studio with a monospaced font, a distinct background, and wrapping for long lines.

- Fold connection settings in AI Study Studio and add a shortcut to review the latest test with mistakes.

- Mochi offers study tips on the Dashboard and timely encouragement during focus sessions.

- Mochi celebrates a perfect practice test or encourages you to retry missed questions.

- Mochi suggests a topic to practise based on your recent test results and opens practice setup for it.

## 0.37.0 — 2027-01-01

- Align tab headings, line icons, theme colors, and spacing across the app.

- Keep the selected sidebar highlight aligned with its icon and label after layout changes.

- Add subtle hover and press colors to study buttons, sidebar navigation, and confirmation actions.

- Add custom Mochi illustrations to empty study screens in light and dark mode.

- Compare each subject’s share of saved focus time and practice accuracy in Statistics.

- Flip the flashcard on Reveal answer, then highlight the answer in lavender and enable ratings.

- The Knowledge Map marks each topic as all correct or with mistakes, counts both for every subject and fits more topics on the screen. Opening a topic keeps it in place and briefly outlines its results.

- Give sidebar tabs a brief lavender highlight as pages switch. Reselecting a tab keeps its view mounted.

- Make daily focus time easier to compare in Statistics and select any day to see its exact activity.

- Choose a study subject in AI Study Studio to answer with excerpts from its saved materials.

- Open linked flashcard decks from Knowledge Map topics and assign a topic in Edit deck. Schema 12 adds optional deck-to-topic links. Existing decks start without a topic, and backups from schemas 10 and 11 can still be restored.

- Filter the Knowledge Map to topics with wrong or unanswered questions.

## 0.36.0 — 2026-12-28

- Search for a topic or subject in the Knowledge Map and jump straight to its node.

- Add an Open questions shortcut to Knowledge Map topics.

- Show the Knowledge Map as a connected graph with collapsible subject branches and selectable topic details.

- Add an Animate Mochi setting. Existing databases default to on, and backups from schema 10 can still be restored.

- Mochi gives a brief celebration after a saved focus session and sleeps during the break.

## 0.35.0 — 2026-12-17

- After deleting a chat, its replies can no longer be selected for flashcard export even if the history list fails to refresh. Opening a saved card preserves unsubmitted search text in Flashcards.

- Open a practice test setup for a topic directly from the knowledge map.

- Save an editable flashcard from a completed AI chat reply, even from saved history offline.

- Open the destination deck directly from the oral-exam card confirmation.

- Open Focus Room for a quieter view of the study timer with Mochi, a progress ring and a five-minute break after a saved full session.

- Statistics adds a knowledge map with per-topic correct, wrong and unanswered counts and a shortcut to the latest relevant test with mistakes.

- Save an editable flashcard to a chosen deck from Mochi’s oral-exam feedback.

- Mochi’s oral-exam feedback now gives a clear assessment for complete, partial, incorrect or uncertain answers. Uncertain assessments direct you to the answer from the question bank.

- AI Study Studio adds an **Oral exam** with up to three questions from a selected subject. Write answers in your own words and get feedback from the selected Ollama model on what was right, what was missing and what to review. Exam practice stays in the current window.

## 0.34.1 — 2026-12-09

- AI Study Studio updates the transcript after saving a reply as interrupted, including after a save retry. The interrupted chat can be deleted without refreshing history. Settings and AI draft messages use the labels shown in the selected interface language (F52-38).

## 0.34.0 — 2026-12-08

- AI Tutor is now **AI Study Studio**, with a lavender-accented workspace, visual feedback from Mochi, distinct question and reply formatting, and quick actions for drafting study questions.

## 0.33.2 — 2026-12-02

- Restore validation refuses exam dates and counters that would break reads or later saves (F52-08, F52-19).
- PDF notes keep the text already read when a page reaches the extraction limit (F52-07).
- Ollama chat and drafting wait up to 120 seconds for the first response byte, keep a 30-second idle timeout thereafter, and treat replies cut off at the model output limit as incomplete (F52-09, F52-33).
- Question CSV header errors and Ollama HTTP errors are translated (F52-11).
- Ctrl+K focuses search without deleting text. Subject, question, deck and card editors keep their drafts when the affected buttons are used. AI drafting survives work in the same deck (F52-01–06).
- Topic and subject dropdowns keep saved names verbatim. Statistics keeps the visible report's period during a failed load and retries the requested period. A committed card deletion offers a read-only refresh (F52-10, F52-14–15).
- Topic and question creation check relationships under the write lock. Opening a database at the current schema needs no write lock. Tutor history sorts exact instants across time zones (F52-16–18).
- Tutor Connect recovers from a worker that fails to start. Stop discards even queued AI drafts. The evaluation tool checks relative option lengths and Git ignores local agent metadata and database files (F52-28, F52-30, F52-41, F52-46).

## 0.33.1 — 2026-12-02

- Review fixes for v0.33 (independent review of 2 December 2026, [record](docs/REVIEW_FINDINGS.md)):
  - The Dashboard's exam suggestion no longer opens another subject's question bank over an open question, topic or AI draft there; it asks you to save or cancel first.
  - Load text from PDF limits decompressed page content, so a small hostile PDF cannot use gigabytes of memory. The reader returns the pages read so far after 45 seconds, and it stops when the app is gone.
  - AI drafts: two drafts count as the same question only when they match apart from case, spacing, quotes and punctuation; accents and symbols now count ("byt"/"být", "A ∪ B"/"A ∩ B"). The "asks two things" check no longer flags the English article "a", relative clauses or quoted words, and now catches more Czech, Slovak and Russian forms and two question marks. A dropped minus sign is flagged, and en dashes, dates and times are read correctly. A correct option much longer than the wrong ones is marked as long. Notes cannot close the block that marks them as data.
  - Practice: the exam shortcut no longer writes over a result or a read error, and submitting a test another window already submitted shows that window's saved result with a notice.
  - Czech, Slovak and Russian guides use the translated button names; "2–4 days" phrases are grammatical; "Practice" uses US spelling.

## 0.33.0 — 2026-12-02

- Fixes: cancelling a question or topic deletion keeps the open editor and its draft; the deck view, its Study due button and the deck list show the same uncapped card and due counts (a study session still reviews up to 100 cards); search everywhere ignores accents and case, so "cesky" finds "Český" (subjects, questions, flashcards and the MCP server, as Help already did); a practice test submitted in another window now shows its saved result instead of an error. Schema remains 10.
- Consistent page layout: every page now opens with the same header card (title, status line, actions), and forms use shared fields, bordered text boxes, drop-downs and red confirmation buttons for deletions and restore. Colours, behaviour and saved data are unchanged.
- Dashboard: a more compact focus room (smaller clock and scene, subject picker and Start Studying on one row in wider windows, checklist items side by side), so your subjects appear higher. Each screen highlights only its main action, for example Start Studying on the Dashboard, Resume test while a test is unfinished, and Study due on decks with due cards; other buttons use the outlined style. The Subjects summary tile is now translated.
- What to study today: the Dashboard suggests up to three things, each with its reason and an Open button: the deck with most due flashcards, the mistakes in your last test and preparation for your nearest exam (first when it is three days away or less). It only reads your saved data. [In-app Help](docs/IN_APP_HELP.md) describes it.
- Retry wrong questions: a test result with wrong or unanswered questions can start a new test with only those questions (shuffled, same time limit, saved snapshots, so it also works after the original questions were edited or deleted). The original result stays unchanged in history. [Practice history](docs/PRACTICE_HISTORY.md).
- AI Tutor: shorter answers with the direct answer first and one concrete example; hints give only the next step and wait; Quiz me asks exactly one new question about a different detail and waits for your answer. The Explain answer study mode keeps its v0.25 prompt. Measured with a local model on the same evaluation set before and after (see the evaluation record).
- AI drafts from notes: the prompts ask for one fact per flashcard and exactly one unambiguous correct answer per question. A draft asking the same question as an earlier one (ignoring case, accents and punctuation) is skipped and listed. Drafts that ask two things at once, have a long answer or contain numbers that are not in your notes are marked ⚠ and start unticked, in every language. Review before saving is unchanged. `tools/compare_ai_eval.py` compares two evaluation runs.
- AI drafts from notes: **Load text from PDF…** puts the text of a PDF into the notes box (up to 12,000 characters, asking before it replaces existing notes). It reads text-layer PDFs only, without OCR, refuses password-protected files and files over 20 MiB, and runs in a separate helper process; nothing is sent until Generate. New required dependency: `pypdf==7.1.1`.

## 0.32.0 — 2026-11-27

- In-app Help: a **?** button beside Settings in the sidebar and F1 (Cmd+? on a Mac) open offline guides to every page in English, Czech, Slovak or Russian. Help opens on the topic for the page in use, has accent-insensitive search (Ctrl/Cmd+K, Esc) and links to the page it describes. It is built on first use, reads only bundled files and never writes data. [Guide](docs/IN_APP_HELP.md). Schema remains 10.

## 0.31.2 — 2026-11-27

- Fixes from the 27 November repository review (S27): AI drafting never sends notes to a server or model the panel did not show (S27-01) and recovers when its worker cannot start (S27-07); submitting or discarding a practice test whose answers another window changed keeps the test and asks again (S27-02); subject and deck deletion confirmations also detect same-count replacements and edits (S27-03); a card save whose deck refresh fails retries only the refresh (S27-04); the MCP server returns whole answer options and can look up one exact question (S27-05); AI drafts must use the current answer format and report overlong topics (S27-06). Schema remains 10.

## 0.31.1 — 2026-11-27

- Fixed: an AI Tutor, explanation or AI-drafting request could stall for about 4 seconds when Python's garbage collector happened to run in the request thread and cleaned up interface objects there (which can also crash Tk on macOS). Collection now runs only on the interface thread. The flaky `check_question_explanation.py` Tutor wait was this stall; it now has a regression check and timing output.
- New `tools/make_mcp_acceptance_db.py` creates a disposable sample database for testing the MCP server with a real assistant.

## 0.31.0 — 2026-11-27

- Read-only MCP server `soskuska/mcp_server.py` (stdio only, optional pinned `mcp==2.3.0` in `soskuska/requirements-mcp.txt`): eight read-only tools, two prompts and a subjects resource over the Phase 1 queries; answers hidden by default, `--no-answers`, per-call read-only database access. Not in the Windows ZIP. [Guide](docs/MCP_SERVER.md).
- CI: the Dashboard layout check budgets fresh-process startup by CPU and wall time instead of timing the whole probe, which failed on loaded hosted runners.
- Groundwork for a read-only MCP server (no new dependency, no GUI change): the per-user database location moved from `app.py` to `storage.user_database_path()`, and the new `soskuska/study_queries.py` gives bounded, read-only study queries with answer keys and card backs hidden by default. Schema remains 10.

## 0.30.1 — 2026-11-26

- AI quality fixes from a real-model evaluation: questions get their correct answer placed by the app (no mismatched letters), notes are guarded against embedded instructions, drafts not clearly found in the notes start unticked with a warning, and study modes reply in the question language. Adds `tools/evaluate_ai.py`. Schema remains 10.

## 0.30.0 — 2026-11-26

- AI drafting from notes: paste notes in a deck or question bank, generate flashcards or multiple-choice questions with the saved Ollama model, review and untick drafts, then save the selection atomically. [Guide](docs/AI_NOTE_GENERATION.md). Schema remains 10.

## 0.29.0 — 2026-11-26

- Cat brand redesign: new cat-reading-a-book logo and icons, Charcoal/Lavender/Violet/Cream palette, pill buttons, lavender sidebar selection, greeting header, icon summary tiles, a "Continue studying" banner with an illustrated scene and an Add subject card. Schema remains 10.

## 0.28.0 — 2026-11-26

- Added a local open-book/check logo to the sidebar and native window icons, with a custom Windows executable icon.

## 0.27.0 — 2026-11-26

- Study studio redesign: Dashboard, navigation, Dark/Light.

## 0.26.1 — 2026-11-26

- Astra review fixes: A62-05–A62-09.

## 0.26.0 — 2026-11-26

- AI study modes: Explain simply / Give me a hint / Quiz me.

## 0.25.0 — 2026-11-26

- Question explanations: Explain this question → Prepare in Tutor → Connect / Send.

## 0.24.0 — 2026-11-25

- Settings groups Study and Interface preferences side by side in wide windows and stacked in compact ones; AI preferences have a separate full-width card. Save/Reload feedback appears beside the controls as well as in the header. Resizing preserves the same fields, drafts and saved snapshots; saving remains explicit and active timers retain their original duration.
- Daily backup schedules, manual backup/restore and both CSV importers now use the shared card style, consistent insets and wrapped messages. Action groups use three columns in wide layouts or two in compact ones. Restore warnings appear above the destructive confirmation and Cancel controls. CSV preview/error fields have visible borders and keep their own scrolling. Preview, cancellation, atomic writes, isolated workers, restore closure and safety-copy rules are unchanged.

## 0.23.0 — 2026-11-25

- Statistics groups the period selector and Refresh in a header, with three summary cards side by side on wide screens or stacked in compact windows. Subject and daily activity remain below, with readable wrapped labels. Resizing preserves the existing report and does not query the database; failed Refresh keeps the prior snapshot. Definitions, weighted accuracy and self-rating counts are unchanged.
- AI Tutor groups server/model/language controls and saved-history controls into separate cards, side by side on wide screens and stacked in compact windows. The model selector has a full-width row. Conversation ownership, transcript, prompt and Send/Stop controls share a bordered reading/editing surface. Recovery feedback is repeated beside the retry/discard/interruption controls so confirmations remain readable after scrolling. Navigation and resizing keep drafts, widgets, history selection and active jobs. Connection remains explicit; opening history stays offline.

## 0.22.0 — 2026-11-25

- Subjects and Question Bank now group titles, counts and actions in page headers and put labelled search/filter controls on shared surfaces. Subject actions use two rows; cards use two columns from 950 logical page pixels and one below. Resizing rearranges existing cards without querying the database. Question answer fields use two columns from 850 logical panel pixels and stack below; correct-answer previews are visually grouped in the authoring list only. Pagination remains 50 questions per page. Drafts, original edit snapshots, filters, topic identities, stale-state guards and CSV previews keep their existing behavior. Published version remains v0.21.0, schema 10.

## 0.21.0 — 2026-11-25

- Redesign Flashcard prompt/answer surfaces, Reveal/rating footer, deck actions and empty states. Keep failed-write retry beside the controls and prevent a saved rating from being repeated after a next-card read failure. Preserve scheduling/history/imports; verify four languages at 100/150% startup scaling.

## 0.20.0 — 2026-11-25

- Redesign Practice setup, running header, saved-answer rows, navigation, results and history. Preserve scoring/deadlines/snapshots, reject hidden answer events and verify rollback/long content in four languages at 100/150% startup scaling.

## 0.19.0 — 2026-11-25

- Dashboard redesign Step 2: grouped Today’s Study controls, clear first-subject action, subjects/search below study, compact summary, responsive rail and sidebar selection. Fix logical viewport/title sizing; verify four-language recovery/retry at 100/150% startup scaling.
- Shared blue/mint theme foundation with paired Light/Dark surfaces, distinct secondary hover and consistent progress tracks. Preserve existing layouts, defaults and schema 10; retain disposable before/after captures and future layout sketches.

## 0.18.1 — 2026-11-22

- Fix stale subject saves and question/topic delete confirmations; preserve same-subject question drafts and unavailable topic selections.
- Reconcile daily-backup failures with another window’s successful receipt. Track and verify all four Astra findings in docs/REVIEW_FINDINGS.md; schema remains 10.

## 0.18.0 — 2026-11-22

- Opt-in daily local backups with machine-specific folder settings, exclusive multi-window coordination and visible save/retry results.
- Preserve existing files and drafts; no schema change. Add container GUI, worker and frozen Windows helper checks, with guides in four languages.

## 0.17.0 — 2026-11-22

- Focus-session crash recovery: durable checkpoints, explicit paused recovery/discard, exclusive ownership, save retry and schema-10 backup support.
- Migration and crash/reopen regression checks; aligned English/Czech/Slovak/Russian guides.

## 0.16.0 — 2026-11-22

v0.16.0 adds saved Light/Dark/System choices, applied on Save without rebuilding screens or losing active work. System follows Windows/macOS and uses Light on Linux. Current schema is 9. The user confirmed baseline testing complete and approved merging appearance PR #32 on 22 November 2026. [Appearance settings](docs/APPEARANCE.md).

## 0.15.0 — 2026-11-21

v0.15.0 adds an unsigned Windows x64 portable ZIP, built and checked by a fifth CI job. Bundled helper executables preserve isolated CSV/backup jobs; Python is not required on the target machine. Automated hosted Windows checks and the manual clean-machine checklist are separate; manual acceptance is not yet completed. Published version is v0.15.0, schema 8. [Windows portable build and acceptance](docs/WINDOWS_PORTABLE.md).

## 0.14.0 — 2026-11-20

Practice history now supports pages of 20 across all completed attempts, historical subject-name and inclusive local-date filters, and reopening saved answer reviews. Filter drafts and the applied page survive navigation; failed reads keep prior results. Schema remains 8. [Practice history](docs/PRACTICE_HISTORY.md).

Added offline container testing with Xvfb, a shared bounded GUI runner for CI, source-only build context and documented CPU/memory limits. Routine checks no longer need host desktop windows. [Container tests](docs/CONTAINER_TESTS.md).

## 0.13.0 — 2026-11-20

UI language selection is available in v0.13.0: English, Czech, Slovak and Russian, saved separately from AI answer language and applied after restart. Current schema is 8. [Interface language](docs/UI_LANGUAGES.md).

## 0.12.0 — 2026-11-20

AI Tutor now saves conversations locally, including the original server/model and reply status. Open saved history without networking, reconnect explicitly to continue, or delete a selected conversation after confirmation. Released in v0.12.0 with schema 7, which migrates existing study data transactionally. [Saved AI Tutor conversations](docs/TUTOR_HISTORY.md).

## 0.11.1 — 2026-11-20

Root AGENTS.md is about 86% smaller (27.4 KB to 3.9 KB), with explicit `@` file references and a routing table. All 20 previous instruction sections are preserved across five focused English agent guides. References instruct the agent to read the files; they do not rely on automatic transclusion.

Dated session lessons record project preferences, review/release flow and safeguards for imports, Tk processes and unfinished drafts. English, Czech, Slovak and Russian versions are linked from their READMEs. The v0.11.0 handoff remains a historical baseline. Application study behavior and schema 6 are unchanged.

Validation: documentation review found no blocking issues; all original sections, local links/fences, `@` targets and language navigation were checked. All four documentation PR CI jobs passed. Release-label changes passed version, syntax and documentation checks.

## 0.11.0 — 2026-11-20

Flashcards now supports UTF-8 CSV import into an existing deck: a header-only template, paged preview, exact-duplicate rejection and one atomic save. Maximum 2 MiB / 500 records. New cards are due immediately; existing schedules and review history are preserved. Schema stays 6. [Import flashcards from CSV](docs/FLASHCARD_CSV_IMPORT.md).

Validation: 202 unit tests and all twelve native GUI checks passed locally on macOS. Independent Sol review findings were fixed and re-reviewed. All four feature PR CI jobs passed: unit tests on Linux, Windows and macOS, plus all twelve GUI checks on Ubuntu/Xvfb.

## 0.10.0 — 2026-11-19

Question bank now supports UTF-8 CSV import into an existing subject, with a header-only template, paged preview, exact-duplicate rejection and one atomic save. Maximum 2 MiB / 500 records; question lists show 50 per page. Schema stays 6. [Question CSV import](docs/QUESTION_CSV_IMPORT.md).

csv_import.py validates bounded canonical records; csv_import_worker.py runs isolated parse/read-only preflight/save/template jobs with file-backed output. Store.open_existing uses mode=ro/rw without creation or migration. Store.import_questions revalidates under BEGIN IMMEDIATE and inserts topics/questions in one transaction. A successful batch is consumed before UI report reads; refresh retry never imports again. Question-bank pagination applies filtering before selecting 50 visible cards.

Final review fixed a stale-preview risk: choosing a new file immediately clears the old batch, and subject validation stays off the Tk thread. Validation: 188 unit tests, eleven native checks across implementation and affected-fix retests, independent Sol review/re-review, and all four feature-PR CI jobs passed.

## 0.9.0 — 2026-11-19

Settings now includes manual local backup and validated restore, with a pre-restore safety copy. Schema stays 6. Restore closes the app; reopen it afterward. See [Backup and restore](docs/BACKUP_RESTORE.md).

backup.py and backup_validation.py validate private standalone snapshots and application domains, then replace rows in one write transaction without copying source DDL. database_lock.py provides shared Store leases and exclusive restore leases (flock / Windows LockFileEx). backup_worker.py runs in an isolated process; backup_panel.py polls a temporary output file on Tk, avoiding pipe deadlocks and worker-thread Tk finalization. The current Store is closed and periodic callbacks pause for actual restore. The safety copy is taken while the write lock is held; final rows and ID sequences must match before commit.

Validation: 156 unit tests and ten native macOS checks passed with disposable databases. Feature PR CI passed unit tests on Ubuntu, Windows and macOS and all ten GUI checks on Ubuntu/Xvfb. Independent Sol review findings were fixed and rechecked.

## 0.8.1 — 2026-11-18

English is now the primary documentation language in the repository root and `docs/`. Existing Czech documentation is preserved under `docs/cs/`, alongside Slovak and Russian versions. Matching-page language links and English agent instructions describe the four-language structure. Documentation-only change; the application and database schema are unchanged.

## 0.8.0 — 2026-11-18

Persistent Settings uses the study database. Schema 6 adds a singleton preferences row and revision-checked writes; transactional migration preserves all schema 5 tables/data. Older applications refuse the newer schema.

Configure the next focus duration (1–180 minutes, default 15), daily goal (1–1,440 minutes, default 60), Ollama URL, preferred model and AI answer language. Save settings explicitly persists/applies the whole form. Drafts survive navigation but not closing. Current/paused sessions retain their duration; goals update immediately without rewriting history.

Use Tutor choices copies temporary Tutor choices into the form; Save is still required. Startup, navigation and Save never connect. Missing preferred models require explicit selection. Changing servers resolves the preference afresh; refreshing the same server retains a manual choice. Answer language affects AI replies, not UI. Active AI requests block AI preference changes; study-only changes remain usable. Existing chats require New chat before moving servers. Saving the already-connected server preserves its chat; closing still loses chat.

Failed reads/writes and stale-window conflicts retain drafts. Reload confirms before replacing edits. Other-window changes apply on Save/restart, not live; Save applies all loaded fields, including AI preferences and their safeguards. Invalid saved values show safe defaults and repair only on explicit Save. Preferences are per database (`--data`), without synchronization/encryption. Themes, UI translations, backups and saved AI conversations remain future work.

Validation: 126 unit tests and nine native checks with temporary data; feature-PR CI passed on three systems and GUI on Ubuntu. Independent Sol review and re-review found no remaining issues. [Settings guide](docs/SETTINGS.md).

## 0.7.0 — 2026-11-18

Optional Ollama AI Tutor adds explicit connection/model discovery, answer-language selection, streamed replies and Stop. Other screens remain usable during generation/offline. Chat lasts only for the app session and is not saved to SQLite.

`tutor_page.py` owns chat/widgets; `tutor.py` bounds context and runs daemon workers with queue events polled by Tk every 50 ms. `ollama_client.py` uses standard http.client/ssl, GET /api/tags and streaming POST /api/chat. Workers call neither Tk nor SQLite. Shutdown cancels without waiting in the UI; failed focus saves still prevent closing. Schema remained 5; no new external dependencies.

23 new tests plus check_tutor.py use loopback FakeOllama and disposable data. They cover Unicode/protocol errors, stream/TLS cancellation, limits/context, navigation and close while generating. Total: 107 unit tests and eight GUI checks. Real-model quality/hardware requirements were not established.

## 0.6.2 — 2026-11-17

Discard obtains the write lock before checking the deadline. Expired tests are completed/retained rather than deleted; failed writes preserve state for retry. A missing attempt from another instance is terminal: Finish clears stale state and restores setup instead of retrying forever. SQLite errors remain retryable; Refresh subjects/navigation recovers setup reads.

Question forms compare an original content snapshot under the write lock, covering text/options/correct answer/difficulty/topic/explanation instead of relying on coarse timestamps. Conflicts retain drafts for copying and combining after reload. Schema remained 5.

New deck refreshes subject choices on navigation, Refresh and Save without losing title/description. Renamed subjects stay selected by ID; deletion requires an explicit replacement rather than silently choosing another subject.

Eight new unit tests and check_state_fixes.py cover lock/deadline timing, rollback, stale edits/reload, expired-discard retention, subject refresh and missing-attempt recovery. Total: 84 unit tests and seven native checks using temporary data.

## 0.6.0 — 2026-11-17

Statistics adds Last 7 days / Last 30 days / All time reports of saved time/sessions, question-weighted completed-test accuracy, card self-ratings, subject time and daily activity. Refresh/reopening loads a snapshot; this is not measured mastery.

StatisticsPage calls Store.statistics(); study_statistics.py reads sessions, completed practice snapshots and review_events in one consistent read transaction. No schema/data changes (schema 5). Read errors retain the report, Configure bindings live with widgets, and search shortcuts leave hidden drafts alone.

16 new tests cover local periods, weighting, full history/deletion retention, read-only behavior, concurrent snapshots and retry. Native checks cover empty states, filters, navigation, compact layout, scrolling and process reopen. Total: 76 unit tests and six native checks using disposable data. [Statistics guide](docs/STATISTICS.md).

## 0.5.1 — 2026-11-16

Aligned the app version, current release links, changelogs and Czech/Slovak/Russian flashcard guides with v0.5.0. Study behavior/schema unchanged; source release without installer.

## 0.5.0 — 2026-11-16

Flashcards adds deck/card CRUD, front/back search, reveal and Again / Hard / Good / Easy self-ratings. Custom deterministic scheduling is not SM-2/FSRS. Editing resets due status and retains history. Subject deletion retains decks/cards; deleting cards/decks retains review snapshots. Drafts and failed writes can be retried.

`flashcard_page.py` owns UI; `repetition.py` owns pure validation/scheduling. Schema 5 adds decks, flashcards and review_events; schedules live on cards. Revision/due checks occur under the write lock; rating, content snapshot and next due commit together. One revision cannot be rated twice. History foreign keys use SET NULL, deck-subject uses SET NULL and card-deck uses CASCADE. Migration preserves earlier content and practice results.

60 unit tests passed on Ubuntu/Windows/macOS CI; five GUI checks passed on Ubuntu/Xvfb and locally on macOS. Separate Czech/Slovak/Russian documentation; source release without installer. [Flashcard rules](docs/FLASHCARDS.md).

## 0.4.1 — 2026-11-15

Added CI with Python 3.12 syntax/dependency checks and 45 unit tests on Ubuntu/Windows/macOS, plus four GUI checks on Ubuntu/Xvfb (Tk 8.6). The first hosted run passed all jobs. Pinned actions, read-only token, timeouts and superseded-run cancellation. Added documentation in Czech/Slovak/Russian. Study features and schema unchanged from v0.4.0; no installer release. [Workflow](https://github.com/turcinv/SOSkuska/actions/workflows/ci.yml).

## 0.4.0 — 2026-11-15

Practice Tests uses subject questions with topic/difficulty filters, 1–100 random questions without repetition and optional 5/10/15/30/60-minute limits or Untimed. Answers and position save immediately; Clear answer and Previous/Next are available. One attempt may be unfinished; Resume survives restart and Discard requires confirmation.

Finish confirms submission; unanswered questions count incorrect. Correct answers/explanations appear afterward. Deadlines continue while closed/away and expired tests finish on return. Questions/options/answers are start-time snapshots, unaffected by later source edits/deletions. History shows 20 results while older rows remain stored. Practice never adds invented focus time. AI, flashcards, import and aggregate statistics were still planned at this release.

Schema 4 migration preserves subjects/questions/study history. Validation: 45 tests and four native checks on macOS; independent Sol medium review confirmed the fix preventing background completion from scrolling another screen. Manual Windows/Linux UI and physical gestures were unverified. Source-only release.

## 0.3.0 — 2026-11-14

First source release published on GitHub, combining subjects, question bank and fixes from PRs #1–#3. Version 0.2.0 was not separately released at that time. Working desktop prototype without installer.

### Features

- Native CustomTkinter Dashboard, collapsible navigation, search, daily checklist and local persistence without cloud login.
- Subject CRUD, descriptions, optional exam dates and Unicode validation.
- Per-subject topics/questions, four distinct answers, one correct choice, difficulty, optional explanation and combined text/topic/difficulty filters.
- Actual content/session counts, saved time, streaks, upcoming exams and recent activity; empty new databases.
- Subject-linked focus timer with pause/finish and retained subject-name history.
- Transactional SQLite migrations through schema 3, preserving legacy tasks/sessions and ExamPrep data-folder compatibility.
- Czech/Slovak/Russian setup, clean-Windows, cloning/Git, contribution and architecture guides; English AGENTS.md.

### Fixes

- Window close and native macOS Quit save sessions; failures retain paused time and Press Finish retry instructions.
- Navigation cancels stale deletion confirmations; changed names/content counts require renewed warning under the SQLite lock. History is retained.
- Read failures do not stop timer scheduling. Daily refresh retries and updates the header only after success.
- Same-day post-save reads retry metrics/subject choices without duplicate sessions; unsaved-session instructions stay visible.
- A gesture does not scroll both a long editor and page. Tk 9 editor scrollbar/border gestures forward to Text; short editors permit outer scrolling.
- Concurrent migrations, responsive subject columns and compact-content access fixed.

32 tests and all three native checks passed on macOS, Python 3.12.13 / Tk 9.0 / CustomTkinter 5.2.2, using temporary databases, real SQLite locks, native Quit and synthetic gestures. Manual Windows/Linux and physical trackpad behavior remained unverified. Authoring showed correct answers; practice, cards, AI, import and installers were still planned. Normal use was offline without paid services.

## 0.1.0 — 2026-11-10

Initial prototype version label, not an announcement of an installer or GitHub release at that time.

- Python/CustomTkinter Dashboard, resizable window and collapsible navigation.
- Subject search, daily checklist, 15-minute timer and SQLite storage.
- Scrolling including Tk 9 trackpad and legacy ExamPrep database compatibility.
- Storage/native checks on macOS; Windows/Linux unverified.
- Czech/Slovak/Russian documentation including clean-Windows setup; English AGENTS.md.
- Private `turcinv/SOSkuska` repository. Sample metrics and other screens remained at the stage described by that version's documentation.
