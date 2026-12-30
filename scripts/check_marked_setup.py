"""Windows only: the finished EXE as a browser saves it, with Windows' mark of downloaded files, starts the first setup, once with --prepare and once
like a double-click. Both go on until the first file is compiled. Then only the EXE is ended, and nothing of the setup may go on. No game data: the disc
image is made up here and holds no game. Downloads the build tools twice.

    check_marked_setup.py EXE"""
import argparse
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
import time

SECTOR = 2048
TITLE = "R: Racing Evolution"


def make_disc(path):
    """The smallest image that the setup takes for the American disc: names and sizes are right, the boot program is an empty shell."""
    elf = bytearray(52)
    elf[:7] = b"\x7fELF\x01\x01\x01"
    struct.pack_into("<HH", elf, 16, 2, 8)
    files = {"SYSTEM.CNF": b"BOOT2 = cdrom0:\\SLUS_207.21;1\r\nVER = 1.00\r\nVMODE = NTSC\r\n", "SLUS_207.21": bytes(elf)}
    files.update({name: b"made up" for name in ("MOVIE.AFS", "BGM_NPS.DAT", "ENV_NPS.DAT")})
    both = lambda n: struct.pack("<I", n) + struct.pack(">I", n)

    def record(name, sector, size, flags):
        data = both(sector) + both(size) + bytes(7) + bytes([flags, 0, 0]) + struct.pack("<H", 1) + struct.pack(">H", 1) + bytes([len(name)]) + name
        data += bytes(len(data) % 2)
        return bytes([len(data) + 2, 0]) + data
    root = record(b"\0", 20, SECTOR, 2) + record(b"\1", 20, SECTOR, 2)
    body = b""
    for number, (name, data) in enumerate(sorted(files.items())):
        root += record(name.encode() + b";1", 21 + number, len(data), 0)
        body += data.ljust(SECTOR, b"\0")
    head = bytearray(SECTOR)
    head[:7] = b"\x01CD001\x01"
    head[40:72] = b"MADE UP".ljust(32)
    head[80:88], head[128:132] = both(21 + len(files)), struct.pack("<H", SECTOR) + struct.pack(">H", SECTOR)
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


def setup(exe, disc, folder, double_click, limit):
    """Returns what went wrong, or None."""
    name = "double-click" if double_click else "--prepare"
    folder.mkdir()
    program, data, log = folder / exe.name, folder / "RRacingRecompData", folder / "said.txt"
    shutil.copy(exe, program)
    with open(f"{program}:Zone.Identifier", "w") as mark:
        mark.write("[ZoneTransfer]\nZoneId=3\n")
    data.mkdir()
    env = {k: v for k, v in os.environ.items() if k.upper() != "RECOMPLAUNCHER"}
    began = time.monotonic()
    with open(log, "wb") as said:
        if double_click:  # no arguments, a console of its own, and the window with the disc that it remembers
            (data / "disc.txt").write_text(str(disc), encoding="utf-8")
            process = subprocess.Popen([program], cwd=folder, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            process = subprocess.Popen([program, "--disc", disc, "--data-dir", data, "--prepare"], cwd=folder, env={**env, "RECOMPLAUNCHER": "1"},
                                       stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            clicked, compiled = not double_click, None
            while not compiled:
                if process.poll() is not None:
                    return f"{name}: ended with code {process.returncode} after {time.monotonic() - began:.0f} s, before anything was compiled"
                if time.monotonic() - began > limit:
                    return f"{name}: " + ("nothing was compiled" if clicked else "the start window did not come") + f" within {limit} s"
                clicked = clicked or press_play(process)
                compiled = next((file for place in (data / "cache/setup").glob("backend-*") for file in place.rglob("*.o*") if file.suffix in (".o", ".obj")), None)
                time.sleep(1)
            print(f"{name}: the first file was compiled after {time.monotonic() - began:.0f} s: {compiled.name}", flush=True)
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
    return f"{name}: went on after the EXE was ended: {left}" if left else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("exe", type=Path)
    parser.add_argument("--limit", type=int, default=1200, help="seconds for each of the two")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="marked-", ignore_cleanup_errors=True) as temp:
        temp = Path(temp).resolve()
        make_disc(temp / "made up.iso")
        jobs = {"marked-prepare": False, "marked-click": True}
        with ThreadPoolExecutor(2) as pool:
            wrong = [w for w in pool.map(lambda job: setup(args.exe.resolve(), temp / "made up.iso", temp / job[0], job[1], args.limit), jobs.items()) if w]
        if wrong:
            for job in jobs:
                for file in [temp / job / "said.txt", *(temp / job).glob("RRacingRecompData/logs/*")]:
                    if file.is_file():
                        print(f"== {file.relative_to(temp)}\n" + "\n".join(file.read_text(errors="replace").splitlines()[-30:]))
            raise SystemExit("\n".join(wrong))
    print("A marked EXE sets up the game, and nothing goes on without it")


if __name__ == "__main__":
    main()
