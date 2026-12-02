# F52 full review · handoff and plan

Internal working note for the branch `fix/review-f52`, written 2 December 2026 at the end of the first day. **Temporary: fold what is durable into the topic files and delete this file before the branch is merged.** Paths are relative to the repository root. The findings themselves are in [REVIEW_FINDINGS.md](../REVIEW_FINDINGS.md) (section "Full repository review · 2 December 2026").

## State

- Branch `fix/review-f52`, from `main` at `4a0957a` (v0.33.1, schema 10). Pushed to `origin` on 2 December at the user's request; no pull request has been opened. Check `git status` and `git log` before trusting this note.
- Commits so far: `cee0359` (findings F52-01 to F52-47 recorded as Open in four languages), `60fce26` (F52-08 and F52-19 fixed, catalogs, tests, record; adds F52-48), then the commit that adds this note.
- 476 unit tests pass locally on macOS (12 skipped without the optional MCP SDK). **The container suite and the GUI scripts have not been run since the baseline** at `4a0957a` (466 unit tests and 32 GUI script runs, all green).
- Push, pull request, merge and release each need the user's explicit word.

## Decisions the user made (2 December 2026)

1. Deliver findings **and fixes**. Reproduce every P1/P2 and also do undo-the-fix (mutation) runs. Reviewers are Opus subagents only; no cross-model pass. Documentation is checked for consistency, not translated page by page.
2. F52-09: the wait for the first response byte gets its own limit (about 120 s, never above the wall-clock limit); 30 s stays between chunks. Update the guides in four languages.
3. F52-08: backup validation **rejects only what breaks reads** (a padded exam date, session seconds above 10^9). Names and texts with extra spaces stay accepted; that keeps the rule from the 22 November focus-recovery review, guarded by `test_accepted_backup_subject_spacing_survives_focus_snapshot` in `tests/test_focus.py`. Done in `60fce26`.
4. F52-01: Ctrl+K in entries and text boxes only moves focus to search and deletes nothing.
5. Followed existing precedent without asking: F52-02 keeps AI drafts while the same deck stays open; F52-39 uses neutral count phrasing, as R33-10 did.

## Plan (approved by the user) and where it stands

| Phase | What | Status |
| --- | --- | --- |
| 0 | Branch, rebuild the test image, baseline in the container and locally | Done |
| 1 | Nine read-only Opus reviewers, one per unit (Store and domain; backup, restore, locks; imports and helpers; shell and lifecycle; study pages; background panels; AI, network, MCP; presentation and i18n; CI, packaging, tools), plus a scripted documentation check | Done |
| 2 | Lead re-runs every P1/P2 reproduction, removes duplicates, records findings as Open and commits before any fix | Done (`cee0359`) |
| 3 | Mutation runs on critical modules in isolated copies, no new dependency | Done; results not yet in the record |
| 4 | Fixes on this branch, failing test first; all confirmed P2, P3 where small and safe; documentation labels; changelog, safeguards and lessons; one independent re-review of the final diff | Started: 2 of 48 fixed |
| 5 | Rebuild the image, full container suite, re-run surviving mutants against the new tests, documentation check, honest report of what did and did not run | Not started |

Rules for the whole run: no native GUI windows (container only; arrange a native macOS run with the user first); never the normal user database; a subagent's report is not proof until the lead has re-run it; stop and ask the user when a fix would change the schema, visible behaviour or the design.

## In progress: F52-07 (a small PDF bypasses the memory cap)

Measured before any fix: an 8.5 KB PDF that invokes one 7.9 MB form five times takes the PDF helper to 1.05 GB in 4.9 s.

Facts about the installed pypdf 7.1.1, read from its source or probed (do not rely on memory of older versions):

- `xform_maximum_invocations_per_extraction` (default 5000): at the limit pypdf logs a warning and **silently skips further form content; it does not raise**. Lowering it does not bound memory and would cut honest pages without setting `truncated`. Do not use it as the fix.
- `page.extract_text(visitor_text=...)` is called after each text flush. On the hostile file that is one call with the form's whole text per invocation, and the chunk sizes add up to the returned text.
- An exception raised in `visitor_text` propagated out of `extract_text`. One raised in `visitor_operand_before` inside a form was **swallowed** ("Impossible to decode XFormObject", empty result).

Planned fix: in `pdf_text._read`, collect the page text through `visitor_text` and stop the page with a private exception once it has contributed the remaining character budget; keep the collected text and report `stopped='characters'`.

**Check first:** the probe raised on the very first `visitor_text` call, an empty chunk that may be outside the form. Confirm that raising on a non-empty chunk, while pypdf is inside the form, also propagates. If it is swallowed there, stop another way. Then: a failing test with a small hostile PDF (assert the early stop and bounded text; never allocate gigabytes in the suite), the fix, an undo-the-fix check, and the 5 × 7.9 MB measurement again.

## Remaining fixes, suggested order

- Fast loop (pure Python, unit tests): F52-07, F52-09, F52-11, then F52-16, 17, 18, 20, 22, 25, 26, 33, 35, 36, 41, 45, 48.
- Slow loop (container; the image holds a copy of the sources, so rebuild after changes): F52-01, F52-02 to F52-06, F52-10, then F52-12, 13, 14, 15, 27 to 32, 38, 39, 40.
- Documentation and CI: F52-42, 43, 44, 46, 47. Stale labels to search for in all four languages: "Schema remains 8", "Current schema is 9", "Published version is v0.18.1", "targets v0.19.0", "targets v0.18.1".
- Leave Open with a stated reason unless a small safe fix appears: F52-21, 23, 24 (Windows or hard-link behaviour, never run), F52-34, 37.

## Mutation runs

Three Opus agents, each in its own copy of `cee0359`: 106 mutants tried, 74 killed, 31 survived, 1 equivalent. The lead re-ran three survivors on `60fce26` (statistics counting unfinished attempts, lock file deleted on close, model-supplied `correct_option` trusted): all three survive. The agents' runners used `unittest discover`, so their kills are real test failures, not import errors. The 74 kills were not re-run by the lead.

A check from the first mapping pass was refuted: the invalid-backup tests do not pass for the wrong reason; each subtest is rejected by its own branch.

Tests to add for the survivors:

- **Store and domain:** revision check in `rate_flashcard` (unit level; `check_flashcards.py` already covers it); `expected_revision` in `begin_tutor_turn`; `start_practice_retry` must clear the difficulty (use a source test started with a difficulty); `delete_question` when only the topic or only the correct option changed; Statistics must exclude unfinished attempts (`test_in_progress_and_discarded_attempts_are_not_results` does not guard it; the agent blames a fixed date against the real clock, which the lead has not verified); low value: focus revision check, error type of discard while owning, plain `BEGIN` in `update_question`.
- **Backup and locks:** wrong `name_key` for subject, topic or deck; completed attempt without `completed_at`; ID sequence behind the highest ID; pending Tutor turn that is not the last; snapshot integrity check; restore row-count and comparison check (masked by the structure check); the deadline never timing out (ties in with F52-20); hard-link checks before and after locking; **the lock file must survive close** (documented rule, no test); two helpers racing (flaky detection); plan file as symlink or hard link; receipt with a relative path or control characters.
- **Imports and helpers:** byte limit with a BOM; a duplicated header name when all columns are present; the in-file duplicate key must include the topic; empty or two-letter correct option; `front,back,front` header; plain `BEGIN` in `import_questions`; `truncated` after a page or time stop (the app never reads it); a second helper reply; **a model-supplied `correct_option` must be ignored**; notes fence escape for upper-case and spaced tags.

## Still owed before hand-over

- Mutation totals and the survivor tests in the Resolution part of the record, in four languages. Consider one more row for tests that guard nothing, including the import trap below.
- The status of each fixed finding, in all four record files, in the commit that fixes it.
- Unreleased changelog entries in four languages; new safeguards in the topic files here; a dated lesson in `docs/SESSION_LESSONS.md` and its translations.
- Image rebuild and the full container suite; one fresh Opus re-review of the final diff that gets the diff and not the lead's conclusions.
- Never run and to be reported as such: native macOS and Tk 9, Windows, a real Ollama model.
- Residual of F52-08: a database that already holds a padded exam date from an earlier restore still fails when the Dashboard reads it. Making the reader tolerant was not requested.

## Lessons from day one

- Run one test module with `python -m unittest discover -s tests -p test_NAME.py`. The form `python -m unittest tests.test_NAME` fails to import `test_pdf_text`, `test_note_generation`, `test_tutor` and `test_v033_review`, which import helper modules from `tests/` by bare name, and reports "Ran 1 test … errors=1".
- A new user-visible error message needs a key in all four `soskuska/i18n/*.json` files. The catalogs are exactly `json.dumps(indent=2, ensure_ascii=False)` plus a newline, and new keys go **at the end**: only about the first 618 keys are sorted.
- In the translated record, Czech and Slovak use „…“ and Russian «…»; take button names from the catalogs; established terms are "obnova soustředění" (cs), "obnova sústredenia" (sk) and "восстановление занятия" (ru).
- Check a line reference in the file before writing it into the record; two copied from a reviewer's report were off by a few lines.
- A stricter fix can collide with an older deliberate rule. The first version of F52-08 broke an existing test that encodes the 22 November decision; the collision went back to the user instead of being settled by editing the test.
- Reviewer probes are kept in `.local-data/review/<unit>/` (ignored by Git, on the first machine only).
