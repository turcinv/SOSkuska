"""Isolated PDF text job; never imports Tk or opens the database."""
import argparse
import json
from pathlib import Path

from pdf_text import PdfTextError, extract_text


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['text'])
    parser.add_argument('selected', type=Path)
    args = parser.parse_args(argv)
    try:
        result = {'state': 'done', 'value': extract_text(args.selected)}
    except PdfTextError as exc:
        result = {'state': 'invalid', 'value': str(exc)}
    except MemoryError:
        result = {'state': 'invalid', 'value': 'The PDF could not be read. It may be damaged.'}
    except Exception as exc:
        result = {'state': 'error', 'value': str(exc).encode('utf-8', errors='replace').decode('utf-8')[:2000]}
    print(json.dumps(result, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
