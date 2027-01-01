# Study feature safeguards

English instructions for development agents, referenced by [AGENTS.md](../../AGENTS.md). Read this file when its routing rule applies. Paths and commands in this file are relative to the repository root.

## Question bank

Open Questions from a subject card. Questions have four distinct answers, one correct answer (0–3), difficulty and optional explanation/topic. Topics are unique within a subject. Deleting a topic keeps its questions unassigned; deleting a subject explicitly warns and cascades its content while retaining session history. Schema 3 migrates existing data transactionally. Use `tests/test_questions.py` and `check_question_bank.py` for verification; all automated checks use disposable data. Practice execution, saved answers, resume, deadlines and snapshot scoring are implemented in `practice_page.py`, `practice.py` and Store; flashcards are implemented in flashcard_page.py with pure rules in repetition.py; AI Tutor with local history is implemented.

## Practice safeguards

- One in-progress practice attempt globally, enforced by a partial unique SQLite index. Configure subject/topic/difficulty, 1–100 questions, and optional time limit. Never seed user content.
- Snapshot questions/options/correct answers/explanations on start. History and unfinished attempts survive source edits/deletions; completed results are read-only through the API. Never expose correct answers in the running test UI.
- Save each answer and navigation position transactionally. On failed answer writes restore the last saved choice. Deadline checks occur after obtaining the write lock. Completion is idempotent; failed result reads may retry without creating another result.
- UTC deadlines continue while away or closed. On reopening, expired tests complete and reject late answers. System-clock changes can affect remaining time. Discard requires confirmation and applies only to an unfinished attempt.
- Practice results do not count as focus-session time. History exposes all completed results in pages of 20, using saved subject names and inclusive local completion dates. Apply filters explicitly; preserve drafts, prior rows and applied page on read failure. Query names/count/rows in one deferred read transaction. No schema change (8). Schema 4 migration preserves all existing content/history.
- Render Mochi’s static reaction from the completed result’s missed-question count, shared with Retry wrong questions. The same saved attempt gets the same reaction when reopened from history.
- Run `tests/test_practice.py`, `tests/test_practice_history.py`, `check_practice.py` and `check_practice_history.py` with temporary data. The native check covers fresh-process resume, write errors and timed completion, in addition to the existing native checks.

- History filters/sorting must parse the same timezone-aware ISO timestamps as result display and backup validation. Normalize chronology to UTC including microseconds; use local calendar days for date bounds. Raw SQLite date()/text ordering misses accepted offset variants. Initialize retry controls before the first read; do not require a prior successful load.

- Background practice completion must not reset the shared scroll canvas or affect another screen's editing draft. Only reset practice scrolling when Practice Tests is active.

## Flashcard safeguards

- Schema 5 adds decks, flashcards and immutable review_events. Deck names are globally Unicode-normalized unique. Subject deletion keeps decks/cards, card/deck deletion keeps review snapshots; communicate this in confirmation text.
- Schema 12 adds an optional deck topic. Validate the topic's subject under the write lock and in restored data. Deleting a topic clears the link and keeps decks/cards. The Knowledge Map resolves live topic IDs and reads the topic and matching decks together before navigation. Keep retained Flashcards work reachable when the shortcut is blocked.
- Custom deterministic scheduling in repetition.py: Again 10m/reset, new Hard 1h, new Good 1d, new Easy 4d; mature Hard/Good/Easy multiply days by 1.2/2.5/3.5 and round up, capped365d. Do not label it SM-2/FSRS or claim measured mastery. Ratings are self-assessments.
- Reveal before enabling rating. Compare card revision and due time under the write lock, commit schedule and review snapshot together. Advance UI only after commit. A stale callback cannot rate the next card or a hidden page. Failed writes keep revealed content/drafts for retry.
- Editing resets due/interval but keeps historical reviews. Study at most100 due cards per batch; history shows20, older rows remain stored. UTC system-clock changes can affect due status.
- Preserve AI notes, drafts and running jobs while opening a card editor, confirmation, review or deck editor for the same deck. Hide the drafting panel while it cannot act on the deck view and restore it on return. Header navigation checks for an open authoring draft. After a committed card deletion, any deck reload failure leaves a refresh-only action.
- Avoid binding a persistent StringVar to repeatedly recreated CTkEntry widgets in CTk5.2.2; destroyed entries retain traces. Flashcard search copies text through public entry APIs instead.
- Run tests/test_flashcards.py (including historical schema4 fixture) and check_flashcards.py. CI includes the fifth native check. Flashcards were released in v0.5.0.

## Statistics safeguards

- StatisticsPage uses Store.statistics() / study_statistics.py. Keep report reads in one deferred SQLite transaction. The practice aggregate groups by day and subject so daily counts and subject accuracy share the same completed attempts. Sum correct answers and total questions before calculating accuracy. Use the existing snapshot when switching subject metrics, and keep the focus-share denominator uncapped.
- Last 7/30 days includes today and previous 6/29 local calendar days; all-time totals exclude future days and chart only the latest 30 days. Focus uses stored local day; UTC completion/review times use the shared timezone-aware local-day parser. Time-zone changes can rebucket events.
- Practice accuracy is total correct / total questions from completed snapshots; unanswered questions count incorrect, unfinished/discarded tests excluded. Include full retained history beyond Flashcards’ 20-row review-history display limit.
- Flashcard ratings are self-assessments, not accuracy/mastery. Never infer focus time from tests/reviews. Empty history has zero counts and no percentage. Keep deleted/unassigned focus history visible and document name-based grouping after deletion.
- Refresh or reopening loads a new snapshot. Read failure preserves the previous report with a retry notice. Resize bindings must die with their labels; do not accumulate Configure callbacks on persistent report containers. Statistics shortcuts must not modify hidden search drafts.
- Run tests/test_statistics.py and check_statistics.py with disposable data. CI includes the sixth native check. Statistics was released in v0.6.0.


## Main review findings (v0.18.1)

SubjectPage passes its original editable subject snapshot to update_subject; compare actual values under BEGIN IMMEDIATE, never only updated_at. Conflicts keep the form/draft. Question/topic delete callbacks retain the displayed snapshot and recheck atomically; stale data returns False, clears the old confirmation and displays a changed warning beside Confirm with a fresh snapshot. Missing records clear pending state. Reopening the same subject must retain the question/topic editor, original edit snapshot, filters and text. Preserve selected topic IDs through rename; deleted choices remain unavailable and block Save until explicit replacement, including when a new topic reuses the old name. Entry-point and refresh errors must reopen the retained editor with a retry notice. New subject navigation may reset the single-subject editor. Run test_review_findings.py/check_state_fixes.py and affected checks. Track status and evidence in docs/REVIEW_FINDINGS.md.

## Practice UI review safeguards

Show saved answer selection independently of correctness and restore both radio value and row style after a failed write. Guard every answer callback with the active Practice page and gridded run panel; a hidden but still-enabled radio must not mutate the attempt. Count committed answers in progress. CTkFrame.bind delivers canvas Configure events, so widget-local width handlers must accept them and convert native widths to logical CTk units. Audit checked/hover indicators against selected surfaces. GUI checks exercise row canvas/text events, off-page events with run still gridded, rollback, navigation/resume and long-text footer reachability at startup scaling in four languages.

### Flashcard review footer and refresh

Keep reveal/rating controls in the same footer; order is Again, Hard, Good, Easy. Hidden ratings remain disabled until Reveal. Treat `review_refresh_pending` as UI-only committed-write state: invalidate the old card and disable its ratings before reading the next card, then clear the flag only after that read succeeds. A failed write retains the revealed card for retry. Surface errors beside the footer as well as the page status; localize referenced action names. Test the next-card read separately from precommit Store validation.

The reveal flips a temporary front and back inside the existing card bounds. Keep the real answer hidden and ratings disabled until the flip completes. Then lay out the answer once and run the color-only `ui_kit.Highlight`. Cancel the pending flip on tab changes, review rebuild and close before destroying its widgets. The flip owns no scheduling or database state.


## Astra v0.26 review fixes

Deck/topic saves compare the original editable fields under BEGIN IMMEDIATE; conflicts retain drafts and require explicit reload. Deck postcommit display retries must consume the save first and expose Refresh deck with disabled saved inputs; do not repeat writes. study_time.py registers integer microsecond UTC keys and local-day functions on every Store connection, including open_existing; do not recreate them during reports with active cursors. Due counts/ordering, review/rating checks and history/Statistics must accept the same aware ISO domain as restore, without rewriting stored timestamps. UTC keys avoid datetime year-boundary overflow; local-day conversion falls back to a calendar-clamped UTC day only when the host rejects the extreme local conversion. Preserve microseconds and one read transaction. Track A62-05–09 in REVIEW_FINDINGS.md.

## v0.33 known-bug fixes

- Question bank: starting a deletion never clears an open question/topic editor. Cancel, a stale reconfirmation and a missing record all return to the same draft and original snapshot; only a successful deletion of the record being edited closes its editor. Deleting a topic in the same window sets the edited question's `topic_id` to NULL through the foreign key, so the editor's original snapshot must mirror that or Save reports a false "another window" conflict (found in review). `check_question_bank.py` covers edit → Delete → Cancel → Save and the topic case.
- Flashcard counts: `Store.deck()` returns the same uncapped `card_count`/`due_count` as `Store.decks()`. Show totals from them; `due_flashcards(limit=100)` is only the review batch. Python due checks use `study_time.is_due`, the same comparison as the SQL `study_utc_key` queries.
- Search: every text search uses `text_search.fold`/`matches` (NFKD, casefold, combining marks removed), so accents, case and full-width forms are ignored. Never change unique name keys (`name_key`, NFKC/casefold) to this fold: it would merge names that are distinct today.
- Practice: `_editable_practice` and `discard_practice` raise `PracticeCompletedError(attempt_id)` for an attempt another window submitted. The page catches it on answer, move and discard, and `load()` checks the attempt it last showed, then renders the saved result. A missing attempt stays `MissingPracticeError`/plain `ValueError`. Covered by `tests/test_practice_completed_elsewhere.py` and `check_state_fixes.py`.

## What to study today (v0.33)

Choose the Dashboard Mochi tip from the same ordered study plan that drives its cards. A failed refresh keeps the previous tip and cards together. Focus Room guidance uses the rendered timer phase and remaining time, with recovery notices and save failures taking priority.

`Store.study_today()` is read-only and uses one deferred `BEGIN`; never call `practice_history_page` or other methods that open their own transaction inside it. `study_today.plan` stays pure (no Tk/SQL). The Dashboard reads before rebuilding the panel, so a failed read keeps the previous suggestions and the shared `refresh_data` retry applies. Open buttons must not replace work in progress: the flashcard shortcut refuses while a deck/card form is open, and `PracticePage.prepare_for` leaves an unfinished test in front. Wrap widths come from the shared `today_items` width (equal-column lesson); the only Configure binding is on that persistent container. `check_study_today.py` covers order, shortcuts, kept drafts, layouts, failed reads and the empty state.

## Retry wrong questions (v0.33)

`Store.start_practice_retry` copies snapshots only (never re-reads live questions), so a retry works after its source questions or subject were deleted. It checks completion, the one-active-test rule and that something was missed under the same `BEGIN IMMEDIATE`, sets `difficulty` NULL and `topic_name` "Retry of test N" (plain data; backups validate it like any attempt) and keeps the source attempt byte-for-byte. Do not add a schema link without a migration plan; the user chose no schema change. `tests/test_practice_retry.py` and the retry section of `check_practice.py` cover copying, refusals, deleted sources, backup validation and the disabled button while another test is unfinished.

## End-to-end study flow (v0.33)

`check_study_flow.py` runs the whole v0.33 loop in one process with a loopback model: PDF notes → AI-drafted questions and flashcards → Save selected → a practice test with one right, one wrong and one unanswered question → the Dashboard "mistakes" suggestion → Retry → all right → the suggestion disappears while cards and exam remain. When a step's behaviour changes (suggestion rules, retry copying, draft warnings, PDF loading), update this check together with the step's own check.

## Shortcut and submit guards (v0.33 review)

The exam suggestion's Add questions shortcut refuses while another subject's question bank has an open question or topic form or AI drafts (busy, reading a PDF or a preview), reopens that bank and says why; switching subjects there would reset them. `PracticePage.prepare_for` writes only into a visible setup and only after `subject_changed` succeeded (it and `update_available` return False after reporting a read error); `load()` sets `load_ok` from `show_config()`. `complete_practice(expected_answers=…)` raises `PracticeCompletedError` for an attempt already completed elsewhere, so `finish()` shows that saved result with the notice; without `expected_answers` it stays idempotent, which retries after a committed submit rely on.
