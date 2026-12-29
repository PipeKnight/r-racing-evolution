"""The setup's progress lines and its number of compile jobs. Loads nothing from the internet.

The tests of the patched build script need bash, git and the pinned archive as a ZIP in RECOMP_BACKEND_ARCHIVE. After Drift 2 Recomp (0a9507c)."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = os.environ.get("RECOMP_BACKEND_ARCHIVE")


def text(name):
    return (ROOT / "scripts" / name).read_text(encoding="utf-8")


def bash(command, **env):
    return subprocess.run(["bash", "-c", command], env={**os.environ, **env}, capture_output=True, text=True)


@unittest.skipUnless(shutil.which("bash") and os.name != "nt", "needs bash")
class CompileJobTests(unittest.TestCase):
    def jobs(self, threads, gigabytes, given=""):
        source = text("AppRun")
        start = source.index('    if [[ -z "${PS2_JOBS:-}" ]]; then')
        block = source[start:source.index("    export PS2_KEEP_DOWNLOADS=1", start)]
        memory = f"echo 'MemTotal: {int(gigabytes * 1048576)} kB' | command awk \"$1\"" if gigabytes else "return 1"
        run = bash(f"set -euo pipefail; nproc() {{ {f'echo {threads}' if threads else 'return 1'}; }}; awk() {{ {memory}; }}\n{block}\necho $PS2_JOBS", PS2_JOBS=given)
        self.assertEqual(run.returncode, 0, run.stderr)
        return int(run.stdout)

    def test_threads_and_memory(self):
        for threads, gigabytes, wanted in ((2, 7.7, 2), (4, 15.5, 4), (8, 31.2, 8), (32, 125, 8), (16, 7.7, 4), (8, 3.8, 2), (4, 1.9, 1), (4, 0.9, 1), (4, None, 4), (None, 15.5, 4)):
            with self.subTest(threads=threads, gigabytes=gigabytes):
                self.assertEqual(self.jobs(threads, gigabytes), wanted)

    def test_a_given_number_stays(self):
        self.assertEqual(self.jobs(32, 125, given="2"), 2)


class ProgressOrderTests(unittest.TestCase):
    def test_linux_never_goes_back(self):
        tools = re.findall(r"progress (0\.\d+) ", text("LinuxPortableTools.sh"))
        steps = re.findall(r"echo 'progress (0\.\d+) ", text("AppRun"))
        self.assertEqual((len(tools), len(steps)), (1, 2))
        self.assertEqual(sorted(tools + steps, key=float), tools + steps)

    def test_windows_shows_the_tools(self):
        self.assertIn("-Progress:($Mode -eq 'Prepare')", text("Run-Windows.ps1"))
        self.assertIn("'PS2_PROGRESS'", text("Run-Windows.ps1"))
        self.assertIn("[switch]$Progress", text("VerifiedTools.ps1"))


@unittest.skipUnless(ARCHIVE and shutil.which("bash") and shutil.which("git") and os.name != "nt", "needs the pinned archive, bash and git")
class BuildProgressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(ARCHIVE) as source:
            source.extractall(cls.folder.name)
        cls.root = next(Path(cls.folder.name).glob("ps2-native-recomp-*"))
        for patch in sorted((ROOT / "patches").glob("*.patch"), key=lambda path: path.name):
            subprocess.run(["git", "apply", "--no-index", "--whitespace=nowarn", str(patch)], cwd=cls.root, check=True)

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_every_script_reads(self):
        for name in ("fetch_lib.sh", "fetch_dxc.sh", "fetch_sdl2.sh", "fetch_wgpu.sh"):
            self.assertEqual(subprocess.run(["sh", "-n", str(self.root / "scripts" / name)]).returncode, 0, name)
        for name in ("setup.sh", "setup_progress.sh", "port.sh", "runtime.sh", "build_units.sh"):
            self.assertEqual(subprocess.run(["bash", "-n", str(self.root / "scripts" / name)]).returncode, 0, name)

    def steps(self, shown):
        return [line.split(" ", 2)[1] for line in shown.splitlines() if line.startswith("progress")]

    def test_progress_of_the_build(self):
        run = f"""set -euo pipefail; cd '{self.root}'; PS2_JOBS=2; ninja_jobs=-j2; py=(python3)
            ninja() {{ for i in $(seq $STEPS); do echo "[$i/$STEPS] Building $i"; done; echo note; return "$CODE"; }}
            . scripts/setup_progress.sh; . scripts/build_units.sh; mkdir -p out; ps2_ninja out all && echo built || echo stopped"""
        shown = bash(run, PS2_PROGRESS="1", STEPS="20", CODE="0").stdout
        self.assertEqual((self.steps(shown)[0], self.steps(shown)[-1], len(self.steps(shown))), ("0.32", "0.88", 20))
        self.assertIn("Building the game, step 20 of 20", shown)
        self.assertTrue(shown.endswith("built\n"))
        self.assertEqual((self.root / "out/ninja.log").read_text().splitlines()[-1], "note")
        self.assertIn("stopped", bash(run, PS2_PROGRESS="1", STEPS="20", CODE="1").stdout)
        self.assertNotIn("progress", bash(run, PS2_PROGRESS="", STEPS="20", CODE="0").stdout)
        self.assertEqual(self.steps(bash(run, PS2_PROGRESS="1", STEPS="4", CODE="0").stdout), ["0.30"] * 4)  # a longer run follows

    def test_the_runtime_takes_its_part_of_the_bar(self):
        run = f"""set -euo pipefail; cd '{self.root}'; ROOT=$PWD; ninja() {{ for i in $(seq $STEPS); do echo "[$i/$STEPS] Building $i"; done; return "$CODE"; }}
            . scripts/setup_progress.sh; . scripts/runtime.sh; mkdir -p rt; touch rt/build.ninja; runtime_build rt || echo stopped; echo "then $build_from $build_width" """
        shown = bash(run, PS2_PROGRESS="1", STEPS="62", CODE="0").stdout
        self.assertEqual((self.steps(shown)[0], self.steps(shown)[-1]), ("0.28", "0.42"))
        self.assertIn("then 42 46", shown)
        self.assertIn("then 30 58", bash(run, PS2_PROGRESS="1", STEPS="0", CODE="0").stdout)
        self.assertIn("stopped", bash(run, PS2_PROGRESS="1", STEPS="62", CODE="1").stdout)
        self.assertNotIn("progress", bash(run, PS2_PROGRESS="", STEPS="62", CODE="0").stdout)

    def test_a_number_that_stands_still_gets_news(self):
        run = f"""cd '{self.root}'; . scripts/setup_progress.sh; {{ echo '[1/900] a'; echo '[2/900] b'; sleep 6; echo '[3/900] c'; }} | ninja_steps 30 58 Building 3>&1 > /dev/null"""
        self.assertEqual([line.split("step ")[1].split(".")[0] for line in bash(run).stdout.splitlines()], ["1 of 900", "3 of 900"])


if __name__ == "__main__":
    unittest.main()
