"""Mistakes that only show on GitHub: a patch that the setup refuses, a workflow that names a file which is not in Git.

Both tests from Bomberman Kart Recomp 9c46d4e and WRC II Extreme Recomp e4306dd."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Repository(unittest.TestCase):
    def test_patches_say_which_files_are_new(self):
        """git apply, as the setup uses it, refuses a new file that a section with a git header calls an old one. The program "patch" takes it."""
        for patch in (ROOT / "patches").glob("*.patch"):
            old, git = "", False
            for line in patch.read_text(encoding="utf-8").splitlines():
                if line.startswith("diff "):
                    git = line.startswith("diff --git ")
                elif line.startswith("--- "):
                    old = line.split()[1]
                elif git and line.startswith("@@ -0,0 "):
                    self.assertEqual(old, "/dev/null", patch.name)

    def test_every_file_that_the_workflow_names_is_in_git(self):
        named = set()
        for file in (ROOT / ".github/workflows").glob("*.yml"):
            named |= set(re.findall(r"(?<![\w./\\-])(?:\./)?((?:scripts|patches|docs|store-art)/[\w./-]*\.\w+|recomplauncher\.json|LICENSE)\b", file.read_text(encoding="utf-8")))
        self.assertLessEqual({"scripts/Package-Linux.sh", "scripts/New-WindowsPreview.ps1"}, named)
        try:
            top, known = (subprocess.run(["git", "-C", str(ROOT), *command], capture_output=True, text=True, check=True).stdout.splitlines()
                          for command in (["rev-parse", "--show-prefix"], ["ls-files"]))
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("not a checkout")
        if any(top):
            self.skipTest("unpacked inside another checkout")
        self.assertEqual(sorted(named - set(known)), [])


if __name__ == "__main__":
    unittest.main()
