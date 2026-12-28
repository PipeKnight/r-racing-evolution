"""The launchers of Windows, Linux and macOS start the same program in the same way."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class StartTests(unittest.TestCase):
    def test_every_start_waits_for_the_same_program(self):
        # The number that a finished setup leaves behind. The window before the start opens only when it finds its own.
        places = {"AppRun": r"^runner_revision=(\S+)", "Run-Windows.ps1": r"^\$runnerRevision = '(.+)'", "Run-PreparedWindows.py": r'^RUNNER_REVISION = "(.+)"',
                  "RRacingRecomp.cs": r'RunnerRevision = "(.+)"'}
        found = {name: re.search(pattern, (ROOT / "scripts" / name).read_text(encoding="utf-8-sig"), re.M)[1] for name, pattern in places.items()}
        self.assertEqual(len(set(found.values())), 1, found)

    def test_every_start_sets_up_the_controllers(self):
        for name in "AppRun", "Run-Windows.ps1", "Run-PreparedWindows.py":
            text = (ROOT / "scripts" / name).read_text(encoding="utf-8-sig")
            for setting in "PS2_PAD_EMPTY", "PS2_PAD_LIST":
                self.assertIn(setting, text, name)


if __name__ == "__main__":
    unittest.main()
