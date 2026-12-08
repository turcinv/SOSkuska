# Generate flashcards and questions from notes

[English](AI_NOTE_GENERATION.md) · [Čeština](cs/AI_NOTE_GENERATION.md) · [Slovenčina](sk/AI_NOTE_GENERATION.md) · [Русский](ru/AI_NOTE_GENERATION.md)

SOSkúška can turn pasted study notes into draft flashcards or multiple-choice questions using your optional local Ollama server. Every draft is reviewed by you before anything is saved. Ordinary study never needs AI.

## Before you start

1. Install and start [Ollama](https://ollama.com) and pull a model, for example `ollama pull llama3.2:3b`. Structured output requires Ollama 0.5 or newer.
2. In **AI Tutor**, connect and pick the model, then choose **Use Tutor choices** and **Save** in Settings. Alternatively, enter the server URL and preferred model directly in **Settings → AI**.

The generator always uses the **saved** server and preferred model shown in its panel. It never connects on its own and never uses a cloud fallback.

## Use it

- **Flashcards:** open a deck and choose **Generate with AI**.
- **Questions:** open a subject's question bank and choose **Generate with AI**.

Paste notes (up to 12,000 characters), choose how many items you want (3, 5, 10, 15 or 20) and press **Generate**. Only then are your notes sent to the server shown in the panel. You can **Stop** at any time or keep studying on other pages while it runs.

When it finishes, each draft appears with a checkbox. Questions show all four options with the correct one marked, difficulty, optional topic and explanation; the model supplies the correct answer as text and SOSkúška chooses its letter, so the marked answer always matches the explanation. Untick anything wrong or unwanted and press **Save selected**. Items that break the usual rules (empty text, duplicate options, too long) and repeated copies are listed and skipped automatically. A draft whose answer is not clearly found in your notes is marked **⚠** and starts unticked; tick it only after checking it.

## What is saved

- Selected items are saved together in one step, through the same rules as CSV import. If any selected item already exists in the deck or subject, or the deck/subject was renamed or deleted, nothing is saved and the problem is listed. Untick the listed items, or reopen the target, and save again.
- New flashcards are due immediately. Question topics are created when needed. Existing cards, questions, schedules and history are never changed.
- Your notes are not stored in the database. They stay in the panel while it is open for the same deck or subject, also after Save. Opening another deck or subject discards unsaved drafts; drafts are also discarded on Stop, Close or a new Generate.

## Limits and accuracy

AI drafts can be wrong, incomplete or not supported by your notes even though the model is told to use only them. Read every item before saving. Smaller models follow the structure less reliably; if you get "did not return valid JSON", retry or choose another model. The first response byte can take up to 120 seconds. After that, the connection can be idle for up to 30 seconds at a time. The full request is limited to 5 minutes. Changing AI settings and restoring a backup wait until generation finishes or is stopped.

Automated checks use a local test server. A first real-model evaluation on 26 November 2026 used `qwen3:4b-instruct-2507-q4_K_M` with short notes in English, Czech, Slovak and Russian. It produced valid drafts in every case and took about 8–35 seconds per request on an Apple Silicon Mac. Weak distractors still occur, so reviewing every draft remains necessary. Other models, long notes and slower hardware have not been evaluated.

## Quality checks · v0.33

Each flashcard should test one fact and each question should have exactly one correct answer; the prompts ask the model for that. After a draft arrives, SOSkúška also:

- skips a draft that asks the same question as another one (for multiple-choice, also with the same correct answer), ignoring case, accents and spacing, keeps the copy with fewer warnings and lists the skipped one;
- marks **⚠** a draft that asks two things at once (a question word before and after an "and");
- marks **⚠** a draft whose answer is long (cards over 200 characters or 30 words, correct options over 150 characters or 25 words);
- marks **⚠** a draft whose question, answer or explanation contains a number that does not appear in your notes (a decimal comma counts as a point). Wrong options may use other numbers on purpose and are not checked.

Marked drafts start unticked. These checks are reading aids: they do not judge meaning, so still read every draft before **Save selected**.

## Load notes from a PDF · v0.33

Next to the notes box, **Load text from PDF…** reads the text of a PDF (for example lecture slides or a handout) into the box. If the box already has notes, the panel asks first: **Replace notes** or **Keep notes**.

- Only the text inside the PDF is read. Scanned pages are images, and SOSkúška does not read text from images; such a PDF is refused with a message.
- Files over 20 MiB and PDFs protected with a password are refused. Save an unprotected copy first. PDFs encrypted with AES are refused even without a password, because SOSkúška does not ship the optional crypto package pypdf needs for them.
- Only the first 12,000 characters are kept, cut at a word. The panel says when text was left out.
- A very complex page can stop extraction early. The panel keeps the text already read and indicates that it is incomplete.
- Reading happens on your computer in a separate helper process. **Stop** cancels it, and nothing is sent anywhere. Check and edit the text, then press **Generate** as usual; only then are the notes sent to the server shown in the panel.
