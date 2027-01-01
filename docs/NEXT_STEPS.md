# Next steps

[English](NEXT_STEPS.md) · [Čeština](cs/NEXT_STEPS.md) · [Slovenčina](sk/NEXT_STEPS.md) · [Русский](ru/NEXT_STEPS.md)

Current release: **v0.37.0**, schema **12**.

## Semester feature plan

The goal is an offline exam-prep app with a consistent lavender style, a local AI tutor and Mochi. The table covers the app on `main`, including changes not yet released. See the [changelog](../CHANGELOG.md) for what has shipped in a numbered release.

| Area | Implemented | Remaining ideas |
| --- | --- | --- |
| AI Study Studio | Lavender interface, Mochi’s reply states, formatted messages, quick prompts and subject selection. | Collapsible connection controls, a dedicated review-mistakes action and clearer code formatting and a reply-generation animation. |
| Oral Exam | Subject questions, open-ended answers, feedback, progress and an editable flashcard draft. | Rehearse the full flow with the presentation machine’s local model. |
| AI answer to flashcard | Copy the prompt and reply into an editable flashcard draft, then choose a deck and save it locally. | Let AI draft a focused question and answer from the exchange, consider a subject filter for decks, and evaluate the wording with another local model. |
| Knowledge Map | Connected subject and topic nodes, practice results marked by color and symbol, topic counts per subject, search, a mistakes filter and shortcuts to questions, results, practice and flashcards. | None recorded. |
| Mochi | Waiting, writing and completion feedback in the studio, focus and break states in Focus Room, a setting to disable Focus Room animations, a short reaction on practice results, and contextual tips on the Dashboard and in Focus Room. | None recorded. |
| Focus Room | Dedicated timer, progress, celebration after a saved session and an automatic break. | Rehearse the full cycle and consider an option to start the next session after a break. |
| Visual polish | Cat logo, light and dark themes, an interactive daily focus chart, a tab highlight, a flashcard flip with answer highlighting, subject progress comparisons, Mochi illustrations for empty study screens, button hover and press feedback, and consistent headings, line icons, theme colors, and spacing across tabs. | Verify during the demo rehearsal. |
| AI integration | Selected subject context, explanations from practice results, chat-to-card, text-based PDF notes for drafting, and an offline practice suggestion from Mochi. | Evaluate improvements to PDF note preparation. |

For the demo, choose a subject, run an oral exam, answer a question, review the feedback, and save and open the resulting flashcard. Rehearse this flow before adding optional work.

## Since 26 November 2026

- **v0.27.0:** study-studio Dashboard.
- **v0.28.0:** app logo.
- **v0.29.0:** cat brand redesign ([handoff](agents/design/cat-brand/README.md)).
- **v0.30.0:** AI drafting of flashcards and questions from notes ([guide](AI_NOTE_GENERATION.md)).
- **v0.30.1:** fixes from the first real-model evaluation ([record](agents/design/ai-note-generation/EVALUATION.md)). The fixes cover app-placed answers, prompt-injection hardening, a warning for drafts not found in the notes, and study-mode language.
- **v0.31.0:** the read-only MCP server ([guide](MCP_SERVER.md), [plan](agents/MCP_SERVER_PLAN.md)): Phase 1 query layer (PR #76) and Phase 2 stdio server.
- **v0.31.1:** AI requests no longer stall when garbage collection would have run in their worker thread; MCP acceptance sample-data tool.
- **v0.31.2:** fixes for the seven 27 November review findings ([record](REVIEW_FINDINGS.md)).
- **v0.32.0:** in-app Help ([guide](IN_APP_HELP.md)).
- **v0.33.0:** one header and main action per page, What to study today, Retry wrong questions, concise Tutor replies, draft quality checks and notes from a PDF ([changelog](../CHANGELOG.md)).
- **v0.33.1:** fixes from the v0.33 review ([record](REVIEW_FINDINGS.md)).
- **v0.33.2:** first batch of F52 review fixes, including all 11 P2 findings. The remaining 26 P3 findings are tracked in the [review record](REVIEW_FINDINGS.md).
- **v0.34.0:** AI Study Studio, with Mochi, formatted replies and quick actions for drafts.
- **v0.34.1:** AI Study Studio history recovery and localized Settings guidance.
- **v0.35.0:** Oral exam practice, flashcards from AI replies, Focus Room, and practice from the knowledge map.
- **v0.36.0:** Searchable Knowledge Map with a Question Bank shortcut, plus new Focus Room animations and a setting to turn them off.
- **v0.37.0:** Knowledge Map filters and linked decks, AI Studio subject context, Statistics charts and subject comparisons, animated flashcard reveal, and visual polish across tabs.
- The earlier bright UI Steps 1–5 are historical; the cat brand supersedes their visual direction.

## Recommended order

1. **AI Study Studio on Windows and macOS.**
   - Extract and launch the portable release on a clean Windows x64 machine. Check the macOS source launch on the presentation computer. Use disposable data.
   - At 100% and 150% scaling on Windows, check both window sizes, theme changes, the four interface languages and the composer. Capture Mochi waiting, writing and finished for the semester report.
   - With a local Ollama model, check Stop after partial output, reconnecting and reopening the saved chat after restart. Record the OS, scaling, model and results in the [Windows checklist](WINDOWS_ACCEPTANCE.md).
2. **Broader AI evaluation.** Re-run `tools/evaluate_ai.py` with at least one more model (for example `llama3.2:3b`) and with long notes and 20 items. Compare with the 26 November record. Tutor streaming/Stop/reconnect/history with a real model still needs a manual pass.
3. **Teacher demo and semester report.** Drafts of the demo script, report outline and 17 screenshots are in [semester](semester/README.md); rehearse natively and fill in the placeholders.
   - Rehearse the demo natively on the presentation computer, take native screenshots if the report needs them, and fill in the placeholders.
4. **MCP acceptance with a real host.** Create sample data with `tools/make_mcp_acceptance_db.py` (see [MCP safeguards](agents/MCP.md)). Connect Claude Desktop, VS Code or Kiro to a disposable database, list subjects, run Quiz me with answers hidden, restore a backup in the app while the host is idle, and record host, versions and results in the [plan](agents/MCP_SERVER_PLAN.md).
5. **Housekeeping.** Delete merged remote branches only on explicit request; keep `main` and release tags.

Before v1.0.0, resolve acceptance findings through reviewed PRs and rerun the relevant checks. New work, merge and publication need their own authorization. No manual result is marked passed by this status update.
