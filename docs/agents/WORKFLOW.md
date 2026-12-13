# Development workflow

English instructions for development agents, referenced by [AGENTS.md](../../AGENTS.md). Read this file when its routing rule applies. Paths and commands in this file are relative to the repository root.

## Start here in a new session

1. Read this file, `README.md`, `docs/CURRENT_ARCHITECTURE.md`, and `docs/DEVELOPMENT.md` before changing the application. English is primary; Czech, Slovak and Russian translations are under `docs/cs/`, `docs/sk/` and `docs/ru/`.
2. Distinguish implemented behavior from proposals in `docs/PLANNED_ARCHITECTURE.md`. A roadmap is not an instruction to implement every feature.
3. Check the user's latest message for their current language and requested scope. Do not assume access to other chats or decisions not recorded in this workspace.
4. For users with a clean Windows machine, use `docs/WINDOWS_FIRST_RUN.md` or its Czech/Slovak/Russian equivalent. These guides cover installing Python, obtaining/extracting sources, creating a Windows-local environment, installing dependencies, and launching the app. Never assume a Mac virtual environment can be copied to Windows or that the user has access to a private repository.

5. Read `CONTRIBUTING.md` for contribution checks and `docs/GIT_GUIDE.md` (or its Czech/Slovak/Russian version) for cloning and repository workflow. Keep the language versions aligned.

## Conversation languages

- The user may write instructions, answers, corrections, and follow-up messages in **Czech, Slovak, English, or Russian**, and may switch languages between messages. Treat all four languages as supported conversation languages.
- Respond in the language of the user's **most recent message**, unless they explicitly request a different response language. Do not force English merely because this file or the source code is in English.
- Do not translate or restate the user's messages in English unless asked. Ask a concise clarification only when meaning is genuinely ambiguous.
- Conversation language, application UI language, and documentation language are independent. The default application UI is **English**; a saved interface language selects Czech, Slovak or Russian after restart. Do not change UI labels just because the user writes in another language.
- Keep this AGENTS.md in **English**. English is the primary documentation language: root README.md, CONTRIBUTING.md, CHANGELOG.md and guides in `docs/`. Keep Czech translations in `docs/cs/`, Slovak in `docs/sk/` and Russian in `docs/ru/`. Keep matching-page language links on all guides and all four versions aligned. Do not mix languages within localized documents; preserve code identifiers, commands, paths, and literal UI labels as needed.

## Verification and documentation

- The native smoke check opens a real window and requires a graphical session. It uses a temporary database and must not modify normal user data.
- Add focused checks for persistence, timer, and scrolling changes. Avoid tests that merely duplicate static style values.
- Report what was actually verified. Syntax checking is not UI testing; synthetic events are not a manual hardware test; macOS checks do not establish Windows/Linux compatibility.
- Update current architecture, developer instructions, and known limitations with material changes. Keep English, Czech, Slovak, and Russian versions aligned; do not silently update only one language. Current code is the source of truth for implemented behavior.
- Preserve offline operation without mandatory cloud services or paid APIs. Ollama is optional and connects only after an explicit Connect/Send.
- GitHub repository: `https://github.com/turcinv/SOSkuska`. Keep it private unless the user requests a visibility change. Use the code and checked Git state to report publication status.

## Branch and pull-request policy

- Start each update on a new branch, get an independent Sol review, and open a pull request. Explain the problem, the implementation decisions, and the verification in the PR so the programmer can learn from the change.
- Never commit or push directly to `main`. Merge through a pull request only after review findings are resolved, CI is green for the current PR head, and the user explicitly approves that PR after the green result.
- Keep review fixes on the existing feature branch. Start a new feature branch for subsequent work after a PR is merged.

## Continuous integration

- `.github/workflows/ci.yml` runs for PRs targeting main, pushes to main and manual dispatch. Python 3.12 unit tests/syntax/dependency checks run on Linux, Windows and macOS; the GUI scripts in `tools/run_checks.py` (thirty-two at v0.33.2) run under Xvfb on Ubuntu. `check_studio_layout.py` budgets fresh-process startup on its own (imports plus the first Dashboard layout: at most 2 s CPU and 6 s wall) and keeps a 30 s hang guard for the whole probe. Avoid adding startup work; build optional panels on first use. `tools/run_checks.py` runs `check_studio_layout.py` as two processes of two languages each (`--languages`): all eight fresh-process probes in one process reached the 60 s per-script hang guard on slower runners on 1 December (about 7.7 s per probe there, 5.8 s on a normal runner). Split work further rather than raising the guard. `check_ui_languages.py` is split the same way since 2 December 2026 (54-68 s for all four languages in the container). Do not turn these back into whole-probe wall-clock timeouts: on 27 November a 7 s bound over startup plus all functional steps failed on loaded hosted runners while the code was unchanged.
- Keep action references pinned to verified release commit SHAs, contents permission read-only, and process/job timeouts. CI does not publish releases or deploy. Avoid duplicate feature-branch push and PR runs.
- CI results are automated coverage, not manual platform or hardware verification. Native Aqua Quit and Tk 9 trackpad behavior still require the Mac checks. Do not claim those are tested by the Linux GUI job.
- Read failed job logs, fix the cause and keep fixes on the same PR branch. Do not disable a meaningful failing check to obtain a green status. Branch protection is not configured by this workflow.


## Review and release workflow learned from this project

- For implementation features, run the relevant checks and request an independent Sol review at medium effort; apply findings on the same feature branch and re-review affected fixes. Use another reviewer/model only when requested. Documentation-only maintenance does not automatically need a subagent or GUI suite.
- Open a PR with concrete behavior, actual validation and remaining limitations. Attach it to the current chat when the app provides that tool. Inspect CI and fix meaningful failures on the same branch; do not weaken checks to get green results.
- The user authorizes merging and publishing separately from ordinary feature implementation. A request to merge and create a release authorizes the necessary release-label PR and publication steps. Never infer merge authorization just from green CI.
- A new feature normally increments the minor version while the project is 0.x; a fix-only release increments the patch. Check existing tags/releases before choosing the next number. Never invent historical release tags.
- Align `APP_VERSION` and the footer in `soskuska/app.py`, all four READMEs, changelog headings and architecture status. Preserve previous release entries. Make release-label changes through a branch/PR, then tag the exact merged commit and publish release notes for that tag. Do not publish a tag with stale footer/unreleased labels.
- Release-label pattern used since v0.28.0: replace current-version labels such as "Published/Released version is …" and release links in all four languages. Keep historical `## <version>` headings and "first released in" notes. Turn each language's Unreleased heading (Unreleased / Nevydáno / Nevydané / Не выпущено) into the version heading. Verify that no unreleased labels remain before tagging. Feature work and fixes add their Unreleased entries in all four languages as part of the feature PR.
- Keep local checks proportionate to the change. The same review, green CI, and user approval workflow applies to label and documentation updates.
- After publication verify the release URL, tag target, clean local main and synchronization with origin. Branch cleanup is a separate request; preserve unmerged work, main and release tags.
- Keep AGENTS.md concise. Put durable decisions in these topic files and dated lessons in `docs/SESSION_LESSONS.md`; do not copy the full chat or duplicate entire guides into the startup instructions.

## Uninterrupted desktop testing

The user prefers GUI checks inside the Linux test container because native windows interrupt their work. Default to `docker build -f Dockerfile.tests -t soskuska-tests .` followed by `docker run --rm --init --network none --cpus 2 --memory 2g soskuska-tests`. No host display/data mounts; use disposable databases. Rebuild after source changes. See [Container tests](../CONTAINER_TESTS.md). Run native Mac UI checks only for required Aqua/Tk9/platform coverage and arrange the visible run with the user first. Container coverage is Linux only. CI shares the bounded GUI script list in `tools/run_checks.py`; keep new checks in that list.

## Windows build evidence

The fifth CI job builds the Windows x64 portable ZIP on Windows, extracts that exact archive, checks the frozen GUI and console helpers from isolated temporary paths, and uploads ZIP/checksum/report for 14 days. It does not publish releases. Manual clean-machine, hardware/DPI and real-model acceptance remain separate unchecked evidence in docs/WINDOWS_ACCEPTANCE.md. Keep portable guides in all four languages. Do not call a hosted smoke check a manual Windows acceptance pass.

When publishing a Windows release, align labels via PR first, then obtain the checked portable ZIP/checksum/report from the main CI run for the exact merged tag target. Verify the run head SHA and ZIP checksum before uploading assets. Do not reuse a PR synthetic-merge artifact or earlier-version binary. Wait for the Windows build/acceptance job; publishing sources alone is insufficient when promising a portable download.

Appearance gate satisfied on 22 November 2026: the user confirmed v0.15.0 testing complete and authorized merging PR #32. The feature is released in v0.16.0. Future feature/fix PRs still need their own review and explicit merge/release authorization; do not keep applying the completed v0.15.0 gate. See [Next steps](../NEXT_STEPS.md).

## Agent environment on the prepared Mac (recorded 27 November 2026)

- **Shell is fish.** There are no heredocs, `<<` or `$(...)`, and unquoted globs such as `--include=*.md` fail when nothing matches. Put multi-line Python or loops in a helper file under `.local-data/` (gitignored), run it, then delete it. Use the editor/search tools instead of `sed`/`grep` pipelines where possible.
- **Command policy.** Commit and push in separate commands; one command that commits a multi-line message and pushes was refused. Long chained container loops were also refused once, so put them in a script file. Name the branch explicitly in every `git push origin <branch>`.
- **Docker.** Set `DOCKER_HOST=unix:///Users/turcinv/.docker/run/docker.sock` and use `/Applications/Docker.app/Contents/Resources/bin/docker`. Rebuild `soskuska-tests` after source changes. The image contains only allow-listed files, so pass other tools on stdin (`python - <args> < tools/<tool>.py`) and copy results out with `docker cp`. Always use `--init` and a `timeout`.
- **Subagents.** A `cwd` outside `~/workspace` is refused: pass absolute repository paths in the task instead. `code-reviewer` has no shell and reviews by reading files. `kb-strategist` refuses repository work, so do translations yourself. Final messages are cut off after roughly 600–700 words: ask for a bounded, numbered list and read the whole result with `spawn_status` before calling a review complete.
- **Cross-model (Sol) review.** Spawn with `backend: codex` and check the model the receipt reports; on 27 November it reported `claude-sonnet-5.5`, so the family was not confirmed. That review still found stale-state and consent gaps that same-family reviews had missed (see [Review findings](../REVIEW_FINDINGS.md), S27).
- **Local tooling.** The MCP SDK lives in `.local-data/mcp-venv`, not in `.venv-macos`. Use `tools/make_mcp_acceptance_db.py` for sample data; captures come from `tools/capture_redesign.py` and `tools/capture_ai_drafts.py` in the test image.
