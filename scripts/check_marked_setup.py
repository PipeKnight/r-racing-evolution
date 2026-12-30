"""Windows only: the finished EXE as a browser saves it, with Windows' mark of downloaded files, starts the first setup, once with --prepare and once
like a double-click. For each of the two, only the EXE is ended while the build tools are downloaded, and nothing of the setup may go on. A second start in
a fresh folder goes on until the program of the disc is translated and is ended there in the same way. No game data: the disc image is made up here and
holds no game. The EXE, its data folder and the disc image lie under names with square brackets and with letters that
Windows' code page 1252 does not have.

The site of BusyBox, the last of the tools, often refuses GitHub's machines with a 403. When that alone is missing and all other tools are installed, the
check says so and passes. Everything else is a failure.

With --built the EXE is the one of New-LettersTest.ps1, which leaves BusyBox out. Then --prepare goes on until the game of the disc is compiled, and no refusal
is passed over. A third start does the same as --prepare in a folder with plain letters: if that fails too, the names are not the reason.

    check_marked_setup.py EXE [--built]"""
import argparse
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import threading
import time

SECTOR = 2048
TITLE = "R: Racing Evolution"
LETTERS = "[2] Jos\u00e9 \u0141 \u0416"
TOOLS = ("llvm-mingw", "cmake", "ninja", "python", "mingit")  # and then BusyBox
REFUSED = re.compile(r"Couldnotreachhttps://frippery\.org/files/busybox/busybox-[\w-]+\.exeTheremoteserverreturnedanerror:\(403\)Forbidden\.Togetitbyhand:")


def only_busybox_refused(code, said, portable):
    """Did the setup end only because the site of BusyBox refused this machine, with every other tool in its place?"""
    bare = re.sub(r"\s+", "", said)  # PowerShell breaks long lines anywhere
    return (code == 3 and bool(REFUSED.search(bare)) and bare.count("Couldnotreachhttp") == bare.count("Couldnotreachhttps://frippery.org/files/busybox/")
            and all((portable / name / ".installed").is_file() for name in TOOLS) and not (portable / "busybox").exists())


def make_disc(path):
    """The smallest image that the setup takes for the American disc: names and sizes are right, the boot program only returns."""
    code = struct.pack("<4I", 0x03E00008, 0, 0x03E00008, 0)  # jr ra
    elf = bytearray(52)
    elf[:7] = b"\x7fELF\x01\x01\x01"
    struct.pack_into("<HHIII", elf, 16, 2, 8, 1, 0x100000, 52)
    struct.pack_into("<HHH", elf, 40, 52, 32, 1)
    elf += struct.pack("<8I", 1, 0x1000, 0x100000, 0x100000, len(code), len(code), 5, 0x1000)
    elf = elf.ljust(0x1000, b"\0") + code
    files = {"SYSTEM.CNF": b"BOOT2 = cdrom0:\\SLUS_207.21;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n", "SLUS_207.21": bytes(elf)}
    files.update({name: b"made up" for name in ("MOVIE.AFS", "BGM_NPS.DAT", "ENV_NPS.DAT")})
    both = lambda n: struct.pack("<I", n) + struct.pack(">I", n)

    def record(name, sector, size, flags):
        data = both(sector) + both(size) + bytes(7) + bytes([flags, 0, 0]) + struct.pack("<H", 1) + struct.pack(">H", 1) + bytes([len(name)]) + name
        data += bytes(len(data) % 2)
        return bytes([len(data) + 2, 0]) + data
    root = record(b"\0", 20, SECTOR, 2) + record(b"\1", 20, SECTOR, 2)
    body = b""
    for name, data in sorted(files.items()):
        root += record(name.encode() + b";1", 21 + len(body) // SECTOR, len(data), 0)
        body += data + bytes(-len(data) % SECTOR)
    head = bytearray(SECTOR)
    head[:7] = b"\x01CD001\x01"
    head[40:72] = b"MADE UP".ljust(32)
    head[80:88], head[128:132] = both(21 + len(body) // SECTOR), struct.pack("<H", SECTOR) + struct.pack(">H", SECTOR)
    head[156:190] = record(b"\0", 20, SECTOR, 2)
    path.write_bytes(bytes(16 * SECTOR) + bytes(head) + b"\xffCD001\x01".ljust(3 * SECTOR, b"\0") + root.ljust(SECTOR, b"\0") + body)


def press_play(process):
    """Presses the button Play in the start window of this process. Returns whether the window was there."""
    user, found = ctypes.WinDLL("user32"), []
    walk = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def text(window):
        said = ctypes.create_unicode_buffer(200)
        user.GetWindowTextW(wintypes.HWND(window), said, 200)
        return said.value

    def button(window, _):
        if text(window) == "Play":
            found.append(window)
        return True

    def top(window, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(wintypes.HWND(window), ctypes.byref(owner))
        if owner.value == process.pid and text(window) == TITLE and user.IsWindowVisible(wintypes.HWND(window)):
            user.EnumChildWindows(wintypes.HWND(window), walk(button), 0)
        return True
    user.EnumWindows(walk(top), 0)
    for window in found:
        user.PostMessageW(wintypes.HWND(window), 0x00F5, 0, 0)  # BM_CLICK
    return bool(found)


def of_folder(folder):
    """The programs whose command names this folder. The folder above it has a name of its own in every run."""
    command = "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:CHECK_RUN) -and $_.CommandLine.Contains($env:CHECK_FOLDER) } | ForEach-Object { \"$($_.ProcessId) $($_.Name)\" }"
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    return subprocess.run([shell, "-NoProfile", "-Command", command], env={**env, "CHECK_RUN": folder.parent.name, "CHECK_FOLDER": folder.name}, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, check=True).stdout.split("\n")[:-1]


def start(exe, disc, folder, double_click):
    """Starts a marked copy of the EXE in a folder of its own."""
    folder.mkdir()
    program, data = folder / exe.name, folder / "RRacingRecompData"
    shutil.copy(exe, program)
    with open(f"{program}:Zone.Identifier", "w") as mark:
        mark.write("[ZoneTransfer]\nZoneId=3\n")
    data.mkdir()
    env = {k: v for k, v in os.environ.items() if k.upper() != "RECOMPLAUNCHER"}
    if double_click:  # no arguments, a console of its own, and the window with the disc that it remembers
        (data / "disc.txt").write_text(str(disc), encoding="utf-8")
        with open(folder / "said.txt", "wb") as said:
            return subprocess.Popen([program], cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NEW_CONSOLE)
    process = subprocess.Popen([program, "--disc", disc, "--data-dir", data, "--prepare"], cwd=folder, env={**env, "RECOMPLAUNCHER": "1"},
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)

    def keep():  # a pipe, as RecompLauncher has it
        with open(folder / "said.txt", "wb", buffering=0) as said:
            while part := process.stdout.read1(65536):
                said.write(part)
    process.reader = threading.Thread(target=keep, daemon=True)
    process.reader.start()
    return process


def downloading(cache):
    return next(cache.glob("portable/.verify-*"), None) and next((cache / "portable/downloads").glob("*"), None)


def translated(cache):
    return next(cache.glob("backend-*/generated/*/*.cpp"), None)


def built(cache):
    return next(cache.glob("backend-*/build/native-*/.rre-ready"), None)


def trouble(said, cache):
    """What must not be in the output of the EXE without BusyBox, and BusyBox itself."""
    found = re.findall(r"codec can|Unicode\w*Error|command not found", said)
    return found + ["BusyBox is there"] * (cache / "portable/busybox").exists()


def run(exe, disc, folder, double_click, limit, seen, what, without_busybox=False):
    """Goes on until SEEN finds something, then ends only the EXE. Returns what went wrong, or None."""
    name = f"{'double-click' if double_click else '--prepare'}{'' if LETTERS in folder.name else ' in a plain folder'}, {what}"
    cache = folder / "RRacingRecompData/cache/setup"
    began, process = time.monotonic(), start(exe, disc, folder, double_click)
    try:
        clicked, found = not double_click, None
        while not found:
            passed = time.monotonic() - began
            if process.poll() is not None:
                if not double_click:
                    process.reader.join(10)
                if seen is translated and not without_busybox and only_busybox_refused(process.returncode, (folder / "said.txt").read_text(errors="replace"), cache / "portable"):
                    print(f"::warning::{name}: not reached. The site of BusyBox refused this machine (403) after {passed:.0f} s; the marked EXE installed all other tools", flush=True)
                    return None
                return f"{name}: not reached, the setup ended with code {process.returncode} after {passed:.0f} s"
            if passed > limit:
                return f"{name}: not reached within {limit} s" + ("" if clicked else ", the start window did not come")
            clicked = clicked or press_play(process)
            found = seen(cache)
            time.sleep(0.2)
        if seen is built and not (found.parent / "librecomp_rc.a").is_file():
            return f"{name}: built without the achievements library"
        print(f"{name}: reached after {time.monotonic() - began:.0f} s: {found.name}", flush=True)
        before = of_folder(folder)
    finally:
        process.kill()
        process.wait()
    end = time.monotonic() + 15
    while (left := of_folder(folder)) and time.monotonic() < end:
        time.sleep(0.5)
    print(f"{name}: {len(before)} programs worked, {len(left)} were left after the EXE was ended", flush=True)
    if len(before) < 2:
        return f"{name}: the setup was not seen at work"
    if without_busybox and (wrong := trouble((folder / "said.txt").read_text(encoding="utf-8", errors="replace"), cache)):
        return f"{name}: {', '.join(sorted(set(wrong)))}"
    return f"{name}: went on after the EXE was ended: {left}" if left else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("exe", type=Path)
    parser.add_argument("--limit", type=int, default=1200, help="seconds for each start")
    parser.add_argument("--built", action="store_true", help="the EXE without BusyBox, up to the compiled game")
    args = parser.parse_args()
    sys.stdout.reconfigure(errors="backslashreplace")
    with tempfile.TemporaryDirectory(prefix="marked-", ignore_cleanup_errors=True) as temp:
        temp = Path(temp).resolve()
        discs = {letters: temp / f"made up {letters}.iso" for letters in (LETTERS, "plain")}
        for disc in discs.values():
            make_disc(disc)

        if args.built:
            print("THIS TEST LEAVES BUSYBOX OUT: not downloaded, not replaced", flush=True)

        def both(way):
            name, double_click, letters = way
            whole = ("whole", built, "game compiled") if args.built and not double_click else ("whole", translated, "program translated")
            parts = [whole] if args.built else [("tools", downloading, "tools being downloaded"), whole]
            return [run(args.exe.resolve(), discs[letters], temp / f"{name}-{short} {letters}", double_click, args.limit, seen, what, args.built) for short, seen, what in parts]
        ways = [("marked-prepare", False, LETTERS), ("marked-click", True, LETTERS)] + [("marked-prepare", False, "plain")] * args.built
        with ThreadPoolExecutor(2) as pool:
            wrong = [w for some in pool.map(both, ways) for w in some if w]
        if wrong:
            for file in sorted([*temp.glob("marked-*/said.txt"), *temp.glob("marked-*/RRacingRecompData/logs/last-build-error.txt")]):
                print(f"== the end of {file.relative_to(temp)}\n" + "\n".join(file.read_text(encoding="utf-8", errors="replace").splitlines()[-40:]), flush=True)
            raise SystemExit("\n".join(wrong))
    print("Nothing was wrong with the marked EXE, and nothing went on without it")


if __name__ == "__main__":
    main()
