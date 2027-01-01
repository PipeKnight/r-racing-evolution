"""Verify disc revisions and warm-up isolation without game data."""

import importlib.util
import io
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("warm_stage", Path(__file__).with_name("Warm-Stage.py"))
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)
spec = importlib.util.spec_from_file_location("made_up", Path(__file__).with_name("test_vector_programs.py"))
made_up = importlib.util.module_from_spec(spec)
spec.loader.exec_module(made_up)


class OpeningCache(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        serial, version = next(iter(stage.SETUP_INPUT))
        self.args = SimpleNamespace(cache=self.base / "cache", serial=serial, version=version,
                                    compiler="compiler", runner=self.base / "runner", disc="my disc.iso", progress=False)
        self.args.runner.write_bytes(b"runner")
        self.suffix = ".dll" if os.name == "nt" else ".so"

    def compile(self, command, work, env, log, limit=900, look=None):
        card = Path(command[command.index("--memcard") + 1])
        self.assertEqual(card.parent, work)
        self.assertEqual(work.parent, self.args.cache)
        self.assertFalse(card.exists())
        self.assertNotIn("PS2_PAD_SCRIPT", env)
        self.assertNotIn("PS2_AUDIO_DUMP", env)
        self.assertEqual(Path(env["PS2_VU0_RECORD"]), work / "vu0")
        self.assertEqual(env["PS2_THREADS"], "0")
        self.assertEqual(env["PS2_VU_LIVE_DRAIN"], "1")
        card.write_bytes(b"throwaway profile")
        cache = Path(env["PS2_VU_LIVE"])
        self.assertEqual(cache.parent, work)
        cache.mkdir(exist_ok=True)  # it holds what is known already
        (cache / ("00000001-example" + self.suffix)).write_bytes(b"test")
        frames = int(command[command.index("--frames") + 1])
        log.write_text(f"stopped after {frames} frames", encoding="ascii")

    def test_interrupted_repair_preserves_manual_driver_and_clears_marker(self):
        with patch.object(stage, "run_bounded", side_effect=self.compile):
            stage.warm(self.args)
        cache = self.args.cache
        marker, = cache.glob(".easy-setup-*")
        next((cache / "vu").glob("*")).write_bytes(b"")
        with patch.dict(os.environ, PS2_GPU_BACKEND="vulkan"):
            with patch.object(stage, "run_bounded", side_effect=OSError("test failure")) as run:
                with self.assertRaises(OSError):
                    stage.warm(self.args)
                self.assertEqual(run.call_args.args[2]["PS2_GPU_BACKEND"], "vulkan")
        self.assertFalse(marker.exists())
        self.args.progress = True  # a start goes on without it, see test_one_attempt.py
        with patch.object(stage, "run_bounded", side_effect=self.compile) as run:
            stage.warm(self.args)
            stage.warm(self.args)
            self.assertEqual(run.call_count, 1)
        self.assertTrue(marker.exists())

    def test_isolated_cache_repair_and_reuse(self):
        with patch.dict(os.environ, PS2_PAD_SCRIPT="external", PS2_AUDIO_DUMP="external"):
            with patch.object(stage, "run_bounded", side_effect=self.compile) as run:
                stage.warm(self.args)
                stage.warm(self.args)
                self.assertEqual(run.call_count, 1)
                self.assertEqual(list(self.base.rglob("*.ps2")), [])
                next((self.args.cache / "vu").glob("*" + self.suffix)).unlink()
                stage.warm(self.args)
                self.assertEqual(run.call_count, 2)

    def test_vu0_build_is_slot_local_and_recovers_failed_link(self):
        backend = self.base / "native backend"
        build = backend / "build" / "native-example"
        build.mkdir(parents=True)
        runner = build / "ps2run"
        runner.write_bytes(b"working")
        tool = backend / "build" / "tools" / ("vurecomp.exe" if os.name == "nt" else "vurecomp")
        tool.parent.mkdir()
        tool.touch()
        generated = backend / "generated" / "example"
        generated.mkdir(parents=True)
        (generated / "vu1_table.cpp").touch()
        work = self.base / "work"
        (work / "vu0").mkdir(parents=True)

        def fail_link(command, cwd, env, log, limit=900, look=None):
            if command[0] == str(tool):
                self.assertEqual(command[1:], ["-", str(generated), "--vu0-dir", str(work / "vu0")])
                log.write_text("0000000000000001_0000: key mismatch, skipped", encoding="ascii")
                return
            self.assertIn(str(build), command)
            runner.write_bytes(b"broken")
            raise OSError("link failed")

        with patch.object(stage, "run_bounded", side_effect=fail_link) as run:
            stage.compile_vu0(runner, work, {}, self.args.cache, stage.News(False))
            run.assert_not_called()
            (work / "vu0" / "entry.bin").touch()
            self.args.cache.mkdir()
            with patch("sys.stdout", new_callable=io.StringIO) as said, self.assertRaisesRegex(OSError, "link failed"):
                stage.compile_vu0(runner, work, {}, self.args.cache, stage.News(False))
            self.assertIn("physics programs could not be prepared", said.getvalue())
            self.assertEqual(run.call_count, 2)
            self.assertEqual(runner.read_bytes(), b"working")

    def test_rebuilt_runner_refreshes_cache_without_replacing_existing_vector_code(self):
        def prepared(command, work, env, log, limit=900, look=None):
            self.compile(command, work, env, log)
            with log.open("a", encoding="ascii") as output:
                output.write("\n[vu] compiled in: 0 VU1 programs, 12 VU0 programs\n")

        with patch.object(stage, "run_bounded", side_effect=prepared) as run:
            with patch.object(stage, "compile_vu0") as translate:
                stage.warm(self.args)
                self.args.runner.write_bytes(b"new local build")
                stage.warm(self.args)
                self.assertEqual(run.call_count, 2)
                translate.assert_not_called()

    def with_boot_program(self):
        """A build folder as the setup makes it, with a boot program that names one module."""
        backend = self.base / "backend"
        self.args.runner = backend / "build" / "native-slot" / "ps2run"
        self.args.runner.parent.mkdir(parents=True)
        self.args.runner.write_bytes(b"runner")
        disc = backend / "games" / "slot" / "disc"
        disc.mkdir(parents=True)
        (disc / "SYSTEM.CNF").write_bytes(b"BOOT2")
        (disc / "SLES_523.09").write_bytes(made_up.boot(0x200000)[0])

    def prepare(self, command, work, env, log, limit=900, look=None):
        self.assertEqual(command[-2:], ["--frames", "2"])
        self.assertNotIn("--press", command)
        self.assertNotIn("PS2_VU0_RECORD", env)
        self.assertEqual(Path(env["PS2_VU_LIVE"]), self.args.cache / "vu")
        self.assertEqual(len(list(Path(env["PS2_VU_PREPARE"]).glob("*.bin"))), 7)
        self.assertEqual(len(list((work / "vu0").glob("*.bin"))), 2)
        (self.args.cache / "vu" / ("00000001-rest" + self.suffix)).write_bytes(b"test")
        self.assertEqual(env["PS2_VU_LIVE_DRAIN"], "1")  # the game waits for its compiler
        if self.late == "killed":
            raise subprocess.TimeoutExpired("ps2run", limit)
        if self.late:
            log.write_text("[vu] 7 vector programs to prepare from x, 0 known already\nstopped after 2 frames\n" + self.late, encoding="ascii")
            raise subprocess.CalledProcessError(1, "ps2run")
        log.write_text("[vu] 7 vector programs to prepare from x, 0 known already\nstopped after 2 frames", encoding="ascii")

    def test_every_edition_gets_the_programs_of_its_boot_program(self):
        self.with_boot_program()
        self.args.serial = "SLES-52309"
        for number, self.late in enumerate(("", "killed", "[vu-live] setup did not finish compiling the queued programs")):
            self.args.version = f"1.0{number}"
            with patch.object(stage, "run_bounded", side_effect=self.prepare) as run, patch.object(stage, "compile_vu0") as physics:
                with patch("sys.stdout"):
                    stage.warm(self.args)
                    stage.warm(self.args)  # nothing left to do, also when the time was up
                self.assertEqual(run.call_count, 1)
                physics.assert_called_once()

    def test_a_crash_is_not_taken_for_programs_left_over(self):
        self.with_boot_program()
        self.args.serial, self.late = "SLES-52309", "[crash] the program stopped"
        with patch.object(stage, "run_bounded", side_effect=self.prepare), self.assertRaises(subprocess.CalledProcessError):
            stage.warm(self.args)
        self.assertFalse(list(self.args.cache.glob(".easy-setup-*")))

    def test_the_known_edition_plays_its_opening_first(self):
        self.with_boot_program()
        self.late = ""
        steps = []

        def both(command, work, env, log, limit=900, look=None):
            steps.append("PS2_VU_PREPARE" in env)
            (self.prepare if steps[-1] else self.compile)(command, work, env, log, limit)

        with patch.object(stage, "run_bounded", side_effect=both), patch.object(stage, "compile_vu0"):
            stage.warm(self.args)
        self.assertEqual(steps, [False, True])
        self.assertEqual(len(list((self.args.cache / "vu").glob("*" + self.suffix))), 2)

    def test_the_programs_are_prepared_without_the_opening(self):
        """An opening that takes too long or breaks off must not leave out the programs of all scenes and those of the physics unit."""
        for number, error in enumerate((subprocess.TimeoutExpired("ps2run", 900), subprocess.CalledProcessError(1, "ps2run"))):
            with self.subTest(error=type(error).__name__):
                if not number:
                    self.with_boot_program()
                self.late, steps = "", []
                self.args.cache = self.base / f"cache {number}"

                def both(command, work, env, log, limit=900, look=None):
                    steps.append("PS2_VU_PREPARE" in env)
                    if not steps[-1]:
                        raise error
                    self.prepare(command, work, env, log, limit)

                with patch.object(stage, "run_bounded", side_effect=both), patch.object(stage, "compile_vu0") as physics, patch("sys.stdout"):
                    if number:
                        with self.assertRaises(subprocess.CalledProcessError):
                            stage.warm(self.args)
                    else:
                        stage.warm(self.args)
                        stage.warm(self.args)  # the next start does not wait for the opening again
                self.assertEqual(steps, [False, True])
                physics.assert_called_once()
                self.assertEqual(len(list(self.args.cache.glob(".easy-setup-*"))), 1 - number)

    def test_a_boot_program_that_cannot_be_read_stops_nothing(self):
        self.with_boot_program()
        next(self.base.rglob("SLES_523.09")).write_bytes(b"damaged")
        with patch.object(stage, "run_bounded", side_effect=self.compile) as run, patch("sys.stderr"):
            stage.warm(self.args)
        self.assertEqual(run.call_count, 1)

    def test_unknown_revision_skips_automated_input(self):
        self.args.version = "7.93"
        with patch.object(stage, "run_bounded") as run:
            stage.warm(self.args)
            run.assert_not_called()
        self.assertFalse(self.args.cache.exists())

    def test_setup_hears_of_a_failed_preparation(self):
        words = ["Warm-Stage.py", "--serial", self.args.serial, "--version", self.args.version]
        for path in ("disc", "runner", "compiler", "cache"):
            words += ["--" + path, str(self.args.cache)]
        for failure, code in ((None, 0), (OSError("no space"), 1), (subprocess.TimeoutExpired("ps2run", 900), 1)):
            with patch.object(stage, "warm", side_effect=failure), patch.object(sys, "argv", words), patch("sys.stderr"):
                self.assertEqual(stage.main() or 0, code)

    def test_the_unseen_steps_say_how_far_they_are(self):
        """A stand-in for the game writes pictures and compiled programs as the real one does."""
        self.with_boot_program()
        self.args.progress = True
        game = self.base / "game.py"
        game.write_text(r"""
import os, pathlib, sys, time
frames = int(sys.argv[sys.argv.index("--frames") + 1])
vu = pathlib.Path(os.environ["PS2_VU_LIVE"])
vu.mkdir(exist_ok=True)
(vu / ("0000000%d-x%s" % (frames == 2, ".dll" if os.name == "nt" else ".so"))).write_bytes(b"test")
if frames == 2:
    print("[vu-live +0.0s] loaded 1 compiled vector programs from 1 files in x\n[vu] 7 vector programs to prepare from x, 0 known already", flush=True)
    source = vu / "work-1" / "src"
    source.mkdir(parents=True)
    (source / "vu1_0.cpp").write_text("void a(Vu0Regs &r, std::uint8_t *mem) {\n}\n" * 2)
    (source / "vu1_0.o").write_bytes(b"")
    time.sleep(1.6)
    (source / "vu1_0.o").unlink()
    print("[vu-live +9.1s] 6 new vector programs compiled in 9.0 s (3 with jump targets), switched in", flush=True)
else:
    pictures = pathlib.Path(sys.argv[sys.argv.index("--frames-dir") + 1])
    for number in (100, 200, 3300):
        (pictures / ("frame_%05d.ppm" % number)).write_bytes(b"")
        if number != 100:
            time.sleep(1.6)
time.sleep(1.6)
print("stopped after %d frames" % frames)
""", encoding="ascii")
        real = subprocess.Popen

        def start(command, **options):
            return real([sys.executable, str(game), *command[1:]], **options)

        with patch.object(stage.subprocess, "Popen", side_effect=start), patch.object(stage, "compile_vu0"), patch.object(stage, "QUIET", 0):
            with patch("sys.stdout", new_callable=io.StringIO) as said:
                stage.warm(self.args)
        self.assertEqual(said.getvalue().splitlines(), [
            "progress 0.90 Preparing opening code caches",
            "progress 0.90 Playing the opening unseen, picture 200 of 6600",
            "progress 0.92 Playing the opening unseen, picture 3300 of 6600",
            "progress 0.94 Preparing the graphics programs of all scenes",
            "progress 0.96 Preparing the graphics programs of all scenes, 3 of 7",
            "progress 0.98 Preparing the graphics programs of all scenes, 7 of 7"])

    @unittest.skipIf(os.name == "nt", "taskkill does it there")
    def test_the_time_limit_ends_compilers_in_groups_of_their_own(self):
        """As Ninja starts them. The pipe closes when the last program that holds it is gone."""
        read, write = os.pipe()
        os.set_inheritable(write, True)
        real, inner = subprocess.Popen, "import subprocess,sys,time;subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)'],start_new_session=True,close_fds=False);time.sleep(60)"
        with patch.object(stage.subprocess, "Popen", side_effect=lambda command, **options: real(command, **{**options, "pass_fds": (write,)})):
            with self.assertRaises(subprocess.TimeoutExpired):
                stage.run_bounded([sys.executable, "-c", inner], self.base, dict(os.environ), self.base / "log", 2)
        os.close(write)
        self.assertTrue(select.select([read], [], [], 10)[0])
        self.assertEqual(os.read(read, 1), b"")
        os.close(read)

    def test_a_program_that_never_ends_is_stopped(self):
        looks = []
        with self.assertRaises(subprocess.TimeoutExpired):
            stage.run_bounded([sys.executable, "-c", "import time; time.sleep(60)"], self.base, dict(os.environ), self.base / "log", 2.5, lambda: looks.append(1))
        self.assertTrue(looks)

    def test_incomplete_run_never_marks_cache_ready(self):
        def incomplete(command, work, env, log, limit=900, look=None):
            self.compile(command, work, env, log)
            log.write_text("stopped early", encoding="ascii")

        with patch.object(stage, "run_bounded", side_effect=incomplete):
            with self.assertRaises(OSError):
                stage.warm(self.args)
        self.assertFalse(list(self.args.cache.glob(".easy-setup-*")))
        self.assertFalse(list(self.base.rglob("*.ps2")))
