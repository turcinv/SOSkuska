"""Isolated PDF text job; never imports Tk or opens the database.

A watchdog thread bounds the job: at pdf_text.HARD_LIMIT it prints what was read
so far and exits, and it exits at once when the app that started it is gone, so
a slow page or a crashed app never leaves a helper running.
"""
import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path

from pdf_text import HARD_LIMIT, PdfTextError, assemble, extract_text

DAMAGED = 'The PDF could not be read. It may be damaged.'


def parent_watch():
    """Return a function that is False once the starting process has exited."""
    if sys.platform == 'win32':
        import ctypes
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        handle = kernel.OpenProcess(0x00100000, False, os.getppid())  # SYNCHRONIZE
        if not handle:
            return lambda: True
        # A held handle stays valid after exit, so a reused pid cannot look alive.
        return lambda: kernel.WaitForSingleObject(ctypes.c_void_p(handle), 0) == 0x102  # WAIT_TIMEOUT
    parent = os.getppid()
    # Orphans are re-parented to init (pid 1); the app may already have gone before this ran.
    return lambda: parent != 1 and os.getppid() == parent


class Reply:
    """Print exactly one JSON line, whichever thread finishes first."""
    def __init__(self):
        self.lock = threading.Lock(); self.sent = False

    def send(self, result):
        with self.lock:
            if self.sent:
                return False
            self.sent = True
            print(json.dumps(result, ensure_ascii=True), flush=True)
            return True


def outcome(call):
    try:
        return {'state': 'done', 'value': call()}
    except PdfTextError as exc:
        return {'state': 'invalid', 'value': str(exc)}
    except MemoryError:
        return {'state': 'invalid', 'value': DAMAGED}
    except Exception as exc:
        return {'state': 'error', 'value': str(exc).encode('utf-8', errors='replace').decode('utf-8')[:2000]}


def watchdog(progress, reply, alive, hard_limit, finished):
    started = time.monotonic()
    while not finished.wait(0.25):
        if not alive():
            os._exit(1)  # Nobody reads the result any more.
        if time.monotonic() - started > hard_limit:
            if reply.send(outcome(lambda: assemble(progress))):
                os._exit(0)  # The page still being parsed cannot be interrupted otherwise.
            return


def main(argv=None, *, hard_limit=HARD_LIMIT):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['text'])
    parser.add_argument('selected', type=Path)
    args = parser.parse_args(argv)
    progress = {'parts': [], 'read': 0, 'count': 0}
    reply = Reply(); finished = threading.Event()
    threading.Thread(target=watchdog, args=(progress, reply, parent_watch(), hard_limit, finished), daemon=True).start()
    result = outcome(lambda: extract_text(args.selected, progress=progress))
    finished.set()
    reply.send(result)


if __name__ == '__main__':
    main()
