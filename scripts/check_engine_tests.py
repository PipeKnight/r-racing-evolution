"""Builds the engine with all patches, without a game, and runs its own tests of what this game's patches change.

usage: check_engine_tests.py BACKEND_ZIP

For Linux, Windows and macOS, without a disc. It needs cmake, ninja, sh and, outside Windows, clang++ (or the compiler in CXX). The engine does not compile
without the graphics library wgpu-native, so its own script fetches that, as in the setup; nothing is drawn with it. The window with its controllers needs
SDL2: installed on Linux and macOS, fetched by the engine's script on Windows. There it also fetches the compiler that the setup gives to players: another
one destroys the data of a finished program in another order, and a thread that still reads then crashes.

The idea of building single test programs without a game comes from my ports of Racing Battle and WRC II Extreme."""
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

from check_queue_wakes import ARCHIVE, ROOT

# The disc read beside the game, also with a thread that comes late as on a busy computer; the vector unit's reciprocal and divide; when Auto goes from 2x to 1x;
# the page that sets up a steering wheel; the controllers in each layout, also in a window in the background. Only ps2padtest compiles host/window.cpp.
# NAME=VALUE is for the surroundings of a test.
LAYOUTS = ("classic", "racing-triggers", "wheel")
TESTS = (("ps2discbesidetest",), ("ps2discbesidetest", "late"), ("ps2reciprocaltest",), ("ps2autoscaletest",), ("ps2wheelpagetest",),
         *(("ps2padtest", "PS2_PAD_PROFILE=" + layout) for layout in LAYOUTS))


def players_compiler(sources, work):
    """The Windows compiler, by the address and the checksum that stand in the engine."""
    text = (sources / "scripts/wine-bench.sh").read_text(encoding="utf-8")
    version, = re.findall(r"^LLVM=[\"']?([\w.-]+)", text, re.M)
    checksum, = re.findall(r"^SHA_LLVM_WIN=[\"']?([0-9a-f]{64})", text, re.M)
    archive = work / "compiler.zip"
    with urllib.request.urlopen(f"https://github.com/mstorsjo/llvm-mingw/releases/download/{version}/llvm-mingw-{version}-ucrt-x86_64.zip", timeout=120) as page, archive.open("wb") as file:
        shutil.copyfileobj(page, file)
    with archive.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != checksum:
            sys.exit("The compiler's checksum is wrong")
    with zipfile.ZipFile(archive) as file:
        file.extractall(work / "compiler")
    return next((work / "compiler").glob("*/bin/clang++.exe"))


def fetch_libraries(sources, env):
    """The graphics library and, for Windows, SDL2 by the engine's own scripts, where the pinned releases stand with their checksums."""
    libraries = {"wgpu": "wgpu-native/lib/libwgpu_native.a", **({"sdl2": "sdl2/bin/SDL2.dll"} if os.name == "nt" else {})}
    if os.name == "nt":  # without unzip the script takes tar. Only the one of Windows reads ZIP files, and Git's stands before it on GitHub's machines
        env = dict(env, PATH=str(Path(os.environ["SystemRoot"]) / "System32") + os.pathsep + env["PATH"])
    for name, file in libraries.items():
        subprocess.run([shutil.which("sh") or sys.exit("No sh"), f"scripts/fetch_{name}.sh"], cwd=sources, env=env, check=True)
        if not (sources / "third_party" / file).is_file():
            sys.exit(f"{file} is missing")


def main():
    archive = Path(sys.argv[1]).resolve()
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        sys.exit("This is not the pinned archive")
    with tempfile.TemporaryDirectory(prefix="engine", ignore_cleanup_errors=True) as work:
        work = Path(work).resolve()
        with zipfile.ZipFile(archive) as file:
            file.extractall(work)
        sources, = work.iterdir()
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(work))
        for patch in sorted((ROOT / "patches").glob("*.patch"), key=lambda path: path.name):
            subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--no-index", patch], cwd=sources, env=env, check=True)
        compiler = players_compiler(sources, work) if os.name == "nt" else Path(shutil.which(os.environ.get("CXX", "clang++")) or sys.exit("No clang++"))
        env["PATH"] = str(compiler.parent) + os.pathsep + env["PATH"]
        fetch_libraries(sources, env)
        if os.name == "nt":  # where the test programs find SDL2.dll
            env["PATH"] = str(sources / "third_party/sdl2/bin") + os.pathsep + env["PATH"]
        flags = "-ffp-contract=off" + (" -mavx2" if platform.machine().lower() in ("x86_64", "amd64") else "")
        build, game = work / "build", work / "game"
        game.mkdir()  # the engine offers the tests of the window only beside a translated game. They do not link it, so a file without code is enough
        (game / "no_game.cpp").write_text("// no game\n", encoding="utf-8")
        subprocess.run(["cmake", "-S", sources, "-B", build, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_CXX_COMPILER={compiler.as_posix()}",
                        f"-DCMAKE_CXX_FLAGS={flags}", f"-DPS2_GENERATED={game.as_posix()}"], env=env, check=True)
        subprocess.run(["cmake", "--build", build, "-j", os.environ.get("JOBS", "4"), "--target", *dict.fromkeys(name for name, *_ in TESTS),
                        "--", "-k", "0"], env=env, check=True)
        bad = []
        env.update(PS2_GS="soft", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")  # no test here needs a graphics card or a screen, and GitHub's machines have none
        for name, *words in TESTS:
            program, begin = build / (name + (".exe" if os.name == "nt" else "")), time.monotonic()
            extra = dict(word.split("=", 1) for word in words if "=" in word)
            code = subprocess.run([program, *(word for word in words if "=" not in word)], cwd=work, env=dict(env, **extra), stdin=subprocess.DEVNULL,
                                  timeout=900, check=False).returncode
            print(f"{sys.platform}: {name} {' '.join(words)}: exit {code} after {time.monotonic() - begin:.1f} s", flush=True)
            if code:
                bad.append(" ".join((name, *words)))
        if bad:
            sys.exit("Failed: " + ", ".join(bad))


if __name__ == "__main__":
    main()
