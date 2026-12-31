"""One list of settings: every form of it is in step, and saved values reach the runner."""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
M = runpy.run_path(str(HERE / "options.py"))
TABLE = M["load"]()
OPTIONS = {o["id"]: o for o in TABLE["options"]}


class ListInStep(unittest.TestCase):
    def test_generated_files(self):
        for path, text in M["generated"](ROOT, TABLE).items():
            with self.subTest(path.name):
                self.assertEqual(path.read_text(encoding="utf-8"), text, "run: python scripts/options.py generate")

    def test_the_released_list_stays(self):
        """An update of an installed game needs the released patches as they were. What is new in the list has a patch of its own."""
        patch = (ROOT / "patches" / M["RUNNER_PATCH"]).read_bytes()
        self.assertEqual(hashlib.sha256(patch).hexdigest(), "965ed6d11e1079dc9976d02dd59d24f22f2cde4e9915fb615cb08033694bdc51")
        self.assertGreater(M["LIST_CHANGES"], M["RUNNER_PATCH"])

    def test_every_option_everywhere(self):
        """The F1 menu, the start window, the launcher profile and the command line know the same options and values."""
        profile = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))
        settings = {s["id"]: s for s in profile["settings"]}
        window = (HERE / "OptionList.cs").read_text(encoding="utf-8")
        menu = M["header"](TABLE)
        for name, option in OPTIONS.items():
            with self.subTest(name):
                self.assertIn(f'new Option("{name}", "{option["key"]}"', window)
                self.assertIn(f'inline constexpr Choice k_{option["key"]}[]', menu)
                self.assertIn(option["default"], [c["word"] for c in option["choices"]])
                if option.get("profile", True):
                    self.assertEqual([c["set"] for c in settings[name]["choices"]],
                                     [{option["key"]: c["word"]} for c in option["choices"]])
                    self.assertEqual(settings[name]["defaults"], {option["key"]: option["default"]})
                for choice in option["choices"]:
                    self.assertIn(json.dumps(choice["label"]), window)
                    self.assertIn(json.dumps(choice["label"]), menu)
                    line = [choice["flag"]] if choice.get("flag") else ["--" + name, choice.get("short", choice["word"])]
                    self.assertEqual(M["take_argument"](line + ["--no-save"], TABLE), (name, choice["word"], len(line)))
        self.assertEqual(set(settings) - set(OPTIONS), {"keyboard"})

    def test_launcher_goes_straight_to_the_game(self):
        start = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))["start"]
        self.assertEqual(start["opens"], "game")
        # true only while a start with these arguments skips our own windows, on Windows and in AppRun
        self.assertIn("--direct", start["args"])
        self.assertIn("bool portable = !direct &&", (ROOT / "scripts" / "RRacingRecomp.cs").read_text(encoding="utf-8"))
        apprun = (ROOT / "scripts" / "AppRun").read_text(encoding="utf-8")
        self.assertIn("settings=ask\n[[ $# == 0 && -z ${RECOMPLAUNCHER:-} ]] || settings=skip", apprun)

    def test_menu_shows_every_option(self):
        """The hand-written half of the menu: an option on its first page needs an entry there."""
        menu = "".join(line[1:] for line in (ROOT / "patches" / (M["RUNNER_PATCH"].replace("z-option-list", "zz-settings-camera")))
                       .read_text(encoding="utf-8").splitlines(True) if line.startswith("+"))
        for option in TABLE["options"]:
            if option["menu"] == "main":
                self.assertIn(f'label("{option["key"]}")', menu)

    def test_launcher_names_the_keys_like_the_game(self):
        profile = json.loads((ROOT / "recomplauncher.json").read_text(encoding="utf-8"))
        keyboard = next(s for s in profile["settings"] if s["id"] == "keyboard")
        self.assertEqual(profile["config"], [{"id": "main", "format": "ini", "file": [{"path": "{data}/keys.ini"}]}])
        self.assertEqual({a["key"] for a in keyboard["bindings"]["actions"]}, set(keyboard["defaults"]))
        self.assertNotIn("args", {s.get("in") for s in profile["settings"]})


class SavedSettings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        self.file = self.data / "keys.ini"

    def switches(self, given="", headless=False, current=None):
        return M["environment"](M["parse_given"](given, TABLE), M["saved"](self.data, TABLE), headless, current or {})

    def test_every_value_survives(self):
        for name, option in OPTIONS.items():
            for choice in option["choices"]:
                with self.subTest(name, word=choice["word"]):
                    self.file.write_text("# mine\r\ncross = Space # jump\r\n", encoding="utf-8", newline="")
                    text = self.file.read_bytes().decode()
                    for word in (option["default"], choice["word"]):  # added, then changed
                        text = M["with_line"](text, option["key"], word)
                    self.file.write_text(text, encoding="utf-8", newline="")
                    self.assertEqual(M["saved"](self.data, TABLE), {name: choice["word"]})
                    self.assertTrue(text.startswith("# mine\r\ncross = Space # jump\r\n"))
                    self.assertEqual(text.count(option["key"]), 1)

    def test_nothing_saved_changes_nothing(self):
        self.assertEqual(self.switches(), ({}, [], []))
        self.file.write_text("look = nonsense\nscale = 5\nnot a line\nwindow_size = big\n", encoding="utf-8")
        self.assertEqual(self.switches(), ({}, [], []))

    def test_saved_values_become_switches(self):
        self.file.write_text("display = fullscreen\npicture_format = wide\nvsync = on\npresentation = sdl\nroad_filter = 4\n"
                             "mip_filter = blend\ncontroller_layout = wheel\nwindow_size = 1000x700\nscale = auto\n"
                             "look = soft\ncamera_distance = farther\nmix_headroom_db = 6\nsharp_2d = soft\n", encoding="utf-8")
        env, _, arguments = self.switches()
        self.assertEqual(arguments, ["--fullscreen", "--widescreen"])
        self.assertEqual(env, dict(PS2_WIDE_CAMERA="1", PS2_PRESENT_MODE="fifo", PS2_SDL_RENDERER="1", SDL_RENDER_VSYNC="1",
                                   PS2_ROAD_AF="4", PS2_MIP_FILTER="blend", PS2_PAD_PROFILE="wheel", PS2_PAD_PEDAL_RANGE="2-88,2-88", PS2_WHEEL_ACTIONS=M["WHEEL_ACTIONS"], PS2_WINDOW_SIZE="1000x700",
                                   PS2_AUTO_SCALE="1"))
        # look, camera, headroom, text filter and the number of the resolution: the runner reads them itself, and F1 may change them
        self.assertEqual(self.switches(headless=True), ({}, [], []))

    def test_analog_pedals(self):
        """The racing layouts choose ANALOG in the game itself, on the disc whose addresses are known. Classic leaves the game alone."""
        for layout in ("racing-triggers", "wheel"):
            for given, saved in ((f"controller-layout={layout}", ""), ("", f"controller_layout = {layout}\n")):
                self.file.write_text(saved, encoding="utf-8")
                for disc, count in (("SLUS-20721 1.00", 2), ("SLES-52309 1.00", 0), ("SLUS-20721 1.01", 0), ("", 0)):
                    env, _, arguments = M["environment"](M["parse_given"](given, TABLE), M["saved"](self.data, TABLE), False, {}, disc)
                    wheel = dict(PS2_WHEEL_ACTIONS=M["WHEEL_ACTIONS"]) if layout == "wheel" else {}
                    self.assertEqual(env, dict(PS2_PAD_PROFILE=layout, PS2_PAD_PEDAL_RANGE="2-88,2-88", **wheel))
                    self.assertEqual(len(arguments), count, disc)
        self.file.write_text("", encoding="utf-8")
        for given in ("", "controller-layout=classic"):
            env, _, arguments = M["environment"](M["parse_given"](given, TABLE), M["saved"](self.data, TABLE), False, {}, "SLUS-20721 1.00")
            self.assertEqual(arguments, []); self.assertNotIn("PS2_PAD_PEDAL_RANGE", env)

    def test_wheel_actions(self):
        """The page has room for 21 letters, a name is one word that wheel.ini keeps, and in a race no button of the console has two meanings."""
        rows = [row.split("|") for row in M["WHEEL_ACTIONS"].split(";")]
        self.assertEqual([row[0] for row in rows[:2]], ["gas", "brake"])
        self.assertEqual(len({row[0] for row in rows}), len(rows))
        for name, text, button, when in rows:
            self.assertRegex(name, r"^[a-z_]+$")
            self.assertLessEqual(len(text), 21)
            self.assertIn(int(button), range(1, 17))
            self.assertIn(when, ("", "menu"))
        racing = [row[2] for row in rows if row[3] != "menu"]
        self.assertEqual(len(set(racing)), len(racing))

    def test_analog_pedal_files(self):
        """The runner reads these files up to the first line it does not understand, and every package and start has to know them."""
        package = [(HERE / name).read_text(encoding="utf-8") for name in ("New-WindowsPreview.ps1", "Package-Linux.sh")]
        for name in M["ANALOG_PEDALS"].values():
            for line in (HERE / name).read_text(encoding="utf-8").splitlines():
                self.assertRegex(line, r"^1 00[0-9A-F]{6} 1 1$")
            for text in package:
                self.assertIn(name, text)
        self.assertIn('--disc "$serial $disc_version"', (HERE / "AppRun").read_text(encoding="utf-8"))
        self.assertIn("'--disc', \"$($identity.serial) $($identity.version)\"", (HERE / "Run-Windows.ps1").read_text(encoding="utf-8-sig"))

    def test_command_line_wins_for_one_start(self):
        self.file.write_text("display = fullscreen\npicture_format = wide\nscale = low-spec\ncamera_distance = farthest\n", encoding="utf-8")
        before = self.file.read_bytes()
        env, _, arguments = self.switches("display=windowed;picture-format=original;render-scale=2;camera-distance=standard")
        self.assertEqual(arguments, [])
        self.assertEqual(env, dict(PS2_DISPLAY_FIXED="1", PS2_SCALE="2", PS2_AUTO_SCALE="0", PS2_CAMERA_DISTANCE="standard"))
        self.assertEqual(self.file.read_bytes(), before)

    def test_mistakes_are_named(self):
        for given in ("camera-distance=near", "nothing=1", "window-size=12x9", "gamepad-buttons=Cross, Cross"):
            with self.assertRaises(ValueError):
                M["parse_given"](given, TABLE)
        for line in (["--look"], ["--look", "--no-save"], ["--render-scale", "5"]):
            with self.assertRaises(ValueError):
                M["take_argument"](line, TABLE)
        self.assertIsNone(M["take_argument"](["--disc", "x"], TABLE))

    def test_shell_form(self):
        """What AppRun evaluates. A value from the file must not run as a command."""
        self.file.write_text("vsync = off\npicture_format = wide\nwindow_size = $(touch bad)\n", encoding="utf-8")
        run = subprocess.run([sys.executable, "-B", "-I", str(HERE / "options.py"), "environment", "--shell", "--data", str(self.data),
                              "--given", "gamepad-buttons=swap-cross-circle"], capture_output=True, text=True, check=True)
        self.assertEqual(sorted(run.stdout.splitlines()), [
            "export PS2_PAD_BUTTONS='Circle, Cross, Square, Triangle, L1, R1, L3, R3'",
            "export PS2_PRESENT_MODE=immediate", "export PS2_WIDE_CAMERA=1", "option_args=(--widescreen)"])


if __name__ == "__main__":
    unittest.main()
