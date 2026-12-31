"""Does a waiting thread ever sleep on although there is work for it? Builds the queue of the patched sources with its own stress test and runs it.
Then, on Linux and macOS: do the compilers of the live translation end with the game, however it ends?

usage: check_queue_wakes.py BACKEND_ZIP

For Linux, Windows and macOS, without a disc. The compiler is that of CXX, else clang++ or g++. The test itself is tests/gs_queue_stress.cpp of the
backend, as patches/*-queue-stress-stopped-thread.patch leaves it. On a Mac it runs a second time with PS2_QUEUE_SLEEP=1, the way without wake-ups."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = "4548f2b3354bb7cd10a42e93b1769ac4d21f69a1f22037f41a8b12a3c146dc4e"
FLAGS = {"win32": ["-static", "-lsynchronization"], "darwin": []}.get(sys.platform, ["-pthread"])


def main():
    archive = Path(sys.argv[1]).resolve()
    if hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE:
        sys.exit("This is not the pinned archive")
    compiler = os.environ.get("CXX") or next(filter(shutil.which, ("g++", "clang++") if os.name == "nt" else ("clang++", "g++")), None)
    if not compiler:
        sys.exit("No C++ compiler")
    with tempfile.TemporaryDirectory(prefix="wakes", ignore_cleanup_errors=True) as work:
        work = Path(work).resolve()
        with zipfile.ZipFile(archive) as file:
            file.extractall(work)
        sources, = work.iterdir()
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(work))
        for patch in sorted((ROOT / "patches").glob("*.patch"), key=lambda path: path.name):
            subprocess.run(["git", "-c", "core.autocrlf=false", "apply", "--no-index", patch], cwd=sources, env=env, check=True)
        test = work / "queue-stress.exe"
        subprocess.run([compiler, "-std=c++20", "-O2", "-Iruntime/include", "-Iruntime/src", "tests/gs_queue_stress.cpp", "runtime/src/gs/queue.cpp", "-o", test, *FLAGS], cwd=sources, check=True)
        for name, more in (("as in the game", {}), *([("without wake-ups", {"PS2_QUEUE_SLEEP": "1"})] if sys.platform == "darwin" else [])):
            begin = time.monotonic()
            done = subprocess.run([test], cwd=work, env={**os.environ, **more}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=600, check=False)
            print(f"{sys.platform}, {compiler}, {name}: rc {done.returncode}, {time.monotonic() - begin:.0f} s\n{done.stdout}", flush=True)
            counted = re.findall(r"(\d+) lost wake-ups", done.stdout)
            if done.returncode or any(int(n) for n in counted):
                sys.exit("The queue lost a wake-up or a message")
            if not more and not counted:
                sys.exit("The test did not count any wake-ups, so it shows nothing about them")
        if os.name != "nt":  # Windows ends them itself, they belong to the job of the game
            test = work / "exit-compilers"
            subprocess.run([compiler, "-std=c++20", "-Iruntime/include", "-Iruntime/src", "tests/exit_compilers.cpp", "runtime/src/live_build.cpp", "-o", test, *FLAGS], cwd=sources, check=True)
            subprocess.run([test], cwd=work, timeout=120, check=True)


if __name__ == "__main__":
    main()
