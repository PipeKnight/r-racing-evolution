"""Windows only: where does the finished start program put the game's files, and does it move them safely? No game data.

The real sources of the EXE are compiled with a stand-in for PowerShell, which writes down what it was given and can play the game.
The windows are read and used by messages, as a player would with the mouse. The folders have other names than the game's own, so an installation
on this computer is left alone. After Check-FolderChoice.py of my port of WRC: Rally Evolved (33b0114); its helpers come from The Fast and the
Furious."""
import ctypes
from ctypes import wintypes
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

SCRIPTS = Path(__file__).resolve().parent
CSC = [os.environ.get("CSC") or str(Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe")]
PARTS = "first", "known", "moving", "running", "window"
PART = sys.argv[1] if sys.argv[1:] else ""
NAME, CARD = f"FolderTest{PART.title()}Data", "rre-slus-20721.ps2"
REPORT = r"""using System; using System.Diagnostics; using System.IO;
class Report {
    static void Main(string[] args) {
        if (args.Length > 0 && args[0] == "play") {  // stands in for the game
            File.WriteAllText(args[1], Process.GetCurrentProcess().Id.ToString());
            System.Threading.Thread.Sleep(120000);
            return;
        }
        string game = Environment.GetEnvironmentVariable("TEST_GAME");
        if (!String.IsNullOrEmpty(game)) {
            File.WriteAllText(game + ".shell", Process.GetCurrentProcess().Id.ToString());
            using (var run = Process.Start(new ProcessStartInfo(game, "play \"" + game + ".pid\"") {UseShellExecute = false})) run.WaitForExit();
            return;
        }
        File.WriteAllLines(Environment.GetEnvironmentVariable("TEST_REPORT"), args);
    }
}"""
user = ctypes.WinDLL("user32", use_last_error=True)
EACH = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user.GetParent.restype, user.GetParent.argtypes = wintypes.HWND, [wintypes.HWND]
user.GetDlgCtrlID.argtypes = [wintypes.HWND]
results, begin = [], time.monotonic()


def said_in(file):
    """The output of a program: in UTF-8 on GitHub's machines, elsewhere in the code page of the console or, under Wine, of Windows."""
    data = file.read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        every = [data.decode(page, errors="replace") for page in ("oem", "mbcs")]
        return next((said for said in every if "für" in said), every[0])


def check(name, good, seen=""):
    results.append(bool(good))
    print(f"{PART:8} {time.monotonic() - begin:4.0f} s  " + ("ok      " if good else "FAILED  ") + name + ("" if good else f": {seen}"), flush=True)


def text(window):
    value = ctypes.create_unicode_buffer(4000)
    user.SendMessageTimeoutW(window, 0x0D, 4000, value, 2, 5000, None)  # WM_GETTEXT
    return value.value


def kind(window):
    value = ctypes.create_unicode_buffer(200)
    user.GetClassNameW(wintypes.HWND(window), value, 200)
    return value.value


def windows(pid):
    found = []

    def each(window, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(owner))
        if owner.value == pid and user.IsWindowVisible(wintypes.HWND(window)) and ("WindowsForms" in kind(window) or kind(window) == "#32770"):
            found.append(window)
        return True
    user.EnumWindows(EACH(each), 0)
    return found


def parts(window):
    found = []
    user.EnumChildWindows(wintypes.HWND(window), EACH(lambda part, _: found.append(part) or True), 0)
    return found


started = []


class Program:
    """The launcher, started as by a double-click, and what it does until it ends."""
    def __init__(self, program, report, *options, **more):
        self.report = report
        report.unlink(missing_ok=True)
        self.out = report.with_suffix(".out")
        with self.out.open("wb") as stream:
            self.process = subprocess.Popen([str(program), *map(str, options)], cwd=program.parent, stdin=subprocess.DEVNULL, stdout=stream,
                                            stderr=subprocess.STDOUT, env=dict(os.environ, TEST_REPORT=str(report), **more))
        started.append(self.process)

    def window(self, what, seconds=60):
        """The next window: 'disc' is the choice of a file, 'folder' our own one, 'message' a message box."""
        end = time.monotonic() + seconds
        while time.monotonic() < end and self.process.poll() is None:
            for window in windows(self.process.pid):
                inner = [kind(part) for part in parts(window)]
                if what == ("folder" if "WindowsForms" in kind(window) else "disc" if any("Edit" in name for name in inner) else "message") and len(inner) > 1:
                    time.sleep(0.5)
                    return window
            time.sleep(0.1)
        said = said_in(self.out)
        raise SystemExit(f"No window '{what}'; exit {self.process.poll()}, windows {[(kind(w), text(w), [(kind(p), text(p)) for p in parts(w)]) for w in windows(self.process.pid)]}\n{said}")

    def form(self, button):
        """Our window that has this button: its fields, its buttons and its texts."""
        end = time.monotonic() + 60
        while time.monotonic() < end:
            for window in windows(self.process.pid):
                every = parts(window)
                buttons = {text(p): p for p in every if "BUTTON" in kind(p).upper()}
                if button in buttons and enabled(window):
                    time.sleep(0.3)
                    return [p for p in every if "EDIT" in kind(p).upper()], buttons, lambda: "\n".join(text(p) for p in every if "STATIC" in kind(p).upper())
            if self.process.poll() is not None:
                break
            time.sleep(0.1)
        raise SystemExit(f"No window with {button!r}; exit {self.process.poll()}, windows {[(text(w), [text(p) for p in parts(w)]) for w in windows(self.process.pid)]}\n{said_in(self.out)}")

    def write(self, field, value):
        user.SendMessageTimeoutW(field, 0x0C, 0, ctypes.create_unicode_buffer(str(value)), 2, 5000, None)
        time.sleep(0.3)

    def press(self, button):
        user.PostMessageW(button, 0xF5, 0, 0)  # BM_CLICK
        time.sleep(0.3)

    def dismiss(self):
        window = self.window("message")
        said = "\n".join(text(p) for p in parts(window))
        user.PostMessageW(window, 0x10, 0, 0)  # WM_CLOSE
        return said

    def end(self):
        """Exit code, the data and the setup folder that PowerShell was given, and the output."""
        try:
            code = self.process.wait(90)
        except subprocess.TimeoutExpired:
            shown = [[text(w), *(text(p) for p in parts(w))] for w in windows(self.process.pid)]
            raise SystemExit(f"The program waits. Its windows: {shown}\n{said_in(self.out)}")
        given = self.report.read_text(encoding="utf-8").splitlines() if self.report.is_file() else []
        value = lambda name: given[given.index(name) + 1] if name in given else None
        return code, value("-DataDirectory"), value("-SetupDirectory"), said_in(self.out)


def enabled(window):
    return bool(user.IsWindowEnabled(wintypes.HWND(window)))


def tree(folder):
    return {f.relative_to(folder).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in folder.rglob("*") if f.is_file()}


BACKEND, SLOT = "cache/setup/backend-0123456789ab", "rre-slus-20721-0001"
BUILD = f"{BACKEND}/build/native-{SLOT}"
READY, PREPARED = f"{BUILD}/.rre-ready", f"cache/157e1781/{SLOT}/.easy-setup-opening-v3-1.00"
PLACES = f"{BUILD}/build.ninja", f"{BUILD}/CMakeCache.txt"  # notes of CMake about its folder
TOOLS = "cache/setup/portable/cmake/share/CMakeCache.txt"
KEYS = "# mine\ncross = Space\ndisplay = windowed\npicture_format = original\nstart_window = show\n"


def player(folder, prepared=True):
    """What an installation of 1.0.x has: files of a player and a made-up setup."""
    for name, size in ((CARD, 300000), ("states/one [1].state", 200000), ("logs/a.log", 100), ("support/1.0.2-x/LICENSE", 1000), (f"{BUILD}/ps2run.exe", 5000),
                       ("cache/setup/portable/python/python.exe", 7000), (f"cache/157e1781/{SLOT}/vu/a.dll", 4000)):
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(os.urandom(size))
    for name in (*PLACES, TOOLS):
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(str(folder))
    (folder / READY).write_text("setup-30")
    if prepared:
        (folder / PREPARED).write_text("runner 1 2\nvu/a.dll\n")
    (folder / "keys.ini").write_bytes(KEYS.encode())


def same(folder, before, gone=PLACES):
    """The files of an installation; a start notes the disc. After a move the notes of CMake about the old place are gone."""
    now = tree(folder)
    return folder.is_dir() and all(now.get(name) == value for name, value in before.items() if name != "disc.txt" and name not in gone)


def sources():
    """The files that New-WindowsPreview.ps1 compiles into the EXE."""
    return re.findall(r"\$PSScriptRoot '(\w+\.cs)'", (SCRIPTS / "New-WindowsPreview.ps1").read_text(encoding="utf-8-sig"))


def compiled(temp, output):
    shell = 'Path.Combine(Environment.SystemDirectory, "WindowsPowerShell", "v1.0", "powershell.exe")'
    changes = {"RRacingRecomp.cs": (shell, f'@"{temp / "shell.exe"}"'), "FolderLine.cs": ('"RRacingRecompData"', f'"{NAME}"')}
    files = []
    for name in sources():
        text = (SCRIPTS / name).read_text(encoding="utf-8-sig")
        if name in changes:
            old, new = changes.pop(name)
            if text.count(old) != 1:
                raise SystemExit(f"{old} is there {text.count(old)} times in {name}")
            text = text.replace(old, new)
        (temp / name).write_text(text, encoding="utf-8-sig")
        files.append(str(temp / name))
    if changes:
        raise SystemExit(f"Not compiled into the EXE: {list(changes)}")
    subprocess.run([*CSC, "/nologo", "/platform:x64", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", f"/out:{output}", *files], check=True)


def play(run, disc):
    fields, buttons, _ = run.form("Change...")
    run.write(fields[0], disc)
    run.press(buttons["Play"])
    return run.end()


def close(run):
    """Closes the start window and returns the exit code."""
    main = next(w for w in windows(run.process.pid) if "Play" in [text(p) for p in parts(w)])
    user.PostMessageW(main, 0x10, 0, 0)  # WM_CLOSE
    try:
        return run.process.wait(60)
    except subprocess.TimeoutExpired:
        shown = [(w == main, kind(w), text(w)) for w in windows(run.process.pid)]
        raise SystemExit(f"The program goes on after its window was closed. Its windows now: {shown}\n{said_in(run.out)}")


def choose(run, folder, button="Use this folder"):
    """Types a folder into our second window."""
    _, buttons, _ = run.form("Change...")
    run.press(buttons["Change..."])
    places, inner, told = run.form(button)
    run.write(places[0], folder)
    said = told()
    run.press(inner[button])
    return said


def first(temp, other, report, disc, note, usual, built):
    """The first start, with and without another folder, and later ones."""
    home = other / "Spiele für mich"
    home.mkdir()
    shutil.copy(built, home / "Game.exe")
    beside = home / NAME
    run = Program(home / "Game.exe", report)
    fields, buttons, said = run.form("Change...")
    check("the start window says where the files go", str(beside) in said() and "GB free there, the setup needs 2.5 GB" in said(), said())
    if os.environ.get("TEST_PICTURE"):
        time.sleep(float(os.environ["TEST_PICTURE"]))
    code = close(run)
    check("closed, it leaves nothing behind", code == 0 and not beside.exists() and not note.exists() and not usual.exists(), (code, os.listdir(home)))
    code, data, setup, out = play(Program(home / "Game.exe", report), disc)
    check("without a change everything goes beside the program, as before", (code, data, setup) == (0, str(beside), str(beside / "cache/setup")), (code, data, setup, out))
    keys = (beside / "keys.ini").read_text()
    check("a first start is full screen with the wide camera, as before", "display = fullscreen" in keys and "picture_format = wide" in keys, keys)
    check("the program says where the files are", f"The game's files are in {beside}" in out, out)
    newer = temp / "Downloads"
    newer.mkdir()
    shutil.copy(built, newer / "Game-new.exe")
    run = Program(newer / "Game-new.exe", report)
    _, _, said = run.form("Change...")
    check("a newer program in another folder finds them", str(beside) in said() and "the setup needs" not in said(), said())
    code, data, _, out = play(run, disc)
    check("and uses them", code == 0 and data == str(beside) and not (newer / NAME).exists(), (code, data, out))
    shutil.rmtree(beside)
    note.unlink()

    run = Program(home / "Game.exe", report)
    fields, buttons, said = run.form("Change...")
    run.write(fields[0], disc)
    chosen = other / "Racing files"
    choose(run, chosen)
    time.sleep(1)
    _, buttons, said = run.form("Change...")
    check("another folder can be chosen before the setup", str(chosen) in said() and not chosen.exists(), said())
    run.press(buttons["Play"])
    code, data, setup, out = run.end()
    check("the setup goes there", (code, data, setup) == (0, str(chosen), str(chosen / "cache/setup")) and not beside.exists() and (chosen / "keys.ini").is_file(), (code, data, setup, out))
    check("the folder is noted", note.read_text(encoding="utf-8").strip() == str(chosen))
    code, data, _, out = Program(home / "Game.exe", report, "--prepare", "--disc", disc).end()
    check("a start with options uses it too", code == 0 and data == str(chosen), (code, data, out))

    away, before = temp / "launcher data", note.read_bytes()
    for name, options, more in (("--data-dir", ("--data-dir", away), {}), ("RecompLauncher", (), {"RECOMPLAUNCHER_DATA": str(away)})):
        away.mkdir(exist_ok=True)
        code, data, _, out = Program(home / "Game.exe", report, "--prepare", "--disc", disc, *options, **more).end()
        check(f"{name} decides alone", code == 0 and data == str(away) and note.read_bytes() == before and "files are in" not in out, (code, data, out))
    code, _, _, out = Program(home / "Game.exe", report, "--move", other / "x", "--data-dir", away).end()
    check("--move does not touch a folder that somebody else names", code and "does not go with" in out and not (other / "x").exists(), (code, out))
    code, data, _, out = Program(newer / "Game-new.exe", report, "--where").end()
    check("--where opens nothing and lists the places", code == 0 and data is None and str(chosen / CARD) in out, (code, out))


def known(temp, other, report, disc, note, usual, built):
    """A newer program in another folder. Versions up to 1.0.3 left no note about theirs, so the player shows it. Folders that do not fit."""
    home, newer = other / "Old one", other / "Downloads"
    for folder in (home, newer):
        folder.mkdir()
        shutil.copy(built, folder / "Game.exe")
    old = home / NAME
    player(old)
    (old / "disc.txt").write_text(str(disc))
    before = tree(old)
    wrong = other / "WrcRecompData"
    wrong.mkdir()
    (wrong / "keys.ini").write_text("display = fullscreen\n")
    run = Program(newer / "Game.exe", report)
    _, _, said = run.form("Change...")
    check("without a note the newer program suggests its own place", str(newer / NAME) in said() and "the setup needs" in said(), said())
    choose(run, wrong)
    refused = run.dismiss()
    _, _, said = run.form("Change...")
    check("the folder of another game is refused", "another game" in refused and str(newer / NAME) in said() and os.listdir(wrong) == ["keys.ini"], (refused, said()))
    choose(run, wrong / "mine")  # deleted with the other game, as its window says one may, this game's memory card would be gone too
    inside = run.dismiss()
    check("a place inside it is refused too", "another game" in inside and str(wrong) in inside and os.listdir(wrong) == ["keys.ini"], inside)
    titled = other / "Some games"
    titled.mkdir()
    (titled / "keys.ini").write_text("display = fullscreen\n")
    (titled / "About this folder.txt").write_text("Some Other Game\n\nThis folder holds the game.\n")
    run.form("Change...")
    choose(run, titled)
    told = run.dismiss()
    check("another game is known by the title in its text", "another game" in told and len(os.listdir(titled)) == 2, told)
    code, _, _, out = Program(home / "Game.exe", report, "--move", wrong / "moved").end()
    check("an installation does not move into it", code and "another game" in out and same(old, before, ()) and os.listdir(wrong) == ["keys.ini"], (code, out))
    run.form("Change...")
    choose(run, home)  # the folder with the old program in it is enough
    time.sleep(1)
    fields, buttons, said = run.form("Change...")
    check("the player shows it the old installation", str(old) in said() and "the setup needs" not in said(), said())
    check("the disc image is known from there", text(fields[0]) == str(disc), text(fields[0]))
    run.press(buttons["Play"])
    code, data, _, out = run.end()
    check("it is used as it is, with card, keys and quick saves", code == 0 and data == str(old) and same(old, before, ()) and not (newer / NAME).exists(), (code, data, out))
    check("and found by itself from then on", note.read_text(encoding="utf-8").strip() == str(old))
    far = other / ("a" * (92 - len(str(other))))
    code, _, _, out = Program(newer / "Game.exe", report, "--move", far).end()
    check("a path that is too long for the tools is refused", code and "too long" in out and same(old, before, ()) and not far.exists(), (code, out))
    deep = other / ("b" * (85 - len(str(other))))
    deep.mkdir()
    shutil.copy(built, deep / "Game.exe")
    note.unlink()
    run = Program(deep / "Game.exe", report)
    _, _, said = run.form("Change...")
    check("and not suggested either", str(usual) in said(), said())
    close(run)
    guest = wrong / "programs"
    guest.mkdir()
    shutil.copy(built, guest / "Game.exe")
    run = Program(guest / "Game.exe", report)
    _, _, said = run.form("Change...")
    check("the place beside a program in such a folder is not suggested", str(usual) in said(), said())
    close(run)


def moving_parts(temp, other, report, disc, note, usual, built):
    """An installation of an older version, and moving it."""
    home = other / "Old [1]"
    home.mkdir()
    shutil.copy(built, home / "Game.exe")
    old = home / NAME
    player(old)
    before = tree(old)
    run = Program(home / "Game.exe", report)
    _, _, said = run.form("Change...")
    check("an installation of an older version is found", str(old) in said() and "the setup needs" not in said(), said())
    code, data, setup, out = play(run, disc)
    check("it goes on unchanged", (code, data, setup) == (0, str(old), str(old / "cache/setup")) and same(old, before, ()), (code, data, out))
    where = Program(home / "Game.exe", report, "--where").end()[-1]
    check("--where lists the places", all(str(p) in where for p in (old / CARD, old / "keys.ini", old / "states", old / "logs", old / "cache/setup/portable")), where)
    now = tree(old)
    code, _, _, out = Program(home / "Game.exe", report, "--move", old / "inner").end()
    check("a folder inside the old one is refused", code and "inside the other" in out and tree(old) == now, (code, out))
    there = other / "Moved"
    code, _, _, out = Program(home / "Game.exe", report, "--move", there).end()
    check("the files move", code == 0 and same(there, now) and not old.exists(), (code, out))
    check("the notes about the old place are gone, those of the tools are not", not any((there / name).exists() for name in PLACES) and (there / TOOLS).is_file())
    check("a finished game stays ready", (there / READY).is_file())
    code, data, setup, out = Program(home / "Game.exe", report, "--prepare", "--disc", disc).end()
    check("the next start uses the new folder", (code, data, setup) == (0, str(there), str(there / "cache/setup")), (code, data, setup, out))

    (there / PREPARED).unlink()  # as if the setup had ended before the last step
    for game in ("linked", "only"):
        (there / BACKEND / "games" / game).mkdir(parents=True)
    (there / BACKEND / "games/only/disc.iso").write_bytes(b"the only copy of a disc image")
    now = tree(there)
    image = there.with_name("my disc.iso")
    image.write_bytes(os.urandom(5000))
    linked = f"{BACKEND}/games/linked/disc.iso"
    os.link(image, there / linked)  # as scripts/port.sh of the build makes it
    content = image.read_bytes()
    run = Program(home / "Game.exe", report)
    drive = temp / "Another drive"
    told = choose(run, drive, "Move the files")
    check("the window for moving names the old folder", str(there) in told and "compared first" in told, told)
    end = time.monotonic() + 60
    while time.monotonic() < end and there.exists():
        time.sleep(0.2)
    time.sleep(1)
    fields, buttons, said = run.form("Change...")
    check("the files move with the button, to another drive too", same(drive, now, (*PLACES, READY)) and not there.exists() and str(drive) in said(), said())
    check("the build's second name of the disc image does not become a copy", not (drive / linked).exists() and image.read_bytes() == content)
    check("a game that is not prepared to the end is built again", not (drive / READY).exists())
    run.press(buttons["Play"])
    code, data, _, out = run.end()
    check("and the game starts from there", code == 0 and data == str(drive) and same(drive, now, (*PLACES, READY)), (code, data, out))
    check("with the player's keys and choices", (drive / "keys.ini").read_bytes() == KEYS.encode(), (drive / "keys.ini").read_text())


def running(temp, other, report, disc, note, usual, built):
    """Nothing moves while the setup or the game works."""
    home = other / "Home"
    home.mkdir()
    shutil.copy(built, home / "Game.exe")
    old = home / NAME
    player(old)
    game = old / BUILD / "ps2run.exe"
    shutil.copy(temp / "shell.exe", game)
    lock, before = old / "cache/setup/.setup.lock", tree(old)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype, kernel.CreateFileW.argtypes = wintypes.HANDLE, [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    held = kernel.CreateFileW(str(lock), 0xC0000000, 0, None, 4, 0x80, None)  # as Run-Windows.ps1 opens it: nobody else
    code, _, _, out = Program(home / "Game.exe", report, "--move", other / "During the setup").end()
    kernel.CloseHandle(held)
    check("during a setup nothing is moved", code and "still running" in out and same(old, before, ()) and not (other / "During the setup").exists(), (code, out))
    # Closing the start program takes the game along. But when PowerShell in the middle ends, it lets go of the game, which goes on
    run = Program(home / "Game.exe", report, TEST_GAME=str(game))
    fields, buttons, _ = run.form("Change...")
    run.write(fields[0], disc)
    run.press(buttons["Play"])
    notes = [Path(f"{game}.shell"), Path(f"{game}.pid")]
    end = time.monotonic() + 60
    while time.monotonic() < end and not (notes[1].is_file() and notes[1].read_text().strip()):
        time.sleep(0.1)
    ids = [int(f.read_text()) for f in notes]
    os.kill(ids[0], 9)
    run.process.wait(60)
    code, _, _, out = Program(home / "Game.exe", report, "--move", other / "During the game").end()
    check("while only the game itself still runs nothing is moved", code and "still running" in out and same(old, before, ()) and not (other / "During the game").exists(), (code, out))
    os.kill(ids[1], 9)
    time.sleep(0.5)
    code, _, _, out = Program(home / "Game.exe", report, "--move", other / "Afterwards").end()
    check("afterwards it moves", code == 0 and same(other / "Afterwards", before) and not old.exists(), (code, out))


def window(temp, other, report, disc, note, usual, built):
    """Test-StartWindow.cs: the settings of the start window."""
    files = [temp / name for name in sources()]
    subprocess.run([*CSC, "/nologo", "/platform:x64", "/main:TestStartWindow", "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", f"/out:{temp / 'window.exe'}",
                    str(SCRIPTS / "Test-StartWindow.cs"), *map(str, files)], check=True)
    (temp / "empty").mkdir()
    run = subprocess.run([temp / "window.exe", temp / "empty"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=240, check=False)
    print(run.stdout)
    check("the settings of the start window", run.returncode == 0 and "all fine" in run.stdout, run.returncode)


def part():
    local = Path(os.environ["LOCALAPPDATA"])
    if list(local.glob(NAME + "*")):
        raise SystemExit(f"{local} already has files of this test")
    with tempfile.TemporaryDirectory(prefix="rre", ignore_cleanup_errors=True) as temp:
        temp = Path(temp).resolve()
        (temp / "Report.cs").write_text(REPORT)
        subprocess.run([*CSC, "/nologo", f"/out:{temp / 'shell.exe'}", str(temp / "Report.cs")], check=True)
        compiled(temp, temp / "built.exe")
        disc = temp / "my disc [Europe].iso"
        disc.write_bytes(bytes(2048))
        other = Path(tempfile.mkdtemp(prefix="rre", dir=os.environ["TEST_OTHER"]))
        print(f"{PART:8} temporary files on {temp.drive}, the other drive is {other.drive}", flush=True)
        try:
            {"first": first, "known": known, "moving": moving_parts, "running": running, "window": window}[PART](temp, other, temp / "report.txt", disc, local / f"{NAME}.txt", local / NAME, temp / "built.exe")
        finally:
            for process in started:  # one that still waits for an answer
                if process.poll() is None:
                    process.kill()
                    process.wait()
            shutil.rmtree(other, ignore_errors=True)
            shutil.rmtree(local / NAME, ignore_errors=True)
            (local / f"{NAME}.txt").unlink(missing_ok=True)
    if not results or not all(results):
        sys.exit("The choice of the folder does not work as it should")


def main():
    sys.stdout.reconfigure(errors="backslashreplace")
    if os.name != "nt":
        raise SystemExit("This test needs Windows")
    if PART:
        return part()
    drive, letter = None, None
    with tempfile.TemporaryDirectory(prefix="rre", ignore_cleanup_errors=True) as temp:
        if not os.environ.get("TEST_OTHER"):
            # another drive: a real one if there is one, otherwise a letter for a folder; the program treats both the same
            letter = next((f"{c}:" for c in "DEZ" if Path(f"{c}:/").is_dir() and f"{c}:" != Path(temp).resolve().drive and os.access(f"{c}:/", os.W_OK)), None)
            if letter is None:
                letter = drive = next(f"{c}:" for c in "XYVW" if not Path(f"{c}:/").exists())
                subprocess.run(["subst", drive, temp], check=True)
            os.environ["TEST_OTHER"] = f"{letter}/"
        try:  # the parts have nothing in common, so they run at the same time
            runs = [(name, subprocess.Popen([sys.executable, "-B", __file__, name], stdin=subprocess.DEVNULL)) for name in PARTS]
            for name, run in runs:
                print(f"{name}: {'passed' if run.wait() == 0 else 'FAILED'}", flush=True)
        finally:
            if drive:
                subprocess.run(["subst", drive, "/d"], check=False)
    print(f"{time.monotonic() - begin:.0f} s")
    if any(run.returncode for _, run in runs):
        sys.exit("The choice of the folder does not work as it should")


if __name__ == "__main__":
    main()
