"""Windows names every patch, Linux and macOS take the whole folder. Both have to be the same set, in the same order.

Windows also keeps the patched sources of the version before and takes the released patches off to see which are there. A released patch that
changes, moves or goes makes that update fail, so a change to one is a new patch at the end of the list."""
import hashlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
# After each release: the number of patches in it and what released() prints for them.
RELEASED = (59, "8517b01580d9459b125ddb93c77900af3f2e1335697843bbc05684536727a311")  # v0.1.21


def listed():
    script = (ROOT / "scripts/Run-Windows.ps1").read_text(encoding="utf-8-sig")
    return re.findall(r"'([\w.-]+\.patch)'", script.split("$patches = @(", 1)[1].split("')", 1)[0] + "'")


def released(count):
    digest = hashlib.sha256()
    for name in listed()[:count]:
        digest.update(name.encode() + b"\n" + (ROOT / "patches" / name).read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()


class PatchListTests(unittest.TestCase):
    def test_windows_names_every_patch(self):
        named = listed()
        folder = sorted(path.name for path in (ROOT / "patches").glob("*.patch"))
        self.assertEqual(sorted(named), folder)
        new = named[RELEASED[0]:]
        self.assertEqual(new, folder[-len(new):] if new else [], "Linux applies the patches in the order of their names")

    def test_released_patches_stay_as_they_are(self):
        self.assertEqual(released(RELEASED[0]), RELEASED[1], "a released patch changed; put the change into a new patch at the end")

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
