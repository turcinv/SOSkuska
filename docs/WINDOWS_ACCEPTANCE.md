# Windows acceptance checklist

[English](WINDOWS_ACCEPTANCE.md) · [Čeština](cs/WINDOWS_ACCEPTANCE.md) · [Slovenčina](sk/WINDOWS_ACCEPTANCE.md) · [Русский](ru/WINDOWS_ACCEPTANCE.md)

Status updated 22 November 2026: the user confirmed v0.15.0 baseline testing complete and approved appearance PR #32. This checklist now targets v0.35.0; item-by-item clean-machine/DPI results are not recorded here. Leave unchecked items unverified and record device-specific evidence when testing the new release.

Record: Windows edition/build, CPU architecture, display resolution/scaling, artifact commit, SHA-256, date, tester and outcomes. Attach screenshots and reproduction details for failures. Mark each row PASS/FAIL and note the evidence; unchecked rows are not verified.

- [ ] Download, verify checksum, extract both ZIP layers and launch without Python/admin rights.
- [ ] Empty start: no sample subjects, scores or study time. Confirm the data path and restart persistence.
- [ ] Create/edit a Unicode subject, topic and four-option question; search/filter and restart.
- [ ] Import question/card CSVs, reject an invalid file, cancel preview, retry a failed write safely.
- [ ] Create/reveal/rate flashcards; confirm the schedule/history persists.
- [ ] Start a timed/untimed practice, save answers, close/reopen to resume, finish and inspect results. Browse more than 20 completed attempts and filter history.
- [ ] Run/pause/finish a focus session; verify saved real time and Statistics.
- [ ] Save/restart in English, Czech, Slovak and Russian; check long/Cyrillic labels, preserved content and independent AI answer language.
- [ ] At 1440×900 and 1024×700, check resizing, scrolling including nested text, keyboard navigation, dialogs and 100%/125%/150% scaling where supported.
- [ ] With Ollama absent/offline, study still works. If available, explicitly connect to a real local model, stream/Stop/reconnect and reopen saved chat; record model and hardware separately.
- [ ] Export/validate/restore a disposable backup, confirm the safety copy, close/reopen and verify data. Keep other instances closed for restore.
- [ ] Close from the title bar and taskbar; re-open. Move/update the app folder without losing user data. Exercise a second instance/locked data failure and verify a useful message.

**v0.33 additions** (Light and Dark, 1024×700 and 1440×900, 100% and 150%):

- [ ] Every page opens with the same header card and fills only its main action; the Dashboard focus room is compact and subjects follow it.
- [ ] What to study today: due cards, last-test mistakes and the exam each open the right page; an open deck or question draft is not replaced.
- [ ] Retry wrong questions from a result with mistakes; the original result stays unchanged in history.
- [ ] Search ignores accents and case (`cesky` finds *Český*) in subjects, the question bank and flashcards.
- [ ] Load text from PDF: a text PDF from a folder with diacritics fills the notes; a scanned PDF and a password-protected PDF are refused with a clear message; Stop cancels; nothing is sent before Generate.
- [ ] With a real local model (optional): drafts marked ⚠ start unticked; Tutor answers are short, hints come one step at a time and Quiz me asks one question and waits. Record the model and hardware.

**v0.35.0 additions**:

- [ ] In **Focus Room**, start, pause and resume the timer. Verify that a saved full session starts a five-minute break, that **Skip break** ends it, and that Statistics counts only the study time.
- [ ] With a real Ollama model, start an **Oral exam**, confirm the server and model shown, request feedback, compare with the answer key and save an editable flashcard. Open its deck and check the card.
- [ ] In a Flashcards deck, type a search without applying it. Reopen a completed chat while offline and save a reply as a flashcard. Open its deck and verify that the unsubmitted search text is still present.
- [ ] Complete a practice test and open the knowledge map in Statistics. Check correct, wrong and unanswered counts, open a result with mistakes, and use **Practise this topic** to open setup with that topic selected.

Use [portable setup](WINDOWS_PORTABLE.md) for running/building, or [source first run](https://github.com/turcinv/SOSkuska/blob/main/docs/WINDOWS_FIRST_RUN.md) if testing the Python development route. The hosted CI report checks startup/helpers; it does not mark this manual list complete.
