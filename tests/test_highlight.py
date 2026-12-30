"""Color steps of a short highlight, driven by a fake Tk scheduler."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "soskuska"))
from ui_kit import HIGHLIGHT_STEP_MS, Highlight


class FakeApp:
    def __init__(self):
        self.jobs = {}
        self.delays = []

    def after(self, delay, callback, *args):
        job = f"job{len(self.delays)}"
        self.delays.append(delay)
        self.jobs[job] = lambda: callback(*args)
        return job

    def after_idle(self, callback, *args):
        return self.after("idle", callback, *args)

    def after_cancel(self, job):
        del self.jobs[job]

    def run_next(self):
        job = next(iter(self.jobs))
        self.jobs.pop(job)()


class FakeWidget:
    def __init__(self):
        self.colors = []

    def configure(self, *, fg_color):
        self.colors.append(fg_color)


STEPS = tuple({"fg_color": color} for color in ("bright", "middle", "rest"))


class HighlightTests(unittest.TestCase):
    def setUp(self):
        self.app = FakeApp()
        self.widget = FakeWidget()
        self.highlight = Highlight(self.app)

    def test_first_step_is_immediate_and_the_last_step_stays(self):
        self.highlight.start(self.widget, STEPS)
        self.assertEqual(self.widget.colors, ["bright"])
        while self.app.jobs:
            self.app.run_next()
        self.assertEqual(self.widget.colors, ["bright", "middle", "rest"])
        self.assertEqual(self.app.delays, ["idle", HIGHLIGHT_STEP_MS, HIGHLIGHT_STEP_MS])
        self.assertIsNone(self.highlight.job)

    def test_cancel_stops_before_and_after_the_idle_step(self):
        for steps_run in (0, 1, 2):
            with self.subTest(steps_run=steps_run):
                self.setUp()
                self.highlight.start(self.widget, STEPS)
                for _ in range(steps_run):
                    self.app.run_next()
                painted = list(self.widget.colors)
                self.highlight.cancel()
                self.highlight.cancel()
                self.assertEqual((self.app.jobs, self.highlight.job), ({}, None))
                self.assertEqual(self.widget.colors, painted)

    def test_restart_leaves_the_first_widget_alone(self):
        second = FakeWidget()
        self.highlight.start(self.widget, STEPS)
        self.app.run_next()
        self.highlight.start(second, STEPS)
        while self.app.jobs:
            self.app.run_next()
        self.assertEqual(self.widget.colors, ["bright"])
        self.assertEqual(second.colors, ["bright", "middle", "rest"])


if __name__ == "__main__":
    unittest.main()
