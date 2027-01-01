"""The unseen opening that failed or was cut off is tried again by a setup only. Every start of the game goes on without it. No game data.

The idea and the first form of this test come from my port of Tokyo Xtreme Racer Zero (1 January 2027)."""

import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("warm_stage", Path(__file__).with_name("Warm-Stage.py"))
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)


class OneAttempt(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        serial, version = next(iter(stage.SETUP_INPUT))
        self.args = dict(cache=root / "cache", disc=root / "disc.iso", compiler=Path("clang++"), runner=root / "ps2run", serial=serial, version=version)

    def call(self, run, progress):
        """A setup or a start of the game. Returns how often the game has been played unseen so far and what the player was told."""
        with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.suppress(SystemExit, OSError, subprocess.SubprocessError):
            stage.warm(SimpleNamespace(**self.args, progress=progress))
        return run.call_count, said.getvalue()

    def test_only_a_setup_tries_again(self):
        ends = (("cut off", SystemExit(143)), ("failed", OSError("made up")), ("crashed", subprocess.CalledProcessError(1, "ps2run")))
        for first in (True, False):  # the first attempt is a setup's, or a start's
            for how, error in ends:
                with self.subTest(how, first=first), mock.patch.object(stage, "run_bounded", side_effect=error) as run:
                    self.args["runner"].write_bytes(f"{how} {first}".encode())  # another build
                    self.assertEqual(self.call(run, first)[0], 1)
                    for _ in range(2):
                        tries, said = self.call(run, False)
                        self.assertEqual(tries, 1)
                        self.assertIn("--prepare tries it again", said)
                    self.assertEqual(self.call(run, True)[0], 2)
                    self.assertEqual(self.call(run, False)[0], 2)

    def test_the_note_is_not_taken_for_a_finished_preparation(self):
        """FolderLine.cs and Tidy-Build.py look for .easy-setup-*: a moved game would keep a build that cannot be linked any more."""
        with mock.patch.object(stage, "run_bounded", side_effect=SystemExit(143)) as run:
            self.args["runner"].write_bytes(b"runner")
            self.call(run, True)
        self.assertEqual([file.name for file in self.args["cache"].glob(".*")], [".opening-tried"])
        self.assertEqual(list(self.args["cache"].glob(".easy-setup-*")), [])


if __name__ == "__main__":
    unittest.main()
