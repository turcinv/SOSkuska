# F52 full review · handoff and plan

Internal working note for the branch `fix/review-f52`, first written and updated on 2 December 2026. **Temporary: fold what is durable into the topic files and delete this file before the branch is merged.** Paths are relative to the repository root. The findings themselves are in [REVIEW_FINDINGS.md](../REVIEW_FINDINGS.md) (section "Full repository review · 2 December 2026").

## State

- Branch `fix/review-f52`, from `main` at `4a0957a` (v0.33.1, schema 10). Pushed to `origin` on 2 December at the user's request; no pull request has been opened. Check `git status` and `git log` before trusting this note.
- Initial commits: `cee0359` recorded the findings, `60fce26` resolved F52-08 and F52-19 and added F52-48, and `45e75f7` recorded the push. The continuation resolves another 20 findings, including every remaining P2. Find statuses, verification and outstanding items in the four-language review record.
- The continuation rebuilt the Linux image and verified 487 unit tests with two platform skips. See the review record for the GUI and mutation results.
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
| 3 | Mutation runs on critical modules in isolated copies, no new dependency | Baseline totals and targeted continuation results are in the review record |
| 4 | Fixes on this branch, failing test first; all confirmed P2, P3 where small and safe; documentation labels; changelog, safeguards and lessons; one independent re-review of the final diff | 22 of 48 fixed, including all 11 P2. Sol 6.2 reviewed this batch and verified the three follow-up fixes |
| 5 | Rebuild the image, full container suite, re-run surviving mutants against the new tests, documentation check, honest report of what did and did not run | Checks complete for the continuation batch. Remaining findings and surviving mutations are open |

Rules for the whole run: no native GUI windows (container only; arrange a native macOS run with the user first); never the normal user database; a subagent's report is not proof until the lead has re-run it; stop and ask the user when a fix would change the schema, visible behaviour or the design.

## F52-07 resolution

The page reader uses a bounded text visitor and counts XObject draws across nested forms. A private sentinel derived from `BaseException` unwinds pypdf's nested extraction because the form handler catches ordinary exceptions. The helper keeps a prefix when either bound is reached and the UI indicates what was omitted. A normal PDF with one embedded form per page verifies the nonempty visitor path in pypdf 7.1.1 at a lowered test limit. The earlier peak-RSS measurement was not repeated.

## Remaining fixes, suggested order

- Fast loop (pure Python and unit tests): F52-20, 22, 25, 26, 35, 36, 45, 48.
- Slow loop (rebuild the test image first): F52-12, 13, 27, 29, 31, 32, 38, 39, 40.
- Documentation and CI: F52-42, 43, 44, 47. Check the stale current-version and schema labels listed in F52-47 across all four languages.
- Windows or hard-link behaviour needs platform evidence for F52-21, 23 and 24. F52-34 and 37 also remain open.

## Mutation runs

Three Opus agents, each in its own copy of `cee0359`: 106 mutants tried, 74 killed, 31 survived, 1 equivalent. The lead re-ran three survivors on `60fce26` (statistics counting unfinished attempts, lock file deleted on close, model-supplied `correct_option` trusted): all three survive. The agents' runners used `unittest discover`, so their kills are real test failures, not import errors. The 74 kills were not re-run by the lead.

The continuation caught 21 targeted reversals of its fixes. It strengthened three existing tests, then caught the unfinished Statistics attempt, the deleted lease file and the model-supplied answer position with those tests. The other surviving mutations below still need attention.

A check from the first mapping pass was refuted: the invalid-backup tests do not pass for the wrong reason; each subtest is rejected by its own branch.

Tests to add for the survivors:

- **Store and domain:** revision check in `rate_flashcard` (unit level; `check_flashcards.py` already covers it); `expected_revision` in `begin_tutor_turn`; `start_practice_retry` must clear the difficulty (use a source test started with a difficulty); `delete_question` when only the topic or only the correct option changed; low value: focus revision check, error type of discard while owning, plain `BEGIN` in `update_question`.
- **Backup and locks:** wrong `name_key` for subject, topic or deck; completed attempt without `completed_at`; ID sequence behind the highest ID; pending Tutor turn that is not the last; snapshot integrity check; restore row-count and comparison check (masked by the structure check); the deadline never timing out (ties in with F52-20); hard-link checks before and after locking; two helpers racing (flaky detection); plan file as symlink or hard link; receipt with a relative path or control characters.
- **Imports and helpers:** byte limit with a BOM; a duplicated header name when all columns are present; the in-file duplicate key must include the topic; empty or two-letter correct option; `front,back,front` header; plain `BEGIN` in `import_questions`; `truncated` after a page or time stop (the app never reads it); a second helper reply; notes fence escape for upper-case and spaced tags.

## Still owed before hand-over

- Work through the open findings above and record each verified fix in all four languages, with a matching changelog entry.
- Add coverage for the remaining high-value surviving mutations and rebuild the image for the next full run.
- Get a fresh independent review after the remaining fixes. The user authorized Sol 6.2 for the independent review of the continuation batch.
- Never run and to be reported as such: native macOS and Tk 9, Windows, a real Ollama model.
- Residual of F52-08: a database that already holds a padded exam date from an earlier restore still fails when the Dashboard reads it. Making the reader tolerant was not requested.

## Lessons from day one

- Run one test module with `python -m unittest discover -s tests -p test_NAME.py`. The form `python -m unittest tests.test_NAME` fails to import `test_pdf_text`, `test_note_generation`, `test_tutor` and `test_v033_review`, which import helper modules from `tests/` by bare name, and reports "Ran 1 test … errors=1".
- A new user-visible error message needs a key in all four `soskuska/i18n/*.json` files. The catalogs are exactly `json.dumps(indent=2, ensure_ascii=False)` plus a newline, and new keys go **at the end**: only about the first 618 keys are sorted.
- In the translated record, Czech and Slovak use „…“ and Russian «…»; take button names from the catalogs; established terms are "obnova soustředění" (cs), "obnova sústredenia" (sk) and "восстановление занятия" (ru).
- Check a line reference in the file before writing it into the record; two copied from a reviewer's report were off by a few lines.
- A stricter fix can collide with an older deliberate rule. The first version of F52-08 broke an existing test that encodes the 22 November decision; the collision went back to the user instead of being settled by editing the test.
- Reviewer probes are kept in `.local-data/review/<unit>/` (ignored by Git, on the first machine only).
