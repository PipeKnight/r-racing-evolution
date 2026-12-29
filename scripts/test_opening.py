"""Verify disc revisions and warm-up isolation without game data."""

import importlib.util
import io
import os
from pathlib import Path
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

    def compile(self, command, work, env, log):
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
        cache.mkdir()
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

        def fail_link(command, cwd, env, log):
            if command[0] == str(tool):
                self.assertEqual(command[1:], ["-", str(generated), "--vu0-dir", str(work / "vu0")])
                log.write_text("0000000000000001_0000: key mismatch, skipped", encoding="ascii")
                return
            self.assertIn(str(build), command)
            runner.write_bytes(b"broken")
            raise OSError("link failed")

        with patch.object(stage, "run_bounded", side_effect=fail_link) as run:
            stage.compile_vu0(runner, work, {}, self.args.cache)
            run.assert_not_called()
            (work / "vu0" / "entry.bin").touch()
            self.args.cache.mkdir()
            with patch("sys.stdout", new_callable=io.StringIO) as said, self.assertRaisesRegex(OSError, "link failed"):
                stage.compile_vu0(runner, work, {}, self.args.cache)
            self.assertIn("physics programs could not be prepared", said.getvalue())
            self.assertEqual(run.call_count, 2)
            self.assertEqual(runner.read_bytes(), b"working")

    def test_rebuilt_runner_refreshes_cache_without_replacing_existing_vector_code(self):
        def prepared(command, work, env, log):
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

    def prepare(self, command, work, env, log, limit=900):
        self.assertEqual(command[-2:], ["--frames", "2"])
        self.assertNotIn("--press", command)
        self.assertNotIn("PS2_VU0_RECORD", env)
        self.assertEqual(Path(env["PS2_VU_LIVE"]), self.args.cache / "vu")
        self.assertEqual(len(list(Path(env["PS2_VU_PREPARE"]).glob("*.bin"))), 7)
        self.assertEqual(len(list((work / "vu0").glob("*.bin"))), 2)
        (self.args.cache / "vu" / ("00000001-rest" + self.suffix)).write_bytes(b"test")
        if self.late:
            raise subprocess.TimeoutExpired("ps2run", limit)
        log.write_text("[vu] 7 vector programs to prepare from x, 0 known already\nstopped after 2 frames", encoding="ascii")

    def test_every_edition_gets_the_programs_of_its_boot_program(self):
        self.with_boot_program()
        self.args.serial = "SLES-52309"
        for self.late in (False, True):
            self.args.version = f"1.0{self.late:d}"
            with patch.object(stage, "run_bounded", side_effect=self.prepare) as run, patch.object(stage, "compile_vu0") as physics:
                with patch("sys.stdout"):
                    stage.warm(self.args)
                    stage.warm(self.args)  # nothing left to do, also when the time was up
                self.assertEqual(run.call_count, 1)
                physics.assert_called_once()

    def test_the_known_edition_plays_its_opening_first(self):
        self.with_boot_program()
        self.late = False
        steps = []

        def both(command, work, env, log, limit=900):
            steps.append("PS2_VU_PREPARE" in env)
            (self.prepare if steps[-1] else self.compile)(command, work, env, log)

        with patch.object(stage, "run_bounded", side_effect=both), patch.object(stage, "compile_vu0"):
            stage.warm(self.args)
        self.assertEqual(steps, [False, True])
        self.assertEqual(len(list((self.args.cache / "vu").glob("*" + self.suffix))), 2)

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

    def test_incomplete_run_never_marks_cache_ready(self):
        def incomplete(command, work, env, log):
            self.compile(command, work, env, log)
            log.write_text("stopped early", encoding="ascii")

        with patch.object(stage, "run_bounded", side_effect=incomplete):
            with self.assertRaises(OSError):
                stage.warm(self.args)
        self.assertFalse(list(self.args.cache.glob(".easy-setup-*")))
        self.assertFalse(list(self.base.rglob("*.ps2")))
