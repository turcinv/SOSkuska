"""One isolated helper process with file-backed JSON output, polled from Tk.

No Tk import: callers poll from their own after() loop. Output goes to a
temporary file, never a pipe, so a chatty helper cannot deadlock (Windows).
"""
import json
import subprocess
import sys
import tempfile
import time

OUTPUT_LIMIT = 16 * 1024 * 1024


class WorkerJob:
    def __init__(self, command, *, timeout=60):
        """Start the helper; raises OSError when it cannot be launched."""
        self.timeout = timeout
        self.output = tempfile.TemporaryFile()
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=self.output, stderr=subprocess.DEVNULL,
                                            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0)
        except BaseException:
            self.output.close()
            raise
        self.started = time.monotonic()
        self.result = None

    def poll(self):
        """None while running; afterwards the helper's JSON result ({'state': 'unknown'} if unreadable).

        A helper that runs past the timeout is killed; the next poll reports it.
        """
        if self.result is not None:
            return self.result  # Polling again after the result is safe.
        if self.process.poll() is None:
            if time.monotonic() - self.started > self.timeout:
                self.process.kill()
            return None
        self.output.seek(0); data = self.output.read(OUTPUT_LIMIT + 1); self.output.close()
        try:
            result = json.loads(data) if len(data) <= OUTPUT_LIMIT else None
        except (ValueError, UnicodeError):
            result = None
        # Only a JSON object is a helper result; null, lists and oversized output are not.
        self.result = result if isinstance(result, dict) else {'state': 'unknown'}
        return self.result

    def kill(self):
        """Stop a helper whose result is no longer wanted; reap it later with reaped()."""
        if self.process.poll() is None:
            self.process.kill()

    def reaped(self):
        """True once a killed or finished helper has exited and its output is closed."""
        if self.process.poll() is None:
            return False
        self.output.close()
        return True

    def close(self):
        """Final cleanup when the owner is destroyed; never waits for the process."""
        self.kill(); self.process.poll(); self.output.close()
