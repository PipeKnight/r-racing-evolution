"""check_marked_setup.py may pass over one thing only: the site of BusyBox that refuses GitHub's machines. SAID is what the setup really said there
(run 52644215726, 30 December 2026), line breaks and all."""
from pathlib import Path
import re
import tempfile
import unittest

import check_marked_setup as check

SAID = r"""  checksum ok
  unpacking
progress 0.13 Downloading and unpacking build tool 6 of 6: busybox
Restoring busybox from its verified archive
  Could not reach https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe
  trying again in 5 seconds (try 2 of 5)
  Could not reach https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe
  trying again in 5 seconds (try 3 of 5)
  Could not reach https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe
  trying again in 5 seconds (try 4 of 5)
  Could not reach https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe
  trying again in 5 seconds (try 5 of 5)
Could not reach https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe
  The remote server returned an error: (403) Forbidden.
  To get it by hand: open https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe in a browser, save 
the file as busybox-w64u-FRP-6075-g169694ebd.exe, put it into C:\Users\runneradmin\AppData\Local\Temp\marked-c254o6pi\m
arked-prepare\RRacingRecompData\cache\setup\.stage-sqenz0wz.ev0\ps2-native-recomp-157e1781de61c1b338986a8f6350024838c04
8f1\downloads, then run this again (in the app: press Try again).
At C:\Users\runneradmin\AppData\Local\Temp\marked-c254o6pi\marked-prepare\RRacingRecompData\cache\setup\.stage-sqenz0wz
.ev0\ps2-native-recomp-157e1781de61c1b338986a8f6350024838c048f1\scripts\portable.ps1:75 char:32
+ function Fail([string]$text) { throw $text }
+                                ~~~~~~~~~~~
    + CategoryInfo          : OperationStopped: (Could not reach...ess Try again).:String) [], RuntimeException
    + FullyQualifiedErrorId : Could not reach https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe
  The remote server returned an error: (403) Forbidden.
      To get it by hand: open https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe in a browser, sa 
   ve the file as busybox-w64u-FRP-6075-g169694ebd.exe, put it into C:\Users\runneradmin\AppData\Local\Temp\marked-c2  
  54o6pi\marked-prepare\RRacingRecompData\cache\setup\.stage-sqenz0wz.ev0\ps2-native-recomp-157e1781de61c1b338986a8f   
 6350024838c048f1\downloads, then run this again (in the app: press Try again).
 """


class RefusedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.portable = Path(folder.name)
        for name in check.TOOLS:
            (self.portable / name).mkdir()
            (self.portable / name / ".installed").write_text("x")

    def refused(self, said=SAID, code=3):
        return check.only_busybox_refused(code, said, self.portable)

    def test_what_github_said(self):
        self.assertTrue(self.refused())
        # The start by double-click has no progress lines, and its lines can break elsewhere.
        bare = " ".join(SAID.split())
        for width in 40, 79, 119:
            self.assertTrue(self.refused("\n".join(bare[i:i + width] for i in range(0, len(bare), width))), width)

    def test_every_other_end_is_a_failure(self):
        self.assertFalse(self.refused(code=1))
        self.assertFalse(self.refused(code=0))
        self.assertFalse(self.refused(""))
        self.assertFalse(self.refused(SAID.replace("(403) Forbidden", "(404) Not Found")))
        self.assertFalse(self.refused(SAID.replace("The remote server returned an error: (403) Forbidden.", "Unable to connect to the remote server")))
        self.assertFalse(self.refused(SAID.replace("https://frippery.org/files/busybox/busybox-w64u-FRP-6075-g169694ebd.exe", "https://github.com/Kitware/CMake/x.zip")))
        self.assertFalse(self.refused("Could not reach https://github.com/ninja-build/ninja/x.zip\n" + SAID))
        self.assertFalse(self.refused("An attempt was made to load an assembly from a network location which would have caused"))
        # one try failed, a later one worked, and the setup ended for another reason
        self.assertFalse(self.refused("\n".join(SAID.splitlines()[:6]) + "\nInvalid extracted busybox files."))

    def test_the_other_tools_have_to_be_there(self):
        (self.portable / "mingit/.installed").unlink()
        self.assertFalse(self.refused())

    def test_busybox_itself_is_missing(self):
        (self.portable / "busybox").mkdir()
        self.assertFalse(self.refused())

    def test_the_list_of_tools_is_the_one_of_the_setup(self):
        pins = (Path(__file__).resolve().parent / "ToolIntegrity.cs").read_text(encoding="utf-8")
        self.assertEqual({*check.TOOLS, "busybox"}, set(re.findall(r'\{"([\w-]+)", "[0-9a-f]{64}"\}', pins)))

    def test_trouble_without_busybox(self):
        cache = self.portable.parent / f"{self.portable.name}-none"
        self.assertEqual(check.trouble("progress 0.28 Translating the program of the game\n", cache), [])
        self.assertTrue(check.trouble("UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d", cache))
        self.assertTrue(check.trouble("scripts/cxx.sh: line 12: stat: command not found", cache))



if __name__ == "__main__":
    unittest.main()
