"""The player's settings: one list (options.json), one saved place (keys.ini).

The start window, the F1 menu, the command line and recomplauncher.json all come
from options.json. After a change to it run

    python scripts/options.py generate

which rewrites OptionList.cs, recomplauncher.json and the patch with the runner's
copy of the list. scripts/test_options.py fails while any of them is out of step.

The launchers call this file as well: "environment" turns the saved settings and
the ones given on the command line into the runner's switches.
"""

import argparse
import difflib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE / "options.json"
RUNNER_PATCH = "ps2-native-recomp-z-zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz-option-list.patch"  # released, never written again
RELEASED_CHANGES = ("ps2-native-recomp-zzzzzzzzzzzzzzzzz-option-list.patch",)  # in 1.0.4, never written again either
LIST_CHANGES = "ps2-native-recomp-zzzzzzzzzzzzzzzzzz-option-list.patch"  # from the released list to the one of now; when it is released, it goes up there
SIZE = re.compile(r"[0-9]{3,4}x[0-9]{3,4}")


def squash(text):
    """Compare names the way the runner reads keys.ini: small letters and digits only."""
    return "".join(c for c in text.lower() if c.isascii() and c.isalnum())


def load(path=LIST):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def option_named(name, table):
    return next((o for o in table["options"] if o["id"] == name), None)


def word_for(option, value):
    """The list's own spelling of a value, or None when the option has no such value."""
    for choice in option["choices"]:
        # pad_buttons is a list of names: the commas do not matter, the order does
        if squash(value) in (squash(choice["word"]), squash(choice.get("short", choice["word"]))):
            return choice["word"]
    if option.get("size") and SIZE.fullmatch(value.strip()):
        return value.strip()
    if option["key"] == "pad_buttons":
        names = option["default"].split(", ")
        given = [next((n for n in names if squash(n) == squash(part)), None) for part in value.split(",")]
        if None not in given and sorted(given) == sorted(names):
            return ", ".join(given)
    return None


# ---- keys.ini ----

def read_ini(text):
    """Name (squashed) to value. The last line of a name counts, as in the runner."""
    found = {}
    for line in text.lstrip("\ufeff").splitlines():
        line = line.strip()
        if not line or line[0] in "#;[" or "=" not in line:
            continue
        name, value = line.split(" #")[0].split("=", 1)
        found[squash(name)] = value.strip()
    return found


def with_line(text, key, word):
    """keys.ini with one line changed. Comments, order and line ends stay."""
    end = "\r\n" if "\r\n" in text else "\n"
    rows = text.splitlines()
    at = None
    for number, row in enumerate(rows):
        row = row.strip()
        if row and row[0] not in "#;[" and "=" in row and squash(row.split("=", 1)[0]) == squash(key):
            at = number
    if at is None:
        rows.append(f"{key} = {word}")
    else:
        rows[at] = f"{key} = {word}"
    return end.join(rows) + end


def saved(data, table):
    """The settings in keys.ini, in the list's spelling. Unreadable values count as not set."""
    try:
        lines = read_ini((Path(data) / "keys.ini").read_text(encoding="utf-8", errors="replace"))
    except FileNotFoundError:
        return {}
    values = {}
    for option in table["options"]:
        value = lines.get(squash(option["key"]))
        word = word_for(option, value) if value is not None else None
        if word is not None:
            values[option["id"]] = word
    return values


# ---- command line ----

def parse_given(text, table):
    """'id=value;id=value', as the launchers hand options on."""
    given = {}
    for part in filter(None, (text or "").split(";")):
        name, _, value = part.partition("=")
        option = option_named(name, table)
        if option is None:
            raise ValueError(f"Unknown option --{name}.")
        word = word_for(option, value)
        if word is None:
            raise ValueError(choices_text(option))
        given[name] = word
    return given


def choices_text(option):
    words = [c.get("short", c["word"]) for c in option["choices"]]
    if option.get("size"):
        words.append("WIDTHxHEIGHT")
    return f"Choose --{option['id']} {', '.join(words[:-1])} or {words[-1]}."


def take_argument(arguments, table):
    """Read one option from the front of a command line. Returns (id, word, how many) or None."""
    if not arguments:
        return None
    for option in table["options"]:
        for choice in option["choices"]:
            if choice.get("flag") == arguments[0]:
                return option["id"], choice["word"], 1
        if arguments[0] == "--" + option["id"]:
            if len(arguments) < 2 or arguments[1].startswith("--"):
                raise ValueError(f"Missing value for {arguments[0]}.")
            word = word_for(option, arguments[1])
            if word is None:
                raise ValueError(choices_text(option))
            return option["id"], word, 2
    return None


# ---- the runner's switches ----

# The game answers to the pressure of its throttle and brake buttons only after ANALOG was chosen in its controller options. Files for the runner's
# --patches that make this choice for both players in every picture: "1 ADDRESS BYTES VALUE", all in hex. Each disc has addresses of its own. In 1.00 of
# SLUS-20721 the choices in force are ten bytes for each player, from 0x48FB75 and from 0x48FC51; the seventh is the throttle's, the eighth the brake's.
# The options page shows a copy (from 0x48FB93 and 0x48FC6F), which stays as the player left it.
ANALOG_PEDALS = {"SLUS-20721 1.00": "analog-pedals-slus-20721.txt"}


# What a wheel's buttons and pedals can do in this game: the lines of F1's page "Steering wheel", "name|text|button|when" (host/wheel.hpp explains it).
# The buttons are those of the standard layout in the game's own controller menu, which keeps its choices in numbers of its own. The last ones are for
# the menus: there Cross is OK and Triangle is Cancel. In a race Cross is the throttle and Triangle does nothing.
WHEEL_ACTIONS = ";".join((
    "gas|Accelerator|15|", "brake|Brake|16|", "gear_up|Gear up|10|", "gear_down|Gear down|9|", "handbrake|Hand brake|14|", "view|Change view|12|",
    "rear|Rear view|11|", "pause|Pause|4|", "choose|Menus: OK|15|menu", "back|Menus: cancel|13|menu", "up|Up: menus, display|5|", "down|Down: menus, display|7|",
    "menu_left|Left: menus, display|8|", "menu_right|Right: menus, display|6|"))


def environment(given, kept, headless=False, current=None, disc=""):
    """The switches for one start: (environment to set, names to remove, runner arguments).

    given: settings of this command line. kept: the ones saved in keys.ini. The runner reads
    keys.ini too, so a saved value that it applies itself is not repeated here: a switch would
    lock the F1 menu's entry. A switch the player set in the environment stays when neither
    names the setting. disc: serial and version, for what has to know the game's memory."""
    current = os.environ if current is None else current
    env, remove, arguments = {}, [], []
    kept = {} if headless else kept

    def value(name):
        return given.get(name, kept.get(name))

    scale = value("render-scale")
    low = scale in ("low-spec", "low-spec-single")
    if low:
        if scale == "low-spec-single" and not headless:
            env["PS2_ONE_THREAD"] = "1"
        env.update(PS2_HW_CHECK_THREADS="0", PS2_NO_VU_THREAD="1", PS2_VU_LIVE_JOBS="1", PS2_EE_LIVE_JOBS="1")
    if scale and ("render-scale" in given or not current.get("PS2_SCALE")):
        env["PS2_AUTO_SCALE"] = "1" if scale == "auto" else "0"
        if "render-scale" in given:
            env["PS2_SCALE"] = "2" if scale == "auto" else "1" if low else scale
    if scale in ("3", "4", "6", "8") and not headless:
        for name in ("PS2_TILE_THREAD", "PS2_GPU_SUBMIT_THREAD"):
            if name not in current:
                env[name] = "1"

    fullscreen = value("display") == "fullscreen"
    if fullscreen:
        arguments.append("--fullscreen")
    if "display" in given:
        env["PS2_DISPLAY_FIXED"] = "1"  # this start only: F1 and F11 leave the saved choice alone
    size = value("window-size")
    if size and size != "auto":
        env["PS2_WINDOW_SIZE"] = size
    elif low and not fullscreen and not headless and not current.get("PS2_WINDOW_SIZE"):
        env["PS2_WINDOW_SIZE"] = "640x480"

    if value("picture-format") == "wide":
        env["PS2_WIDE_CAMERA"] = "1"
    if value("picture-format") in ("wide", "16:9"):
        arguments.append("--widescreen")

    vsync, presentation = value("vsync"), value("presentation")
    if not headless:
        if vsync in ("on", "off"):
            env["PS2_PRESENT_MODE"] = "fifo" if vsync == "on" else "immediate"
        if presentation == "sdl":
            env["PS2_SDL_RENDERER"] = "1"
            if vsync in ("on", "off"):
                env["SDL_RENDER_VSYNC"] = "1" if vsync == "on" else "0"
    if presentation == "standard":
        remove.append("PS2_SDL_RENDERER")

    if value("road-filter"):
        env["PS2_ROAD_AF"] = "0" if value("road-filter") == "off" else value("road-filter")
    for name, switch in (("mip-filter", "PS2_MIP_FILTER"), ("controller-layout", "PS2_PAD_PROFILE")):
        if value(name):
            env[switch] = value(name)
    if value("controller-layout") in ("racing-triggers", "wheel"):
        env["PS2_PAD_PEDAL_RANGE"] = "2-88,2-88"  # the first pressure that this game answers to, and the first that is full
        if value("controller-layout") == "wheel":
            env["PS2_WHEEL_ACTIONS"] = WHEEL_ACTIONS
        if disc in ANALOG_PEDALS:
            arguments += ["--patches", str(HERE / ANALOG_PEDALS[disc])]
    # The runner reads these from keys.ini itself. Only a command line choice needs a switch.
    if "text-filter" in given:
        env["PS2_SHARP_2D"] = {"soft": "0", "sharp": "1", "sharpest": "2"}[given["text-filter"]]
    if "less-lag" in given:
        env["PS2_PICTURE_QUEUE"] = "0" if given["less-lag"] == "on" else "2"
    for name, switch in (("show-speed", "PS2_SHOW_SPEED"), ("look", "PS2_LOOK"), ("camera-distance", "PS2_CAMERA_DISTANCE"),
                         ("mix-headroom", "PS2_MIX_HEADROOM"), ("gamepad-buttons", "PS2_PAD_BUTTONS")):
        if name in given:
            env[switch] = given[name]
    return env, remove, arguments


# ---- the other forms of the list ----

def profile_parts(table):
    """The settings part of recomplauncher.json. It edits keys.ini, where F1 saves too."""
    settings = []
    for option in table["options"]:
        if not option.get("profile", True):
            continue  # RecompLauncher starts the game without our window
        entry = {"id": option["id"], "label": option["label"], "group": option["group"]}
        if option.get("help"):
            entry["help"] = option["help"]
        if option["id"] == "window-size":
            entry["when"] = {"display": "windowed"}
        entry["choices"] = [{"label": c["label"], "set": {option["key"]: c["word"]}} for c in option["choices"]]
        entry["defaults"] = {option["key"]: option["default"]}
        settings.append(entry)
    keys = table["keys"]
    settings.append({
        "id": "keyboard", "label": keys["label"], "group": "Controls", "help": keys["help"],
        "bindings": {
            "separator": ", ", "max": 3,
            "actions": [{"label": label, "key": key} for key, label, _ in keys["actions"]],
            "names": keys["names"],
        },
        "defaults": {key: value for key, _, value in keys["actions"]},
    })
    return {"config": [{"id": "main", "format": "ini", "file": [{"path": "{data}/keys.ini"}]}], "settings": settings}


def profile(table, existing):
    """recomplauncher.json with the generated parts replaced, everything else as it is."""
    old = json.loads(existing)
    parts = profile_parts(table)
    new = {}
    for name, value in old.items():
        if name == "config":
            continue
        if name == "settings":
            new["config"] = parts["config"]
            value = parts["settings"]
        new[name] = value
    return json.dumps(new, indent=2, ensure_ascii=False) + "\n"


def quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def csharp(table):
    rows = []
    for o in table["options"]:
        rows.append(f"        new Option({quoted(o['id'])}, {quoted(o['key'])}, {quoted(o['label'])}, {quoted(o.get('help', ''))}, "
                    f"{quoted(o['default'])}, {quoted(o.get('first', o['default']))}, {'true' if o.get('size') else 'false'},")
        choices = [f"            {quoted(c['word'])}, {quoted(c['label'])}, {quoted(c.get('flag', ''))}, {quoted(c.get('short', c['word']))}"
                   for c in o["choices"]]
        rows.append(",\n".join(choices) + "),")
    return ("// Generated from options.json by options.py. Change the list there.\n"
            "internal static class OptionList\n{\n    internal static readonly Option[] All = {\n"
            + "\n".join(rows) + "\n    };\n}\n")


def header(table):
    rows, choices = [], []
    for o in table["options"]:
        name = "k_" + o["key"]
        words = ", ".join("{%s, %s, %s}" % (quoted(c["word"]), quoted(c["label"]), "true" if o.get("live") and not c.get("next") else "false")
                          for c in o["choices"])
        choices.append(f"inline constexpr Choice {name}[] = {{{words}}};")
        rows.append("    {%s, %s, %s, %s, %d, Place::%s, %s}," % (
            quoted(o["key"]), quoted(o["label"]), quoted(o["default"]), name, len(o["choices"]), o["menu"],
            "true" if o.get("size") else "false"))
    return "\n".join([
        "#pragma once",
        "",
        "// Generated from the launcher's options.json by its options.py. Change the list there: the start window,",
        "// recomplauncher.json and the command line use the same one.",
        "",
        "namespace options {",
        "",
        "enum class Place { main, display, more, sound, keys };  // the page of the quick menu that shows it",
        "",
        "struct Choice {",
        "    const char *word;   // in keys.ini",
        "    const char *label;  // for the player",
        "    bool live;          // changes the running game; else it counts from the next start",
        "};",
        "",
        "struct Option {",
        "    const char *key;  // the line in keys.ini",
        "    const char *label;",
        "    const char *normal;  // the word that counts without a line",
        "    const Choice *choices;",
        "    int count;",
        "    Place place;",
        "    bool size;  // any WIDTHxHEIGHT is fine too",
        "};",
        "",
        *choices,
        "",
        "inline constexpr Option kAll[] = {",
        *rows,
        "};",
        "",
        "}  // namespace options",
        "",
    ])


def released_header(root):
    """The runner's list as the released patches make it."""
    def patch(name):
        return (root / "patches" / name).read_text(encoding="utf-8").splitlines(True)

    text = [line[1:] for line in patch(RUNNER_PATCH) if line.startswith("+") and not line.startswith("+++")]
    for name in RELEASED_CHANGES:
        new, at = [], 0
        for line in patch(name):
            if line.startswith("@@"):
                start = int(line.split()[1][1:].split(",")[0]) - 1
                new += text[at:start]
                at = start
            elif at or new:
                if line[0] in " -":
                    assert text[at] == line[1:], name
                    at += 1
                if line[0] in " +":
                    new.append(line[1:])
        text = new + text[at:]
    return "".join(text)


def change_patch(name, old, new):
    lines = difflib.unified_diff(old.splitlines(True), new.splitlines(True), "a/" + name, "b/" + name)
    return f"diff --git a/{name} b/{name}\n" + "".join(lines)


def generated(root, table):
    """Every generated file with the text it should have."""
    profile_path = root / "recomplauncher.json"
    return {
        root / "scripts" / "OptionList.cs": csharp(table),
        root / "patches" / LIST_CHANGES: change_patch("host/option_list.hpp", released_header(root), header(table)),
        profile_path: profile(table, profile_path.read_text(encoding="utf-8")),
    }


def usage(table):
    lines = []
    for o in table["options"]:
        flags = [c["flag"] for c in o["choices"] if c.get("flag")]
        words = "|".join(c.get("short", c["word"]) for c in o["choices"])
        if o.get("size"):
            words = "auto|WIDTHxHEIGHT"
        lines.append("  " + " | ".join(flags) if flags else f"  --{o['id']} {words}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate")
    sub.add_parser("usage")
    take = sub.add_parser("take", help="read the option at the front of a command line")
    take.add_argument("arguments", nargs=argparse.REMAINDER)
    switches = sub.add_parser("environment")
    switches.add_argument("--data", required=True)
    switches.add_argument("--given", default="")
    switches.add_argument("--headless", action="store_true")
    switches.add_argument("--disc", default="", help="serial and version")
    switches.add_argument("--shell", action="store_true", help="lines for bash instead of JSON")
    args = parser.parse_args()
    table = load()
    try:
        if args.command == "generate":
            for path, text in generated(HERE.parent, table).items():
                path.write_text(text, encoding="utf-8", newline="\n")
                print(path.relative_to(HERE.parent).as_posix())
        elif args.command == "usage":
            print(usage(table))
        elif args.command == "take":
            found = take_argument(args.arguments[1:] if args.arguments[:1] == ["--"] else args.arguments, table)
            if found is None:
                return 1
            print(f"{found[2]} {found[0]}={found[1]}")
        else:
            env, remove, arguments = environment(parse_given(args.given, table), saved(args.data, table), args.headless, disc=args.disc)
            if args.shell:
                import shlex
                for name in remove:
                    print(f"unset {name}")
                for name, value in env.items():
                    print(f"export {name}={shlex.quote(value)}")
                print("option_args=(" + " ".join(shlex.quote(a) for a in arguments) + ")")
            else:
                print(json.dumps({"set": env, "remove": remove, "arguments": arguments}))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
