"""Builds the engine with all patches, without a game, and runs its own tests of what this game's patches change.

usage: check_engine_tests.py BACKEND_ZIP

For Linux, Windows and macOS, without a disc. It needs cmake, ninja and, outside Windows, clang++ (or the compiler in CXX). On Windows it fetches the
compiler that the setup gives to players: another one destroys the data of a finished program in another order, and a thread that still reads then crashes.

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

# The disc read beside the game, also with a thread that comes late as on a busy computer; the vector unit's reciprocal and divide.
TESTS = (("ps2discbesidetest",), ("ps2discbesidetest", "late"), ("ps2reciprocaltest",))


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
        flags = "-ffp-contract=off" + (" -mavx2" if platform.machine().lower() in ("x86_64", "amd64") else "")
        build = work / "build"
        subprocess.run(["cmake", "-S", sources, "-B", build, "-G", "Ninja", "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_CXX_COMPILER={compiler.as_posix()}",
                        f"-DCMAKE_CXX_FLAGS={flags}", "-DPS2_GENERATED="], env=env, check=True)
        subprocess.run(["cmake", "--build", build, "-j", os.environ.get("JOBS", "4"), "--target", *dict.fromkeys(name for name, *_ in TESTS)], env=env, check=True)
        bad = []
        for name, *words in TESTS:
            program, begin = build / (name + (".exe" if os.name == "nt" else "")), time.monotonic()
            code = subprocess.run([program, *words], cwd=work, env=env, stdin=subprocess.DEVNULL, timeout=900, check=False).returncode
            print(f"{sys.platform}: {name} {' '.join(words)}: exit {code} after {time.monotonic() - begin:.1f} s", flush=True)
            if code:
                bad.append(name)
        if bad:
            sys.exit("Failed: " + ", ".join(bad))


if __name__ == "__main__":
    main()
