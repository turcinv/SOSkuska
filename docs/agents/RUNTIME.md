# Runtime and lifecycle safeguards

English instructions for development agents, referenced by [AGENTS.md](../../AGENTS.md). Read this file when its routing rule applies. Paths and commands in this file are relative to the repository root.

## Scope and implementation

- This is a native Python/CustomTkinter desktop application. HTML in `soskuska-local/` is a visual reference, not its runtime implementation. Do not convert it into a website without an explicit request.
- Dashboard, My Subjects, Question bank, Practice Tests, Flashcards and Statistics exist. Subject/topic/question CRUD, optional exam dates and subject-linked focus sessions use real SQLite data. New databases start empty; no sample statistics are added. AI Tutor has optional Ollama chat with local history; Settings persists study and AI preferences with explicit Save.
- Entry point: `soskuska/app.py`. Dashboard and timer logic live there; the subject-management screen is in `soskuska/subjects.py`; SQLite operations and transactional schema migrations (user_version 11) are in `soskuska/storage.py`; question authoring lives in `soskuska/question_bank.py` with pure validation in `soskuska/content.py`; scroll compatibility is isolated in `soskuska/scrolling.py`. Storage regression tests live in `tests/test_storage.py` and run with `python -m unittest discover -s tests -v`.
- Keep sample data distinct from user records. Do not present sample metrics as actual user statistics or invent records in the user's database.

## Environment and data

Commands below are relative to the project root:

```sh
.venv-macos/bin/python soskuska/app.py --data .local-data/dev.sqlite3
.venv-macos/bin/python -m compileall -q soskuska
.venv-macos/bin/python soskuska/check_dashboard.py
.venv-macos/bin/python soskuska/check_question_bank.py
.venv-macos/bin/python soskuska/check_review_fixes.py
.venv-macos/bin/python soskuska/check_practice.py
.venv-macos/bin/python soskuska/check_practice_history.py
.venv-macos/bin/python soskuska/check_flashcards.py
.venv-macos/bin/python soskuska/check_statistics.py
.venv-macos/bin/python soskuska/check_state_fixes.py
.venv-macos/bin/python soskuska/check_tutor.py
.venv-macos/bin/python soskuska/check_settings.py
.venv-macos/bin/python soskuska/check_backup.py
.venv-macos/bin/python soskuska/check_csv_import.py
.venv-macos/bin/python soskuska/check_flashcard_import.py
```

- On this Mac use `.venv-macos`, verified with Python 3.12.13 / Tk 9.0. `.venv-desktop` uses Apple Tk 8.5, which produced an empty window. Suppressing its warning is not a fix. The default Homebrew Python also lacked `_tkinter` when checked.
- Prefer project-local environments over global installation changes. Never commit environments, caches, or local databases.
- Use temporary databases in automated checks. Use `--data` for isolated development; without it, the app opens the normal user database.
- Fresh installations use a `SOSkuska` data folder. If it does not contain a database but the legacy `ExamPrep` database exists, continue using the legacy file without copying, moving or overwriting it. Document this compatibility behavior.
- Preserve user data. Version migrations through `PRAGMA user_version` and keep changes transactional. Deleting a subject must retain historical session time and its stored name snapshot. Legacy sessions remain unassigned; never infer a subject for them.
- Operate Tk widgets only on the main thread. Future network and long-running work must not block the UI event loop. Do not share SQLite connections between threads without an explicit design.
- `main_thread_gc.install` (called first in `Dashboard.__init__`) disables automatic garbage collection and runs CPython's generation thresholds from a 200 ms Tk timer; `Dashboard.destroy` calls `uninstall`, which collects once more on the Tk thread and re-enables automatic collection only if it was on before and no worker thread is still alive. Automatic collection in a Tutor/AI worker thread finalized Tk fonts and variables there and stalled the worker for about 4 s in the container ("main thread is not in main loop"). Never call `gc.enable()` or `gc.collect()` from a worker thread; keep the regression in `check_question_explanation.py`.

## UI and compatibility

- Preserve the established dark palette, spacing, typography, and desktop navigation unless a redesign is requested. Current colors and dimensions are in `soskuska/app.py`.
- Maintain the 1440 × 900 target and 1024 × 700 minimum. Check compact layout, focus, and access to lower content after relevant changes.
- Keep private CustomTkinter access inside `scrolling.py`. Verify `_parent_canvas`, `_scrollbar`, and `_shift_pressed` when upgrading the library. Do not modify installed dependency files in virtual environments.
- Tk 9 trackpads use `TouchpadScroll` with packed signed X/Y deltas. Do not replace this support with a MouseWheel-only handler.
- Use local design references. Do not start paid Superdesign generation for routine implementation work: the user switched to local development to avoid additional design credits.

## CodeGraph

If `.codegraph/` exists at the repository root, use `codegraph_explore` or `codegraph explore "<symbols or question>"` before searching or reading source to understand code. Without an index, skip CodeGraph; do not create an index unless requested by the user.

## Reviewed lifecycle safeguards

- Keep Aqua `::tk::mac::Quit` routed to the same save/retry handler as window close. Native application-menu Quit must preserve an unsaved session when saving fails.
- Dismiss subject deletion confirmations on navigation. Compare the displayed name/content counts under the SQLite write lock before deleting; changed content requires a refreshed warning and a second confirmation.
- Subject and deck deletion states end with a fingerprint of the child rows they delete (topic/question identities and editable fields; card ids, fronts and backs). Counts alone let a same-count replacement through (S27-03). Unpack only the leading name/count fields in UI code.
- Retry pending Dashboard reads independently of date rollover, including reads that fail after a session commit; retries must never duplicate the session. Preserve the manual Finish instruction while a session is unsaved. Clear refresh-retry notices after recovery. Always re-arm the timer tick after SQLite refresh errors. Commit `active_day` and update the header only after a successful daily refresh, so a failed refresh can retry.
- Contain scrolling in scrollable text editors, including at their boundaries; short editors still allow outer-page scrolling. Forward Tk 9 touchpad gestures from editor scrollbar/border canvases to the native Text widget exactly once. Use public Text/CTkTextbox APIs in the scrolling adapter.
- `check_review_fixes.py` verifies these failures with disposable databases; the native macOS Quit probe runs in a bounded child process. Existing storage unit tests now include stale deletion protection.

## Concurrent-state review fixes

- discard_practice obtains BEGIN IMMEDIATE before reading the clock. It returns True for deletion of an unfinished attempt, False when an expired attempt was completed and kept instead. Failed writes roll back. Never delete an expired attempt before the UI timer gets a turn.
- Submit/discard confirmations pass the answers they showed (`expected_answers`, from `practice_answers`); storage raises `PracticeChangedError` under the write lock if another window changed them, and the page reloads the test and asks again (S27-02); if that reload fails the controls stay locked. Confirmations compare content, not history, so an A → B → A change still matches by design. Expiry and timer completion pass none, and an expired attempt is always saved. Automatic retries of a confirmed submit reuse the confirmed answers.
- Card saves, like deck saves, switch Save to Refresh deck after the commit; a failed deck read retries only the read (S27-04).
- MissingPracticeError is terminal. Clear the stale active/finishing state and show usable setup; do not retry missing attempts every tick. SQLite failures still retain completion retry. A setup read failure can be retried with Refresh subjects or navigation.
- Question forms pass their original content snapshot as expected_state to update_question. Compare all editable content/identity under the write lock; updated_at has insufficient precision. Preserve drafts on conflict; require reloading current content before another save. These fixes introduced no schema change (5 in v0.6.2; current schema is 11).
- New-deck draft subject choices refresh in place on load, Refresh and Save. Keep selected subject by ID across rename. If it was deleted, require an explicit replacement; preserve title/description on every refresh/read failure.
- Run check_state_fixes.py and the complete unit/native suite with temporary databases. CI includes this seventh native check. These fixes were released in v0.6.2.


## Uninterrupted desktop testing

The user prefers GUI checks inside the Linux test container because native windows interrupt their work. Default to `docker build -f Dockerfile.tests -t soskuska-tests .` followed by `docker run --rm --init --network none --cpus 2 --memory 2g soskuska-tests`. No host display/data mounts; use disposable databases. Rebuild after source changes. See [Container tests](../CONTAINER_TESTS.md). Run native Mac UI checks only for required Aqua/Tk9/platform coverage and arrange the visible run with the user first. Container coverage is Linux only. CI shares the bounded GUI script list in `tools/run_checks.py`; keep new checks in that list.

## Focus checkpoint safeguards (released in v0.17.0)

Schema 10 adds focus_runs. Preserve the exclusive persistent `.focus.lock`, five-second/on-Pause checkpointing, bounded 200 ms write contention and explicit paused recovery/discard. Never credit closed-process time or finalize twice. Completion keeps the local save-day policy; do not introduce midnight splitting. Configure visible controls before fallible reads; clear stale recovery actions on read failure and cancel discard on navigation/other recovery actions. A save failure must remain visible off-Dashboard, disable ineffective Resume and keep Close on Dashboard until Finish succeeds. Backups include committed focus records, validate the original subject-name domain and bounded integer revisions, and refuse restore over target pending focus. Run test_focus.py and check_focus_recovery.py. See [Focus recovery](../FOCUS_RECOVERY.md).

## Dashboard responsive geometry

The scrolling adapter converts actual canvas/event widths into CTk logical units, excluding the scrollbar. Use that conversion for breakpoints and label wrapping; never feed native event widths directly into scaled wraplength. Reflow on viewport width changes as well as root resize and preserve hidden panels/drafts. Compact bounds checks must measure against the actual viewport with recovery/retry visible and long selected names. Simulate startup DPI in fresh processes with scaling set before widget creation; CTk 5.2.2 scaling callbacks can re-grid hidden widgets if invoked on a live app. Native/live-monitor DPI remains separate acceptance evidence.

## Opening details in place

When a click opens a panel below its button and closes one above it, record the button's `winfo_rooty()` before the change and call `DashboardScrollFrame.keep_in_place(button, top, panel)` after it. The button stays under the pointer and moves only as far as the panel needs. Give a spacer or line `CTkFrame` an explicit small height: the default of 200 px stretches its grid row, which had spread Knowledge Map topics 200 px apart.

## Equal-column wrapping

Derive label wrap lengths in uniform responsive columns from their shared container width, with gutter/inset/rounding allowance, not each child card's rounded width. The Czech Statistics resize probe exposed alternating one-pixel allocations that rewrapped indefinitely. Only re-grid on column-mode changes and avoid configuring unchanged wrap lengths. Keep these callbacks local to destroyed-with-report containers; resizing must not reread data or replace live editors/jobs.

## Settings/data presentation helpers

`panel_layout.py` owns widget-local label wrapping and action reflow with no I/O or domain state. Bind equal-column labels to their shared source width and preserve existing widget instances. Settings `set_status` mirrors header text beside Save/Reload. In asynchronous GUI probes, handle already-finished workers before entering Tcl `wait_variable`; setting the variable before starting that wait will wait for a second write forever. Keep nested waits bounded.


## Study-studio presentation

Keep studio_widgets.py drawing/layout free of I/O. The clock must use the original active target while preferences change and reset to the next saved target after Finish. Calendar marks use the full saved subject snapshot, not the limited upcoming rail; display exact dates. Search/retry/recovery reveal uses absolute canvas coordinates through the scrolling adapter, and queued reveals cancel on navigation or explicit search. Resize only regrids existing controls. Sidebar colors have separate always-dark roles in both appearance modes. Preserve first-stage visual-feedback scope before redesigning other page compositions.

## App branding resources

`branding.py` resolves committed assets relative to its own module so source and frozen launches work from arbitrary working directories. Keep Tk icon images owned by their current root; never cache PhotoImages across interpreters. Aqua consumes only the first `iconphoto` image: supply the 512 px source. On Windows use public `iconbitmap` before `iconphoto` to prevent CustomTkinter's delayed stock-icon callback. Keep image-only sidebar labels on the navigation palette. Rebuild assets with `tools/build_brand_assets.py`; include them in both the Docker allowlist and frozen datas. Windows acceptance compares actual PE icon payloads with the ICO, since merely detecting an icon also accepts PyInstaller's default.

## Cat brand presentation

Decorative images (banner scene, avatar, paws, tile icons, sidebar tail) are drawn by `studio_widgets.py` with Pillow and carry a readable `text_color` because the live contrast audit inspects every mapped label. Keep the scene out of the compact layout: the 1024 × 700 Finish-visibility check has little vertical slack. Decorations in the sidebar belong in its weighted row and are gridded only when that row can hold them whole (`fit_sidebar_decor`), so they never clip or push navigation/footer content. Shortcuts that open editors (Add subject) must not call `show_form` over an open draft.

`empty_states.py` draws Mochi scenes from the shared face and keeps the existing localized notices alongside the art. Pass a scene for an empty study list or report. Use the plain notice for search and filter misses. Cache Pillow pixels only so each widget creates its image in the current Tk interpreter.

`FeedbackButton` paints hover and press colors through a dedicated Tk binding tag. Never give a child label the button's own window tag. Its Configure events would overwrite the size of the button's canvas drawing. Keep the existing button handler responsible for command dispatch. Tag new labels after text or image changes and cancel press work on hide or destruction. The configured palette remains available through `cget` during visual feedback.

## In-app Help

`help_page.py` is built on first `navigate('Help')`, never in `Dashboard.__init__` (startup is budgeted). Every page-hiding path (`navigate`, `open_question_bank`) must also `grid_remove` the Help page when it exists. Help is an ordinary page, not an overlay: entering it runs the normal cancellations (CSV previews, backup selection and confirmations), and `staged_work_notice` reports a cancelled preview or backup at the top of Help. Back (`back_from_help`) uses the normal reloading path (`navigate`, or `open_question_bank`, which rechecks the subject). An overlay that skipped cancellation and reloads was tried and rejected in review: it kept armed restore/deletion confirmations and showed stale views. F1 on Help is a no-op so the reading position stays; Help neither opens nor goes back while `data_restoring`. `navigate` updates the sidebar selection before fallible page reads. The 1024 × 700 sidebar has about 17 px of spare height, so Help shares the Settings row as an icon-only button; do not add another full-height sidebar row. Grid `minsize` is not scaled by CTk: convert logical sizes with `DashboardScrollFrame.native_pixels`. Help content lives in `i18n/help-<code>.json` with identical structure in all four languages; `**Label**` markers must match that language's UI catalog (`tests/test_help.py`). When a UI label, page or feature changes, update the affected help topic in all four files.

## Shared page building blocks (v0.33)

Build page headers, section cards, entries, bordered text boxes, option menus, search fields and destructive confirmation buttons with `ui_kit.py`; do not reintroduce ad-hoc CTk kwargs or page-local `wrap_labels` copies. `page_header` wraps the title in the column beside its icon badge and wraps the status against the full card width. A second Configure handler using a different width can cause oscillation on resize. Use the same heading sizes and page spacing for custom headers such as Dashboard and AI Study Studio. Rebuilt entries (Flashcards search) use `search_entry` without a variable, per the CTk 5.2.2 StringVar warning in STUDY.md. `ui_kit.Highlight` steps a widget's colors down to rest after new content appears. Give each owner its own instance, start it only after the content is usable, and cancel it before destroying the widget. `ui_kit.highlight_steps(rest)` gives the shared colors for a frame resting on `rest`. Tests that fake Tk must patch `ui_kit.wrap_labels`/`ui_kit.LocalizedOptionMenu` as well as the page module's names.

For Ctrl+K and Cmd+K, the Dashboard adds its search bindtag before the native Entry/Text class tags on Map and returns `break`. The root binding catches other focus targets. Keep the native bindings for all other editor events. Named dropdown choices use explicit localized templates so stored names stay opaque.

Check `PRAGMA user_version` before starting a migration transaction. A current or newer schema needs no write lock. Recheck under `BEGIN IMMEDIATE` when an older schema needs migration because another instance may have migrated while this one waited.

## Main actions and compact focus room (v0.33)

Each page fills (primary style) only its main action; other buttons are outlined. A panel fills one action at a time (AI drafting: Generate until drafts exist, then Save selected; CSV: Import all), and `ui_kit.set_emphasis` switches the style when the main action changes (Practice: Start test is outlined while Resume test leads). The one deliberate list exception is the Flashcards deck list, which has no page-level action: each deck with due cards fills its own Study due, and + New deck is filled only while nothing is due. Subject cards (Dashboard and My Subjects) keep their buttons outlined. The Dashboard focus room uses a 168 px `FocusClock(size=)` and a 264 × 110 scene; in the horizontal layout the subject picker and Start Studying share a row and the clock column is 196 logical px (`native_pixels`, since grid minsize is not scaled). Summary tiles stay above the focus room (`check_dashboard.py` asserts it) and remain 2 × 2 in compact windows, where four tiles would clip translated captions.
