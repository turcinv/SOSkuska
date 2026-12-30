# Statistics (introduced in v0.6.0)

[English](STATISTICS.md) · [Čeština](cs/STATISTICS.md) · [Slovenčina](sk/STATISTICS.md) · [Русский](ru/STATISTICS.md)

## v0.23.0 — Statistics and AI Tutor design

Statistics groups the period selector and Refresh in a header, with three summary cards side by side on wide screens or stacked in compact windows. Subject and daily activity remain below, with readable wrapped labels. Resizing preserves the existing report and does not query the database; failed Refresh keeps the prior snapshot. Definitions, weighted accuracy and self-rating counts are unchanged.

Select a day in the chart to see its saved focus time, completed tests and flashcard reviews. You can also move to the chart with Tab and change days with the Left and Right arrow keys.

Select Last 7 days, Last 30 days or All time. Statistics shows saved focus time/sessions, question-weighted accuracy for completed practice tests, flashcard self-rating counts, subject time and daily activity. Refresh or reopening loads a new snapshot. These numbers do not measure mastery.

## What the numbers mean

- **Focus:** saved nonzero sessions only; running/unsaved time is excluded. Study days have saved focus time.
- **Practice Tests:** completed attempts only, grouped by completion date. Accuracy = correct answers / all questions; each question has equal weight and unanswered questions count incorrect. Unfinished/discarded attempts are excluded. No invented percentage appears when no tests are completed.
- **Flashcards:** stored Again / Hard / Good / Easy ratings, including repeated reviews of the same card. These are self-assessments, not accuracy or mastery. Practice and flashcards never add focus time.

## Periods and retained history

The periods include today and the preceding 6 or 29 local calendar days. All time includes everything through today, but the daily chart covers only the latest 30 days. Future calendar days are excluded. Focus sessions use their stored local day; practice/review UTC timestamps convert using the current system time zone. Changing zone may rebucket historical events. A focus session crossing midnight stays entirely on its save day.

Reports include history beyond Flashcards’ 20-row review-history display limit. Deleting a subject, card or deck does not remove retained historical results. Existing subjects group by ID/current name; unavailable subjects group by saved name, and unnamed legacy sessions appear as Unassigned sessions. Deleted subjects with identical names may merge into one row. Each view shows up to 50 groups with activity for its metric. Summary totals and focus shares include all matching activity.

Use Subject progress to compare subjects in the selected period. Saved focus time shows time, sessions and each subject’s share of all saved time. Practice accuracy shows correct answers out of all questions and the number of completed tests, with the lowest accuracy first.

Choose **Practise this topic** on the knowledge map to open test setup for that subject and topic. The shortcut is available when the question bank contains a matching topic with questions. The map keeps names from completed tests, so a renamed topic may need another completed test to appear under its current name.

The Knowledge Map groups topics into connected branches by subject. Select a subject to collapse or expand its branch. Each topic node shows its percentage of correct answers in the selected period. The mark **✓** means every question was correct and **!** means some were wrong or unanswered. A subject counts its topics with each mark, including topics on other pages or hidden by the mistakes filter. Select a topic to see the counts and available practice or review shortcuts.

Use **Search map topics** to find a topic or subject across all pages of the selected period. Choose a result to open its branch and jump to the topic. Use the Up and Down arrow keys to highlight a result, then press Enter to open it.

Select **Only topics with mistakes** to show topics with wrong or unanswered questions in the selected period. Search uses the same filter. Open a topic and choose **Practise this topic** when the current question bank has questions for it.

Choose **Open flashcards** on a topic in the Knowledge Map to see its linked decks. For existing decks, use **Edit deck → Topic (optional)** to assign a topic from the same subject. A new deck created from the filtered list is linked automatically. Deleting a topic removes the link and keeps the deck and cards. The map uses the same live subject and saved topic name to resolve both the question and flashcard shortcuts.

Choose **Open questions** to see a topic in the Question Bank, including topics without current questions. A saved topic needs a matching live subject and topic. For an uncategorized result, the shortcut selects **No topic**. Existing search text stays in place.

## Implementation and limits

`statistics_page.py` renders the report and `study_statistics.py` runs the queries through `Store.statistics()`. The queries share one read transaction. Statistics uses the existing database schema and dependencies. Refresh manually or reopen the page to update the report. If a read fails, the previous report stays visible with a retry notice.

Export, custom date ranges, subject filters and advanced charts remain future work. AI Tutor provides separate optional chat with local history through Ollama.
