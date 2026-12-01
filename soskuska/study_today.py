"""Suggestions for the Dashboard's "What to study today" panel. No Tk, no SQL.

`plan` turns one `Store.study_today()` snapshot into at most three items, each
with the numbers its reason needs and the target its Open button uses:

- ``cards``: the deck with most due flashcards (plus the total across decks);
- ``mistakes``: the latest completed test, if it has wrong or unanswered items;
- ``exam``: the nearest upcoming exam and how much material its subject has.

An exam within URGENT_DAYS comes first; otherwise the order above. A test older
than MISTAKES_DAYS (by local completion day) is no longer suggested.
"""
from datetime import date, timedelta

from study_time import local_day

URGENT_DAYS = 3
MISTAKES_DAYS = 7


def plan(snapshot):
    items = []
    decks = snapshot["due_decks"]
    if decks:
        top = decks[0]
        items.append(dict(kind="cards", deck_id=top["id"], deck=top["name"], due=top["due_count"],
                          total_due=sum(d["due_count"] for d in decks), decks=len(decks)))
    last = snapshot["last_test"]
    today = date.fromisoformat(snapshot["today"])
    recent = last and date.fromisoformat(local_day(last["completed_at"])) >= today - timedelta(days=MISTAKES_DAYS)
    if recent and last["missed"]:
        items.append(dict(kind="mistakes", attempt_id=last["id"], subject=last["subject_name"],
                          missed=last["missed"], total=last["question_count"]))
    exam = snapshot["exam"]
    if exam:
        days = (date.fromisoformat(exam["exam_date"]) - today).days
        item = dict(kind="exam", subject_id=exam["id"], subject=exam["name"], days=days,
                    questions=exam["question_count"], cards=exam["card_count"], due=exam["due_count"])
        if days <= URGENT_DAYS:
            items.insert(0, item)
        else:
            items.append(item)
    return items
