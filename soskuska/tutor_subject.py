"""Build a bounded reference from a selected subject's saved materials."""
import json
import re
from itertools import zip_longest

from text_search import fold


REFERENCE_BUDGET = 4800
MAX_RECORDS = 8
TERMS = re.compile(r"[^\W_]{3,}")


def excerpt(text, limit):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def subject_reference(subject, questions, cards, prompt):
    """Rank the available excerpts by overlap, keeping the request bounded."""
    terms = set(TERMS.findall(fold(prompt)))
    question_items = [
        {"kind": "question", "topic": excerpt(row["topic_name"], 120),
         "question": excerpt(row["prompt"], 450),
         "saved_answer": excerpt(row[f"option_{'abcd'[row['correct_option']]}"], 350),
         "explanation": excerpt(row["explanation"], 450)}
        for row in questions
    ]
    card_items = [
        {"kind": "flashcard", "deck": excerpt(row["deck_name"], 120),
         "topic": excerpt(row["topic_name"], 120),
         "front": excerpt(row["front"], 350), "back": excerpt(row["back"], 450)}
        for row in cards
    ]
    items = [item for pair in zip_longest(question_items, card_items) for item in pair if item is not None]

    def relevance(item):
        keywords = TERMS.findall(fold(" ".join(value for key, value in item.items() if key != "kind")))
        return len(terms.intersection(keywords))

    items.sort(key=relevance, reverse=True)
    data = {"subject": subject["name"], "description": excerpt(subject["description"], 600), "excerpts": []}

    def encode():
        return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")

    reference = encode()
    for item in items[:MAX_RECORDS]:
        data["excerpts"].append(item)
        candidate = encode()
        if len(candidate) > REFERENCE_BUDGET:
            data["excerpts"].pop()
            continue
        reference = candidate
    return reference
