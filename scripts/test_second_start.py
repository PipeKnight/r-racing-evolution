"""A second start while the game runs is refused. The game would open without a memory card. After TOCA Race Driver 3 (8438146)."""
from importlib import util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
MESSAGE = "The game is already running. Close it before you start it again."
spec = util.spec_from_file_location("prepared", SCRIPTS / "Run-PreparedWindows.py")
prepared = util.module_from_spec(spec)
spec.loader.exec_module(prepared)


class SecondStart(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        self.lock = self.data / "rre-slus-20721.ps2.lock"

    @unittest.skipUnless(os.name != "nt" and shutil.which("flock"), "the start script of Linux and macOS")
    def test_linux(self):
        import fcntl
        text = (SCRIPTS / "AppRun").read_text(encoding="utf-8")
        block = text[text.index("if [[ $save == 1 && $mode == play ]]; then"):]
        block = block[:block.index("\nfi\n") + 4]
        self.assertLess(text.index(block), text.index('--settings "$data/keys.ini"'))

        def start(save=1, mode="play"):
            script = f"set -euo pipefail; fail() {{ echo \"$2\"; exit $1; }}; data=$1 serial=SLUS-20721 save={save} mode={mode}\n{block}\necho plays"
            run = subprocess.run(["bash", "-c", script, "bash", str(self.data)], capture_output=True, text=True)
            return run.returncode, run.stdout.strip(), run.stderr

        self.assertEqual(start(), (0, "plays", ""))
        self.assertEqual(start(), (0, "plays", ""))  # the file stays behind, the lock does not
        with self.lock.open("w") as game:
            fcntl.flock(game, fcntl.LOCK_EX)
            self.assertEqual(start(), (3, MESSAGE, ""))
            self.assertEqual(start(save=0), (0, "plays", ""))  # such a start needs no card
            self.assertEqual(start(mode="prepare"), (0, "plays", ""))
        self.assertEqual(start(), (0, "plays", ""))

    def start(self, no_save=False):
        backend, setup = self.data / "backend", self.data / "setup"
        runner = backend / "build/native-slot"
        compiler = setup / "portable/llvm-mingw/bin/clang++.exe"
        for file in (runner / "ps2run.exe", runner / "SDL2.dll", compiler):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
        (runner / ".rre-ready").write_text(prepared.RUNNER_REVISION, encoding="utf-8")
        args = SimpleNamespace(SetupDirectory=setup, DataDirectory=self.data, Options="", Headless=True, NoSave=no_save, FrameLimit=0)
        with patch.object(prepared, "start_runner", return_value=0) as run, patch.object(prepared, "ensure_pthread_runtime"), patch.object(prepared, "report_video"), patch("builtins.print"):
            prepared.launch(args, Path("disc.iso"), backend, {"serial": "SLUS-20721", "version": "1.00", "video": "NTSC"}, "slot")
        return run.call_args.args[0]

    def refused_and_played(self):
        with self.assertRaisesRegex(OSError, MESSAGE):
            self.start()
        self.assertNotIn("--memcard", self.start(no_save=True))

    def test_windows(self):
        self.assertIn("--memcard", self.start())
        self.lock.touch()  # a crash left it behind
        self.assertIn("--memcard", self.start())
        opened = open

        def held(file, *rest, **more):  # what Windows says while the game holds the file
            if str(file) == str(self.lock):
                raise PermissionError(13, "Permission denied")
            return opened(file, *rest, **more)

        with patch("builtins.open", held):
            self.refused_and_played()

    def hold(self):
        """The file as the runner holds it (FileLock in os.cpp): shared with nobody, gone when it is closed."""
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        kernel.CreateFileW.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.CreateFileW(str(self.lock), 0xC0000000, 0, None, 4, 0x04000080, None)
        self.assertNotIn(handle, (None, wintypes.HANDLE(-1).value))
        return lambda: kernel.CloseHandle(handle)

    @unittest.skipUnless(os.name == "nt", "needs Windows")
    def test_windows_with_a_file_that_is_held(self):
        close = self.hold()
        try:
            self.refused_and_played()
        finally:
            close()
        self.assertIn("--memcard", self.start())

    @unittest.skipUnless(os.name == "nt", "needs Windows")
    def test_the_first_start_of_windows(self):
        text = (SCRIPTS / "Run-Windows.ps1").read_text(encoding="utf-8-sig")
        block = text[text.index("    if (!$NoSave -and $Mode -ne 'Prepare') {"):text.index("    # One place turns the settings")]
        gate = text[text.index("try { $lock = "):text.index("$discHandle = $null")]
        script = self.data / "part.ps1"
        script.write_text(f"""param($DataDirectory, $Mode, [switch]$NoSave)
$ErrorActionPreference = 'Stop'
$setup = $DataDirectory
$identity = [pscustomobject]@{{ serial = 'SLUS-20721' }}
try {{
{gate}
{block}
'plays' }} catch {{ $_.Exception.Message }}
""", encoding="utf-8")

        def start(mode="Play", *more):
            shell = Path(os.environ["SystemRoot"], "System32/WindowsPowerShell/v1.0/powershell.exe")
            return subprocess.run([str(shell), "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script), str(self.data), mode, *more],
                                  stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip()

        self.assertEqual(start(), "plays")
        close = self.hold()
        try:
            self.assertEqual((start(), start("Prepare"), start("Play", "-NoSave")), (MESSAGE, "plays", "plays"))
        finally:
            close()
        self.lock.touch()
        self.assertEqual(start(), "plays")
        self.lock = self.data / ".setup.lock"
        close = self.hold()
        try:
            self.assertIn("Another start is preparing the game", start())
        finally:
            close()


if __name__ == "__main__":
    unittest.main()
