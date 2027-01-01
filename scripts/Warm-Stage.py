"""Prepare local EE, VU0 and VU1 caches from the player's RRE disc."""

import argparse
import contextlib
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


# Next to this file in every package.
VECTORS = Path(__file__).with_name("Vector-Programs.py")
QUIET = 5  # seconds between two lines of progress
# Seconds without any sign of life after which a step is given up. How long a step takes in all never counts: a slow computer needs hours for what a fast
# one does in minutes, and would lose the same work at every attempt.
STILL = 3600


class News:
    """Lines for a launcher while a program works unseen for minutes: without a sign of life that looks like a hang."""

    def __init__(self, wanted):
        self.wanted, self.last, self.said = wanted, 0.0, ""

    def say(self, part, text, now=True):
        if self.wanted and text != self.said and (now or time.monotonic() - self.last >= QUIET):
            self.last, self.said = time.monotonic(), text
            print(f"progress {part:.2f} {text}", flush=True)


def picture_reached(folder):
    """How far the unseen game is: the number of the last picture it wrote. The ones before it are deleted."""
    done = sorted((int(re.sub(r"\D", "", file.stem)), file) for file in folder.glob("*.ppm"))
    for _, file in done[:-1]:  # the last one can still be open
        try:
            file.unlink()
        except OSError:
            pass
    return done[-1][0] if done else 0


def programs_made(vu, text, known):
    """Vector programs finished so far: those of the finished libraries, which the log names, and those in the files compiled for the next one.
    known keeps what was counted: each file is opened once only, because Windows cannot delete a file that somebody reads."""
    made = sum(int(n) for n in re.findall(r"(\d+) new vector programs compiled in ", text))
    for file in vu.glob("work-*/src/vu1_*.o"):
        try:
            if file not in known:
                known[file] = file.with_suffix(".cpp").read_text(errors="replace").count("(Vu0Regs &r, std::uint8_t *mem) {\n")
            made += known[file]
        except OSError:  # the library is finished and its folder just goes away
            pass
    return made


def size_of(*folders):
    """How many files there are and how large they are: it changes as long as compilers write."""
    count = size = 0
    for folder in folders:
        for file in folder.rglob("*"):
            try:
                size += file.stat().st_size
                count += 1
            except OSError:  # just renamed or deleted
                pass
    return count, size


def finished(folder, suffix):
    """Complete libraries: the game gives them this name when the linker is done, so a stop at any moment leaves no half one."""
    return [file for file in sorted(folder.glob(f"????????-*{suffix}")) if file.stat().st_size]


def add_copies(files, folder):
    """Copies what the folder does not hold yet. A copy that is broken off has another name."""
    folder.mkdir(exist_ok=True)
    for file in files:
        target = folder / file.name
        if not target.is_file() or not target.stat().st_size:
            part = folder / f"copy-{file.name}.part"
            shutil.copyfile(file, part)
            shutil.copymode(file, part)
            part.replace(target)


class Signs:
    """What has been seen of a step so far. A game that hangs can write the same lines for ever, with other numbers in them, and a compiler that fails can
    begin again and again: only what was never there before is a sign of life."""
    MOST = 1 << 20  # bytes of the log that are read at a time

    def __init__(self, log):
        self.log, self.at, self.rest, self.states, self.lines = log, 0, b"", set(), set()

    def new(self, look):
        try:
            state = look()
        except OSError:  # a compiler's folder went away while look() was in it
            state = None
        found = state not in self.states
        self.states.add(state)
        with self.log.open("rb") as file:
            size = file.seek(0, os.SEEK_END)
            if size - self.at > self.MOST:
                self.at, self.rest = size - self.MOST, b""
            file.seek(self.at)
            text = file.read(self.MOST)
        self.at += len(text)
        *lines, self.rest = (self.rest + text).split(b"\n")
        self.rest = self.rest[-4096:]
        for line in lines:
            words = re.sub(rb"\w*\d\w*", b"#", line)  # without numbers, addresses and the names that hold them
            found |= words not in self.lines
            self.lines.add(words)
        return found


def wait_and_look(process, still, look, log):
    """look() says what there is to see: pictures, programs, files. Gives up after so many seconds without any new sign of life."""
    signs, since = Signs(log), time.monotonic()
    while True:
        try:
            return process.wait(timeout=min(1, still))
        except subprocess.TimeoutExpired:
            if signs.new(look):
                since = time.monotonic()
            elif time.monotonic() - since >= still:
                raise


def run_bounded(command, work, env, log, still=STILL, look=lambda: None):
    windows = os.name == "nt"
    with log.open("wb") as output, subprocess.Popen(
        command, cwd=work, env=env, stdin=subprocess.DEVNULL, stdout=output,
        stderr=subprocess.STDOUT, start_new_session=not windows,
        creationflags=subprocess.CREATE_NO_WINDOW if windows else 0,
    ) as process:
        try:
            status = wait_and_look(process, still, look, log)
        except subprocess.TimeoutExpired:
            if windows:
                subprocess.run(
                    [str(Path(os.environ["SystemRoot"]) / "System32" / "taskkill.exe"),
                     "/PID", str(process.pid), "/T", "/F"],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW, check=False,
                )
                if process.poll() is None:
                    process.kill()
            else:
                # Ninja gives each compiler a process group of its own, so ending one group is not enough.
                runpy.run_path(str(Path(__file__).with_name("Together.py")))["end"](process.pid)
                process.kill()
            raise
        if status:
            raise subprocess.CalledProcessError(status, command[0])


# A disposable Racing Life session reaches the Motegi grid without a memory card.
# Other revisions still build and run with the live compiler.
SETUP_INPUT = {
    ("SLUS-20721", "1.00"): (6600, "--ntsc", (
        "520:start:12", "930:cross:12", "1550:start:12", "2100:cross:12",
        "2550:cross:12", "2900:start:12", "3200:cross:12", "3500:cross:12",
        "3710:cross:12", "3990:start:12", "4220:cross:12",
        # Free Practice can be highlighted even when disabled. Move past it.
        "4550:down:8", "4610:down:8", "4670:down:8", "4730:down:8",
        "4790:down:8", "4850:down:8", "4910:cross:12", "5270:cross:12",
        "5700:cross:12", "6000:cross:550",
    )),
}


def boot_program(runner):
    """The boot program that the build took from the player's disc; None if it is not where it should be."""
    build = runner.parent
    folder = build.parent.parent / "games" / build.name.removeprefix("native-") / "disc"
    if folder.is_dir():
        for file in sorted(folder.iterdir()):
            if re.fullmatch(r"[A-Z]{4}_\d{3}\.\d{2}", file.name.upper()):
                return file.read_bytes()
    return None


def write_programs(runner, work):
    """Write the vector programs of the boot program into work/programs (VU1) and work/vu0. How many of the first there are; 0 if it cannot be read:
    the game then compiles them while it runs, as it always did."""
    (work / "programs").mkdir()
    try:
        program = boot_program(runner)
        if program is None:
            return 0
        vectors = runpy.run_path(str(VECTORS))
        vectors["write"](program, 0, work / "vu0")
        return vectors["write"](program, 1, work / "programs")
    except (OSError, ValueError, IndexError) as error:
        print(f"The vector programs could not be read from the boot program. {error}", file=sys.stderr)
        return 0


def compile_programs(command, work, env, cache, news):
    """Compile the programs of work/programs that the cache does not hold yet, whatever scene needs them. The game itself shows only two pictures.
    What is finished stays, also if this is stopped."""
    jobs = min(4, os.cpu_count() or 1)
    log = cache / "easy-setup-programs.log"
    (cache / "vu").mkdir(exist_ok=True)
    env = {**env, "PS2_VU_PREPARE": str(work / "programs"), "PS2_VU_LIVE": str(cache / "vu"), "PS2_VU_LIVE_PRIORITY": "normal",
           "PS2_VU_LIVE_JOBS": str(jobs), "PS2_VU_LIVE_CHUNK": str(16 * jobs)}
    env.pop("PS2_VU0_RECORD", None)
    known, shown = {}, 0

    def look():
        nonlocal shown
        text = log.read_text(encoding="utf-8", errors="replace")
        asked = re.search(r"(\d+) vector programs to prepare from .*, (\d+) known already", text)
        if asked:
            total = max(int(asked[1]), 1)
            ready = re.search(r"loaded (\d+) compiled vector programs", text)  # those of the opening
            made = programs_made(cache / "vu", text, known) + (int(ready[1]) if ready else 0)
            shown = max(shown, min(made, total))  # a library is uncounted for a moment
            if shown:
                news.say(0.94 + 0.04 * shown / total, f"Preparing the graphics programs of all scenes, {shown} of {total}", now=False)
        return shown, size_of(cache / "vu")

    news.say(0.94, "Preparing the graphics programs of all scenes")
    try:
        run_bounded([*command, "--frames", "2"], work, env, log, look=look)
    except subprocess.TimeoutExpired:
        print("The preparation of the graphics programs stood still for an hour, so it was ended. The game compiles the others while you play.", flush=True)
        return
    except subprocess.CalledProcessError:
        # The game ends like this when programs are left over. What is finished counts all the same.
        if "did not finish compiling" not in log.read_text(encoding="utf-8", errors="replace"):
            raise
    text = log.read_text(encoding="utf-8", errors="replace")
    if "stopped after 2 frames" not in text or "vector programs to prepare" not in text:
        raise OSError("The preparation of the graphics programs did not finish.")
    if "building failed" in text or "did not finish compiling" in text:
        print("Some graphics programs could not be prepared. The game compiles them while you play.", flush=True)


def compile_vu0(runner, work, env, cache, news):
    """Compile the VU0 entries of the boot program and those recorded during this isolated setup run."""
    recordings = work / "vu0"
    if not any(recordings.glob("*.bin")):
        return
    build = runner.parent
    backend = build.parent.parent
    if not build.name.startswith("native-") or build.parent.name != "build":
        raise OSError("Unrecognized native build directory")
    generated = backend / "generated" / build.name[len("native-"):]
    tool = backend / "build" / "tools" / ("vurecomp.exe" if os.name == "nt" else "vurecomp")
    if not generated.is_dir() or not tool.is_file():
        raise OSError("Missing local vector compiler or generated sources")
    run_bounded([str(tool), "-", str(generated), "--vu0-dir", str(recordings)],
                work, env, cache / "vu0-translate.log")
    if not (generated / "vu1_table.cpp").is_file():
        raise OSError("Missing generated vector table")
    if "key mismatch" in (cache / "vu0-translate.log").read_text(encoding="utf-8", errors="replace"):
        print("Some physics programs could not be prepared. The game interprets them.", flush=True)

    def look():
        steps = re.findall(r"^\[(\d+)/(\d+)\] ", (cache / "vu0-build.log").read_text(encoding="utf-8", errors="replace"), re.M)
        if steps:
            news.say(0.99, "Preparing the physics programs, step {} of {}".format(*steps[-1]), now=False)
        return steps[-1] if steps else None  # the lines of the log differ in numbers only

    news.say(0.99, "Preparing the physics programs")
    # Reconfigure the source glob and relink this slot only. Keep the existing
    # runner usable if compilation or linking fails.
    backup = build / (runner.name + ".before-vu0")
    shutil.copy2(runner, backup)
    try:
        run_bounded(["cmake", "--build", str(build), "--target", "ps2run", "--parallel", "3"],
                    work, env, cache / "vu0-build.log", look=look)
        if not runner.is_file() or not runner.stat().st_size:
            raise OSError("Missing runner after VU0 build")
    except BaseException:
        backup.replace(runner)
        raise
    backup.unlink()


def runner_stamp(runner):
    info = runner.stat()
    return f"runner {info.st_size} {info.st_mtime_ns}"


def warm(args):
    route = SETUP_INPUT.get((args.serial, args.version))
    if not route and boot_program(args.runner) is None:
        return
    cache = args.cache
    marker = cache / f".easy-setup-opening-v3-{args.version}"
    if marker.is_file():
        try:
            files = marker.read_text(encoding="ascii").splitlines()
        except UnicodeError:
            files = []
        same_build = bool(files) and files.pop(0) == runner_stamp(args.runner)
        types = {file.partition("/")[0] for file in files}
        if same_build and "vu" in types and all(
            re.fullmatch(r"(ee|vu)/[0-9a-f]{8}-[A-Za-z0-9_.-]+", file)
            and (cache / file).is_file()
            and (file.endswith(".mark") or (cache / file).stat().st_size > 0) for file in files
        ):
            return
        marker.unlink(missing_ok=True)

    # One attempt that failed or was cut off must not hold up every start of the game. Only a setup or another runner tries again.
    attempt, tried = runner_stamp(args.runner), cache / ".opening-tried"
    if not args.progress and tried.is_file() and tried.read_text(encoding="ascii", errors="replace") == attempt:
        print("The opening was not prepared completely last time. The game compiles the rest while you play. --prepare tries it again.", flush=True)
        return
    news = News(args.progress)
    news.say(0.90, "Preparing opening code caches")
    cache.mkdir(parents=True, exist_ok=True)
    tried.write_text(attempt, encoding="ascii")
    log = cache / "easy-setup-warmup.log"
    with tempfile.TemporaryDirectory(prefix="warmup-", dir=cache) as directory:
        work = Path(directory)
        env = {name: value for name, value in os.environ.items()
               if not name.upper().startswith(("PS2_", "SDL_"))}
        if os.environ.get("PS2_GPU_BACKEND"):
            env["PS2_GPU_BACKEND"] = os.environ["PS2_GPU_BACKEND"]
        (work / "vu0").mkdir()
        env.update(
            PS2_VU0_RECORD=str(work / "vu0"),
            PS2_EE_LIVE=str(work / "ee"), PS2_VU_LIVE=str(work / "vu"),
            PS2_EE_CXX=str(args.compiler), PS2_VU_CXX=str(args.compiler),
            PS2_EE_LIVE_BG="0", PS2_EE_LIVE_QUICK="off",
            PS2_EE_LIVE_REPEATED_INTERPRET="1",
            PS2_VU_LIVE_DRAIN="1",
            # The pinned threaded headless runner calls std::_Exit before the
            # VU drain. Use its normal return path during setup so the worker
            # releases its log and finishes linking before temporary cleanup.
            PS2_LANGUAGE="1", PS2_THREADS="0", TEMP=directory, TMP=directory, TMPDIR=directory,
        )

        suffix = ".dll" if os.name == "nt" else ".so"
        programs = write_programs(args.runner, work)
        base = [str(args.runner), "--disc", str(args.disc), "--game-dir", directory,
                "--no-record", "--memcard", str(work / "temporary.ps2")]
        libraries, output, failed = {}, "", None
        if route:
            # Navigate with an empty profile in a disposable guest. All game data comes from the DVD.
            limit, mode, presses = route
            pictures = work / "pictures"  # small ones that only tell how far it is
            pictures.mkdir()
            command = [*base, mode, "--frames", str(limit), "--frames-dir", str(pictures), "--frame-every", "100"]
            for press in presses:
                command.extend(("--press", press))
            if (cache / "vu").is_dir():  # from a setup that was stopped; the game leaves out those of another version
                with contextlib.suppress(OSError):  # then they are only compiled once more
                    add_copies(finished(cache / "vu", suffix), work / "vu")

            def look():
                picture = picture_reached(pictures)
                with contextlib.suppress(OSError):  # a setup that is closed now goes on with them next time
                    add_copies(finished(work / "vu", suffix), cache / "vu")
                if picture:
                    news.say(0.90 + 0.04 * picture / limit, f"Playing the opening unseen, picture {picture} of {limit}", now=False)
                return picture, size_of(work / "vu", work / "ee")

            try:
                run_bounded(command, work, env, log, look=look)
                libraries = {kind: sorted((work / kind).glob(f"????????-*{suffix}")) for kind in ("ee", "vu")}
                output = log.read_text(encoding="utf-8", errors="replace")
                if (not libraries["vu"] or any(not item.stat().st_size for batch in libraries.values() for item in batch)
                        or f"stopped after {limit} frames" not in output):
                    raise OSError("The setup run did not produce a complete VU cache.")
            except (OSError, subprocess.SubprocessError) as error:
                # The programs of the boot program do not need the opening. Without them nothing is left to prepare.
                if not programs:
                    raise
                libraries, output = {kind: finished(work / kind, suffix) for kind in ("ee", "vu")}, ""
                if isinstance(error, subprocess.TimeoutExpired):  # another start would only wait as long again
                    print("The opening stood still for an hour, so it was ended. What it has prepared is kept, and the game compiles the rest while you play.", flush=True)
                else:
                    failed = error

        written = []
        for kind, generated in libraries.items():
            destination = cache / kind
            destination.mkdir(exist_ok=True)
            # EE whole-window markers prevent another whole-window build for the same overlay.
            if kind == "ee" and output:
                generated += sorted((work / kind).glob("????????-whole-*.mark"))
            for file in generated:
                target = destination / file.name
                if not target.is_file() or target.stat().st_size == 0:
                    file.replace(target)
                written.append(target.relative_to(cache).as_posix())
        if programs:
            compile_programs(base, work, env, cache, news)
            files = (item.relative_to(cache).as_posix() for item in sorted((cache / "vu").glob(f"????????-*{suffix}")) if item.stat().st_size)
            written.extend(file for file in files if file not in written)
            output += (cache / "easy-setup-programs.log").read_text(encoding="utf-8", errors="replace")
        # A rebuilt cache or another player profile can share a compiled runner.
        # Only unknown entries are recorded, so replacing its table would lose
        # all previously compiled programs.
        if not re.search(r"compiled in: \d+ VU1 programs, [1-9]\d* VU0 programs", output):
            compile_vu0(args.runner, work, env, cache, news)
        if failed:
            raise failed
        written.insert(0, runner_stamp(args.runner))
        complete = work / marker.name
        complete.write_text("\n".join(written) + "\n", encoding="ascii")
        complete.replace(marker)
        tried.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ("disc", "runner", "compiler", "cache"):
        parser.add_argument("--" + path, required=True, type=lambda value: Path(value).resolve())
    parser.add_argument("--serial", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--progress", action="store_true")
    try:
        warm(parser.parse_args())
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        print(f"RRE warm-up did not finish. Live compilation remains available. {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
