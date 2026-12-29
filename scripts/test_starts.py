"""The launchers of Windows, Linux and macOS start the same program in the same way."""
import ast
import contextlib
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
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

    def test_every_start_with_redirected_output_names_its_input(self):
        found = 0
        for path in sorted((ROOT / "scripts").glob("*.py")):
            if path.name.lower().startswith(("test", "check")):  # not in the packages
                continue
            for call in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and getattr(call.func.value, "id", "") == "subprocess"
                        and call.func.attr in ("run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput")):
                    continue
                names = {keyword.arg for keyword in call.keywords}
                if names & {"stdout", "stderr", "capture_output"} or "output" in call.func.attr:
                    found += 1
                    self.assertTrue(names & {"stdin", "input"}, f"{path.name}:{call.lineno}")
        self.assertGreaterEqual(found, 3)

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_the_game_starts_with_an_input_that_windows_cannot_pass_on(self):
        import _winapi
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetStdHandle.argtypes, kernel.GetStdHandle.restype = [wintypes.DWORD], wintypes.HANDLE
        kernel.SetStdHandle.argtypes = [wintypes.DWORD, wintypes.HANDLE]
        me, number = _winapi.GetCurrentProcess(), 0xFFFFFFF6  # the standard input

        def refused(handle):
            try:
                _winapi.CloseHandle(_winapi.DuplicateHandle(me, handle, me, 0, 1, _winapi.DUPLICATE_SAME_ACCESS))
            except OSError as error:
                return error.winerror

        @contextlib.contextmanager
        def standard_input(handle):
            before = kernel.GetStdHandle(number)
            kernel.SetStdHandle(number, handle)
            try:
                yield
            finally:
                kernel.SetStdHandle(number, before)

        start = runpy.run_path(str(ROOT / "scripts" / "Run-PreparedWindows.py"))["start_runner"]
        command = [sys.executable, "-I", "-c", "import sys; print('started', repr(sys.stdin.read())); sys.exit(7)"]
        # 50: a handle of a kind that cannot be duplicated, as in the players' reports. 6: a number that belongs to nothing.
        for code in 50, 6:
            handle = next((handle for handle in range(4, 40000, 4) if refused(handle) == code), None)
            if handle is None:
                print(f"no handle here that Windows refuses with {code}", file=sys.stderr)
                self.assertEqual(code, 50)  # Wine may have none
                continue
            with self.subTest(code=code), tempfile.TemporaryDirectory() as folder, open(Path(folder) / "log", "w+b") as log, standard_input(handle):
                with self.assertRaises(OSError) as failed:  # the start as it was
                    subprocess.run(command, stdout=log, stderr=log, check=False)
                self.assertEqual(failed.exception.winerror, code)
                self.assertEqual(start(command, folder, None, log, log), 7)
                log.seek(0)
                self.assertEqual(log.read().split(), [b"started", b"''"])


if __name__ == "__main__":
    unittest.main()
