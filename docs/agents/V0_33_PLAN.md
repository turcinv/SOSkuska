# SOSkúška v0.33.0 — implementation plan

## Context

Your brief ("v0.31.2 — rozsah jedné aktualizace") covers one release. It includes UI unification, Tutor and note-generation quality, PDF import, two study features ("Co se dnes učit?" and retrying wrong questions) and four known bugs. The current release is v0.32.0 at schema 10, so this ships as **v0.33.0**.

Decisions you made:
- **One PR per step**, with a release-label PR at the end.
- **PDF import uses pypdf as a required, pinned dependency.** It runs in an isolated worker process and reads text-layer PDFs only, with no OCR.
- **The "Explain answer" prompt stays frozen.**
- **Retry needs no schema change.** Schema stays 10.

We run the steps one at a time. Each step:
1. Gets its own branch from current `main`.
2. Has focused unit tests and GUI checks, then the full suite in the container (`docker build -f Dockerfile.tests …`, `docker run --rm --init --network none …`).
3. Gets an independent Sol review at medium effort, with findings fixed on the same branch.
4. Goes to a PR with real verification notes. CI must be green, and the PR merges only with your approval.
5. Adds Unreleased entries to all four CHANGELOGs, updates guides and `i18n/help-<code>.json` in four languages where behaviour changes, and updates CURRENT_ARCHITECTURE and the affected `docs/agents/*.md`.

Step 1 also commits this plan as `docs/agents/V0_33_PLAN.md`, following the existing `MCP_SERVER_PLAN.md` pattern, so later sessions can work from it.

---

## Progress · where we stopped (1 December 2026)

| Step | State | PR |
| --- | --- | --- |
| 0 AI baseline | Done; raw run in `design/ai-note-generation/eval-3-v0.33-baseline.json` | — |
| 1 Known bugs | Merged | #89 |
| 2 Shared UI (`ui_kit.py`) | Merged | #90 |
| 3 Compact focus room, one main action | Merged | #91 |
| 4 What to study today | Merged | #92 |
| 5 Retry wrong questions | Merged | #93 |
| 6 Concise Tutor prompts | PR open, evaluation recorded; GUI job failed twice on a slow runner, fixed by splitting the studio layout check (commit d0c9319), CI re-running | #94 |
| 7 Note-generation quality | PR open, based on `feature/tutor-concise`; CI runs only after it targets `main` | #95 |
| 8 PDF import | **Next. Not started.** | — |
| 9 End-to-end check, manual Windows pass, release | Not started | — |

How to continue:

1. Check CI on #94 (`gh pr checks 94 --repo turcinv/SOSkuska`) and merge it when green. Then rebase Step 7 (`git rebase --onto origin/main feature/tutor-concise feature/note-quality`), force-push `feature/note-quality`, retarget #95 (`gh pr edit 95 --repo turcinv/SOSkuska --base main`) and merge it once its CI is green. The user authorised merging each step's PR when CI is green and review findings are fixed; release and tagging still need explicit approval.
2. Start Step 8 from current `main` (`feature/pdf-notes`). Adding `pypdf` means a pinned dependency in `soskuska/requirements.txt`, the PyInstaller spec, and a new worker in `worker_command.WORKERS` / `worker_entry`. The container build needs network for pip.
3. Step 9: `check_study_flow.py` (PDF → notes → generate → save → test → result → retry → Dashboard suggestion), a final `tools/evaluate_ai.py` run compared with `tools/compare_ai_eval.py` against `eval-3-v0.33-baseline.json`, the user's manual Windows pass, then the release-label PR for v0.33.0. Update the "27/28 GUI scripts" and "403 unit tests at v0.32.0" counts in DEVELOPMENT/CONTAINER_TESTS/WORKFLOW at release.

Notes for the next session:

- Reviews ran as independent same-family subagents at medium effort. The codex-backend "Sol" spawn described in WORKFLOW.md is not available in the desktop app, so no cross-model review has been done for v0.33 yet.
- The app's Auto-fix monitor worked for #89–#91 but turning it on for later PRs was refused by the permission check; check CI explicitly instead.
- `check_studio_layout.py` now needs close to its 60-second process bound on a loaded hosted runner: on #94 it finished 7 of 8 language/scale passes (startup about 1.3 s CPU there, 0.68 s in the container) before the bound, while the same job passed on #91–#93. The re-run failed the same way, so `tools/run_checks.py` now runs the check as two processes of two languages each (about 14 s each in the container); the 60 s guard is unchanged.
- GUI checks run in the container only (`DOCKER_HOST=unix:///Users/turcinv/.docker/run/docker.sock`, `/Applications/Docker.app/Contents/Resources/bin/docker`); one native window opened by mistake on 1 December.
- Each step's decisions and safeguards are in the "v0.33" sections of `docs/agents/RUNTIME.md`, `STUDY.md`, `AI_SETTINGS.md` and `MCP.md`.

---

## Step 0: AI quality baseline (no PR)

Before any prompt change, run `tools/evaluate_ai.py --model qwen3:4b-instruct-2507-q4_K_M --output .local-data/ai-eval-before` on `main`. It uses fixed built-in notes and mode questions, so the before/after comparison uses the same inputs. This needs local Ollama and the model, so I will ask you before starting it.

## Step 1: Fix known bugs (`fix/known-bugs`)

1. **The question draft is lost after cancelling a delete.**
   - Cause: `question_bank.py` `ask_delete` (:377) calls `hide_question_form`/`hide_topic_form`, which clear `editing_question_id`, `question_snapshot`, the topic and `unavailable_topic_id` (:347-351, :292-294). `cancel_delete` (:395) never restores them.
   - Fix: before hiding, keep the editor state (question and topic) in `pending_delete`. Cancel, and the stale or missing paths, re-show the same editor with its text and original snapshot.
   - Tests: extend `check_question_bank.py` (edit → Delete → Cancel → draft and identity intact → Save works) and add a unit test.
2. **Flashcard counts disagree.**
   - The deck list shows the uncapped `decks().due_count`, but the deck view shows `len(due_flashcards(limit=100))` (`flashcard_page.py:210,230`).
   - The matching line always says "showing up to 100" (:250).
   - The review check uses `datetime.fromisoformat` while SQL uses `study_utc_key`.
   - Fix: every screen shows the total from `decks()`. The study button says the batch is at most 100 cards. The matching line shows "X of Y". Due checks use the shared function from `study_time.py`.
   - Tests: more than 100 due cards give the same total in the list and the deck view.
3. **Search with diacritics.**
   - Move `help_content.fold` (:93) into a new pure module `text_search.py`. It applies NFKC, then NFKD, casefold and removal of combining marks.
   - Use it in the Dashboard subject filter (`app.py:666`), My Subjects (`subjects.py:196`), the question bank (`question_bank.py:431`), `storage.flashcards` (:812) and `study_queries._fold` (:168). Help keeps its `**` stripping on top.
   - Tests: "cesky" finds "Český", "ulozit" finds "Uložit", and the results include Russian and Slovak.
4. **Show the saved result when a test was completed in another window.**
   - Add `PracticeCompletedError(attempt_id)` in `practice.py`. `_editable_practice` (`storage.py:672`) and `discard_practice` (:735) raise it when the attempt's status is completed.
   - `practice_page.choose`/`move`/`confirm_action`/`reload_changed_attempt`/`load` catch it and call `render_result(attempt_id)`. `load()` remembers the attempt it last showed.
   - Tests: a unit test, plus a `check_state_fixes.py` case where a second Store completes the test, then answering, discarding or reloading shows the result.

## Step 2: Shared UI components (`refactor/shared-page-ui`)

Behaviour stays the same and the cat palette in `theme.py` is unchanged.
- Add `ui_kit.py`, building on the `Dashboard.label/frame/button` helpers (`app.py:145-167`), with:
  - `page_header(title, status, actions, back=None)`: one title size and one card.
  - `section_card(title)`, promoted from `statistics_page.card`.
  - `entry()`, `textbox()` (always bordered) and `option_menu()`.
  - `button(kind='primary'|'secondary'|'danger')`.
  - `search_entry()`.
- Migrate all eight pages. Practice and Flashcards get a header card, and the question bank title goes from 26 to 28.
- Delete the local `wrap_labels` copies (`subjects.py:82`, `question_bank.py:178`, `tutor_page.py:117`) and use `panel_layout.wrap_labels`.
- Rule: each header has at most one primary button.
- Verification:
  - Full container suite, including `check_appearance` (contrast audit), `check_ui_languages` and `check_studio_layout` (startup budget).
  - Before/after screenshots from `tools/capture_redesign.py`.

## Step 3: Screen layout and main actions (`feature/screen-layout`)

- **Dashboard:**
  - Make the focus room compact. The `FocusClock` shrinks from 248 to about 160 px and the room's padding and height drop.
  - Subjects follow straight after the summary tiles, and the focus room sits below them or beside them as a strip.
  - *As built:* the order stays tiles → focus room → subjects, because `check_dashboard.py` keeps the focus controls (Finish) near the top during a session. The room was compacted instead (clock 168 px, smaller scene, picker and Start on one row, checklist side by side); subjects move up by about 140 px at 1440 × 900.
  - The 1024 × 700 Finish-visibility checks (`check_studio_layout.py:141`, `check_dashboard.py:184`) must stay green.
- **Main action per screen:** each screen gets one primary button.

  | Screen | Primary button |
  | --- | --- |
  | Dashboard | Start studying |
  | Subjects | Add subject |
  | Question bank | Add question |
  | Practice setup | Start test |
  | Flashcards | Study due |
  | Tutor | Send |
  | Settings | Save |

  All other buttons on that screen are secondary.
- **Verification:** container suite plus captures at 1024 × 700 and 1440 × 900, in four languages, at 100% and 150%.

## Step 4: "Co se dnes učit?" (`feature/study-today`)

- **Pure module `study_today.py`**, with no Tk and no SQL. It builds items from data that one new `Store.study_today()` method reads in a single deferred transaction. That method must not call `practice_history_page`, which opens its own `BEGIN`.
  - **Due cards:** decks with `due_count > 0`, the top three by due count. The reason reads "N cards due".
  - **Last test:** the latest completed attempt with wrong or unanswered items. The reason reads "X of Y wrong or unanswered".
  - **Nearest exam:** from `upcoming_exams`, with days left plus question and card counts for that subject. Card counts are summed from `decks()` by `subject_id`.
- **Panel at the top of the Dashboard main column.** Each item has an Open button:
  - Due cards: `navigate('Flashcards')` then `start_review`.
  - Last test: `navigate('Practice Tests')` then `view_result`.
  - Nearest exam: `open_question_bank(subject_id)`.
- **Behaviour:**
  - Empty data gives a truthful empty state.
  - A read failure keeps the previous panel and shows a retry notice.
  - No work is added at startup beyond the existing Dashboard refresh, and the startup budget is measured.
- **Tests:** `tests/test_study_today.py` and a new `soskuska/check_study_today.py`, added to `tools/run_checks.py` and the `.dockerignore` allowlist. Add Help topics in four languages.

## Step 5: Retry wrong questions (`feature/practice-retry`)

- **New `Store.start_practice_retry(attempt_id)`**, running under `BEGIN IMMEDIATE`:
  1. The source attempt must be completed, and no other test may be in progress.
  2. It copies the snapshot columns of the wrong and unanswered items, including a NULL `question_id`, to positions 0..n-1 in shuffled order.
  3. `question_count = n`, which is between 1 and 100. `difficulty = None`. The time limit is the source attempt's.
  4. `topic_name` is a localized "Retry of test from <date>" label, and `subject_name` is copied from the source.
- **The original result stays untouched.**
- **Button** in `render_result` row 2 (`practice_page.py:560`). It is disabled with a reason when there are no wrong answers or another test is in progress. The Step 4 "last test" item can offer it as well.
- **Tests:**
  - Snapshot copy, including a source whose question or subject was deleted.
  - An active-test conflict.
  - A retry attempt passes `backup_validation`.
  - The retry shows up in history.
  - A `check_practice.py` case.

## Step 6: Tutor prompts (`feature/tutor-concise`)

- **`tutor.py:16` system prompt:** answer concisely, give one short example, give hints one step at a time, and when quizzing ask one question and wait.
- **`question_explanation.py` `MODE_INSTRUCTIONS`:** tighten Explain simply, Hint and Quiz me. Explain answer stays byte-identical (`test_study_modes.py:22`).
- **Tests:** keep the 4,000-character bound tests and update the required phrases.
- **Measure:** run `evaluate_ai.py` into `.local-data/ai-eval-after-tutor`.

## Step 7: Note-generation quality (`feature/note-quality`)

- **Prompt (`note_generation.py:56-84`):**
  - Each card tests one fact.
  - Each question has exactly one unambiguously correct answer, and the wrong answers are clearly false.
  - No near-duplicates.
- **Post-parse checks:**
  - Near-duplicates are compared with `text_search.fold`, normalized whitespace and punctuation, and dropped with an "Item n: duplicate of m" message.
  - New per-draft warnings: **answer too long**, using a character and word threshold for card backs and correct options, and **numbers missing from the notes**, using a digit regex that normalizes decimal commas. The number check runs in every language, so notes are always passed to the check.
  - Warned drafts start unticked. `ai_generation_panel.py:362` shows a list of warnings.
- **Unchanged:** reviewing drafts before saving and the atomic import.
- **Evaluation:** extend `evaluate_ai.py` to record the new flags, and add a small `tools/compare_ai_eval.py` that compares two result JSONs. Run it against the Step 0 baseline and record the before/after in `EVALUATION.md`.

## Step 8: PDF import (`feature/pdf-notes`)

- **Library:** `pypdf` pinned in `requirements.txt` and in the PyInstaller spec's imports and metadata.
- **Pure module `pdf_text.py`:**
  - Limits on file size (about 20 MiB) and page count.
  - Encrypted or text-less PDFs produce a clear error.
  - Whitespace is normalized, the text is capped at `MAX_NOTES` (12,000), and a truncated flag is returned.
- **Worker:** `pdf_text_worker.py`, registered in the `worker_command.WORKERS` map and in `worker_entry` dispatch. It follows the `csv_import_worker` JSON-line contract.
- **Shared runner:** extract the launch/poll/timeout/kill logic from `csv_import_panel.py:91-230` into a small helper that CSV and PDF both use.
- **Panel:** `ai_generation_panel.py` gets a "Load text from PDF…" button by the notes editor.
  - It asks before replacing existing notes.
  - The text lands in the editor for checking and editing.
  - Nothing is sent until Generate is pressed.
- **Tests:**
  - The PDF fixture is built in test code: minimal PDF bytes with a text object, so nothing new needs adding to the Docker allowlist.
  - Cases: truncation, encrypted, no text and a corrupt file.
  - GUI check, plus the Windows CI job's frozen-helper smoke test in `pdf` mode.
- **Docs:** `AI_NOTE_GENERATION.md` and DATA_TRANSFER safeguards.

## Step 9: End-to-end check and release

- **New `check_study_flow.py`** using FakeOllama, all in the container: PDF → notes → generate questions → save → practice test with wrong answers → result review → retry → Dashboard recommendation.
- **Final real-model evaluation** compared with Step 0.
- **Manual Windows acceptance (you):** Light and Dark, 1024 × 700 and 1440 × 900, 100% and 150%. Items go in `WINDOWS_ACCEPTANCE.md`, and unchecked items stay unchecked.
- **Release-label PR for v0.33.0** (footer, four READMEs, changelog headings, architecture status), then tag and release only when you authorize it.

## Verification summary

- **Per step:** `.venv-macos/bin/python -m unittest discover -s tests`, the container suite (`tools/run_checks.py`), PR CI with five jobs, and a Sol review.
- **Steps 6–7:** a before/after `evaluate_ai.py` comparison on the same built-in notes.
- **Step 8:** the Windows frozen-helper test in CI.
- **Step 9:** the scripted end-to-end flow, plus your manual Windows pass.
