"""The unseen steps of the setup go on for as long as anything goes on, however slow the computer is, and what is finished is kept. A made-up clock,
a made-up game, no game data.

The rule and the first form of the clock's test come from my port of Tourist Trophy, whose setup was ended by its own guard on 1 January 2027."""

import contextlib
import importlib.util
import io
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location("warm_stage", Path(__file__).with_name("Warm-Stage.py"))
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)
SUFFIX = ".dll" if os.name == "nt" else ".so"


class Game:
    """Runs until second `end` of a made-up clock, which goes on by 20 seconds at each look."""
    STEP = 20

    def __init__(self, end, each_second=lambda now: None):
        self.now, self.end, self.each_second = 0.0, end, each_second

    def monotonic(self):
        return self.now

    def wait(self, timeout):
        self.now += self.STEP
        if self.now >= self.end:
            return 0
        self.each_second(self.now)
        raise subprocess.TimeoutExpired("ps2run", timeout)


class Guard(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.log = self.root / "log"
        self.log.write_bytes(b"")

    def write(self, line):
        with self.log.open("ab") as log:
            log.write(line.encode() + b"\n")

    def watch(self, game, look=lambda: None):
        with mock.patch.object(stage, "time", SimpleNamespace(monotonic=game.monotonic)):
            return stage.wait_and_look(game, stage.STILL, look, self.log)

    def test_a_slow_computer_may_take_all_the_time_it_needs(self):
        """Every sign by itself, each far apart: a picture, a program, a line of the log, a file that a compiler writes."""
        game = Game(20000)
        self.assertEqual(self.watch(game, lambda: int(game.now // 3000)), 0)  # a picture or a program every 50 minutes

        words = iter(("the disc is open", "the opening begins", "compiling", "the race begins", "half of it is done", "the last lap"))

        def line(now):
            if now % 3000 == 0:
                self.write(next(words))
        self.assertEqual(self.watch(Game(20000, line)), 0)

        def compiler(now):
            if now % 3000 == 0:
                (self.root / "work").mkdir(exist_ok=True)
                with (self.root / "work" / "program.o").open("ab") as file:
                    file.write(b"code")
        self.assertEqual(self.watch(Game(20000, compiler), lambda: stage.size_of(self.root / "work")), 0)

    def test_what_stands_still_ends_an_hour_after_its_last_sign(self):
        game = Game(15000)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.watch(game, lambda: min(int(game.now // 100), 73))  # the last picture after 7,300 s
        self.assertAlmostEqual(game.now, 7300 + 3600, delta=45)


    def test_a_game_that_hangs_and_goes_on_writing_is_ended(self):
        """The same two lines for ever, with other times, numbers and addresses in them, and a compiler that begins the same program again and again."""
        file = self.root / "work" / "program.cpp"
        file.parent.mkdir()

        def hangs(now):
            if now == 100:
                self.write("[ee] the opening begins")
            self.write(f"[ee-live +{now:.1f}s f{now:.0f}] background watch: {now * 3:.0f} looks at 0 windows" if now % 40 else f"[io] write 0x{int(now) * 16:08X} = 0x{int(now):X} (pc {0x3DE430 + int(now):08X})")
            if now % 60:
                file.write_bytes(b"code")
            else:
                file.unlink(missing_ok=True)

        game = Game(15000, hangs)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.watch(game, lambda: stage.size_of(file.parent))
        self.assertAlmostEqual(game.now, 100 + 3600, delta=45)

    def test_a_flood_of_lines_is_not_read_as_a_whole(self):
        signs = stage.Signs(self.log)
        self.assertTrue(signs.new(lambda: 0))
        self.write("x " * stage.Signs.MOST)
        self.write("something new")
        self.assertTrue(signs.new(lambda: 0))
        self.assertLessEqual(len(signs.rest), 4096)
        self.assertIn(b"something new", signs.lines)
        self.assertFalse(signs.new(lambda: 0))
        with self.log.open("ab") as log:  # a line that is not finished yet counts when it is
            log.write(b"half a")
        self.assertFalse(signs.new(lambda: 0))
        self.write(" line")
        self.assertTrue(signs.new(lambda: 0))

    def test_a_folder_that_goes_away_ends_nothing(self):
        game = Game(5000)

        def look():
            if game.now % 40:
                raise FileNotFoundError("work-1")
            return int(game.now // 3000)
        self.assertEqual(self.watch(game, look), 0)
        game = Game(15000)
        with self.assertRaises(subprocess.TimeoutExpired):
            self.watch(game, mock.Mock(side_effect=FileNotFoundError("work-1")))
        self.assertAlmostEqual(game.now, 3600, delta=45)


class Kept(unittest.TestCase):
    """What the player still has after a step was ended or the setup was closed."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        serial, version = next(iter(stage.SETUP_INPUT))
        runner = root / "ps2run"
        runner.write_bytes(b"runner")
        self.cache = root / "cache"
        self.args = SimpleNamespace(cache=self.cache, disc=root / "disc.iso", compiler=Path("clang++"), runner=runner, serial=serial, version=version, progress=True)

    def library(self, folder, number):
        folder.mkdir(exist_ok=True)
        (folder / f"{number:08x}-made{SUFFIX}").write_bytes(b"code")

    def names(self, kind):
        return sorted(file.name for file in (self.cache / kind).iterdir())

    def warm(self, run, programs=7):
        """Without the build's own steps, which have tests of their own."""
        with mock.patch.object(stage, "run_bounded", side_effect=run), mock.patch.object(stage, "write_programs", return_value=programs), \
                mock.patch.object(stage, "compile_vu0") as physics, contextlib.redirect_stdout(io.StringIO()) as said:
            try:
                stage.warm(self.args)
            finally:
                self.physics, self.said = physics.call_count, said.getvalue()

    def test_an_opening_that_stands_still_keeps_its_programs(self):
        def run(command, work, env, log, still=0, look=None):
            if "PS2_VU_PREPARE" in env:
                self.assertEqual(self.names("vu"), [f"00000001-made{SUFFIX}"])  # known already
                self.library(self.cache / "vu", 2)
                log.write_text("[vu] 7 vector programs to prepare from x, 1 known already\nstopped after 2 frames", encoding="ascii")
                return
            self.library(work / "vu", 1)
            self.library(work / "ee", 3)
            (work / "ee" / "00000003-whole-x.mark").write_text("fast", encoding="ascii")  # it would forbid to translate the rest
            raise subprocess.TimeoutExpired("ps2run", still)

        self.warm(run)
        self.assertIn("is kept", self.said)
        self.assertEqual((self.names("vu"), self.names("ee")), ([f"0000000{n}-made{SUFFIX}" for n in (1, 2)], [f"00000003-made{SUFFIX}"]))
        self.assertEqual(self.physics, 1)
        self.assertEqual(len(list(self.cache.glob(".easy-setup-*"))), 1)  # the next start does not try it again

    def test_graphics_programs_that_stand_still_keep_what_is_finished(self):
        def run(command, work, env, log, still=0, look=None):
            if "PS2_VU_PREPARE" in env:
                self.library(self.cache / "vu", 2)
                raise subprocess.TimeoutExpired("ps2run", still)
            self.library(work / "vu", 1)
            log.write_text(f"stopped after {stage.SETUP_INPUT[self.args.serial, self.args.version][0]} frames", encoding="ascii")

        # the log of this step is read after a stop as well
        self.cache.mkdir()
        (self.cache / "easy-setup-programs.log").write_text("[vu] 7 vector programs to prepare from x, 1 known already", encoding="ascii")
        self.warm(run)
        self.assertEqual(self.names("vu"), [f"0000000{n}-made{SUFFIX}" for n in (1, 2)])
        self.assertEqual(self.physics, 1)
        self.assertIn("compiles the others while you play", self.said)

    def test_a_setup_that_was_closed_goes_on_with_its_programs(self):
        """Closed in the middle of the opening. The next setup plays it again, but gives the game the programs of the first."""
        def closed(command, work, env, log, still=0, look=None):
            self.library(work / "vu", 1)
            (work / "vu" / "work-2").mkdir()  # one that is still being compiled
            (work / "vu" / "work-2" / f"out{SUFFIX}").write_bytes(b"half")
            self.assertEqual(look()[0], 0)
            raise SystemExit(143)

        with self.assertRaises(SystemExit):
            self.warm(closed)
        self.assertEqual(self.names("vu"), [f"00000001-made{SUFFIX}"])

        def again(command, work, env, log, still=0, look=None):
            if "PS2_VU_PREPARE" not in env:
                self.assertEqual([file.name for file in (work / "vu").iterdir()], [f"00000001-made{SUFFIX}"])
                self.library(work / "vu", 2)
                log.write_text(f"stopped after {stage.SETUP_INPUT[self.args.serial, self.args.version][0]} frames", encoding="ascii")
            else:
                log.write_text("[vu] 7 vector programs to prepare from x, 2 known already\nstopped after 2 frames", encoding="ascii")

        self.warm(again)
        self.assertEqual(self.names("vu"), [f"0000000{n}-made{SUFFIX}" for n in (1, 2)])
        self.assertEqual(len(list(self.cache.glob(".easy-setup-*"))), 1)


if __name__ == "__main__":
    unittest.main()
