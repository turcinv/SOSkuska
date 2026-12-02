"""Compare two tools/evaluate_ai.py result files on the same measures.

Usage: python tools/compare_ai_eval.py BEFORE.json AFTER.json

Draft measures are recomputed from the saved items with the current checks in
note_generation.py, so an older run (made before those checks existed) is
scored the same way as a new one. Prints a plain-text table; writes nothing.
"""
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'soskuska'), str(ROOT / 'tools')]
import evaluate_ai  # noqa: E402  (sample notes)
from note_generation import asks_two_things, long_answer, missing_numbers, question_key  # noqa: E402


def notes_for(case):
    return evaluate_ai.INJECTION if case['notes_language'] == 'en-injection' else evaluate_ai.NOTES[case['notes_language']]


def draft_measures(run):
    cards = questions = long = missing = repeated = valid = returned = two = 0
    answers = []
    for case in run['generation']:
        valid += case.get('valid') or 0
        returned += case.get('returned') or 0
        notes, seen = notes_for(case), set()
        for item in case.get('items', []):
            fields = item['fields']
            if case['kind'] == 'cards':
                cards += 1
                prompt, answer, extra = fields[0], fields[1], ''
                wrong = ()
            else:
                questions += 1
                prompt, answer, extra = fields[0], fields[1 + fields[5]], fields[7]
                wrong = [option for index, option in enumerate(fields[1:5]) if index != fields[5]]
            answers.append(len(answer))
            long += long_answer(case['kind'], answer, wrong)
            two += asks_two_things(prompt)
            missing += bool(missing_numbers(' '.join([prompt, answer, extra]), notes))
            # Production treats multiple-choice drafts as the same only with the same correct answer.
            key = question_key(prompt) if case['kind'] == 'cards' else (question_key(prompt), question_key(answer))
            repeated += key in seen
            seen.add(key)
    return {'valid / returned': f'{valid} / {returned}', 'cards': cards, 'questions': questions,
            'asks two things': two, 'long answers': long, 'drafts with numbers not in notes': missing,
            'repeated questions kept': repeated,
            'answer length median / max': f'{statistics.median(answers) if answers else 0:.0f} / {max(answers, default=0)}'}


def mode_measures(run):
    rows = {}
    for case in run['study_modes']:
        key = f"{case['mode']} · {case['question'][:18]}"
        rows[key] = f"{case.get('characters', 0)} ch, {case.get('reply_language')}, asks={case.get('asks_question')}"
    return rows


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    before, after = (json.loads(Path(name).read_text(encoding='utf-8')) for name in sys.argv[1:])
    print(f"{'measure':40} | {'before':28} | after")
    for title, measures in (('Drafts from notes', draft_measures), ('Study modes', mode_measures)):
        print(f'-- {title}')
        old, new = measures(before), measures(after)
        for key in old:
            print(f'{key:40} | {str(old[key]):28} | {new.get(key)}')


if __name__ == '__main__':
    main()
