"""Windows only: which paths does the build script give to Windows programs, in a folder with square brackets in its path?

Git's shell turns /c/folder into C:/folder for them by itself, but not when the path has brackets in it. The real port.sh runs here in Git's shell, with
small stand-ins for CMake, Ninja, the compiler, the translator, Python and the programs of BusyBox that write down what they are given. Nothing is compiled or downloaded.
Needs Git for Windows and the pinned archive as a ZIP in RECOMP_BACKEND_ARCHIVE."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from check_marked_setup import make_disc

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = os.environ.get("RECOMP_BACKEND_ARCHIVE")
GIT = shutil.which("git") if os.name == "nt" else None
STAND = r"""using System; using System.Diagnostics; using System.IO; using System.Text;
static class Stand {
    static int Main(string[] args) {
        string self = System.Reflection.Assembly.GetExecutingAssembly().Location, name = Path.GetFileNameWithoutExtension(self);
        File.AppendAllText(Environment.GetEnvironmentVariable("STAND_LOG"), name + "\t" + String.Join("\t", args) + "\n", new UTF8Encoding(false));
        if (name.StartsWith("python")) {
            var line = new StringBuilder();
            foreach (string arg in args) line.Append('"').Append(arg.Replace("\"", "\\\"")).Append("\" ");
            using (var real = Process.Start(new ProcessStartInfo(Environment.GetEnvironmentVariable("STAND_PYTHON"), line.ToString()) { UseShellExecute = false })) {
                real.WaitForExit();
                return real.ExitCode;
            }
        }
        string last = args.Length > 0 ? args[args.Length - 1] : "";
        if (name == "stat") {  // -c "%s %Y" file
            if (!File.Exists(last)) return 1;
            Console.Write(new FileInfo(last).Length + " 1\n");
        }
        if (name == "ln") {
            if (args.Length < 2 || !File.Exists(args[args.Length - 2])) return 1;
            File.Copy(args[args.Length - 2], last, true);
        }
        for (int i = 0; i + 1 < args.Length; i++) {
            if (name == "cmake" && args[i] == "-B") { Directory.CreateDirectory(args[i + 1]); File.WriteAllText(Path.Combine(args[i + 1], "build.ninja"), ""); }
            if (name != "ninja" || args[i] != "-C") continue;
            foreach (string made in args) {
                if (made == "ps2runtime") File.WriteAllText(Path.Combine(args[i + 1], "libps2runtime.a"), "");
                if (made == "eerecomp" || made == "vurecomp" || made == "ps2run") File.Copy(self, Path.Combine(args[i + 1], made + ".exe"), true);
            }
        }
        return 0;
    }
}
"""


@unittest.skipUnless(ARCHIVE and GIT, "needs Windows, Git and the pinned archive")
class WindowsPaths(unittest.TestCase):
    def test_every_program_gets_paths_that_windows_knows(self):
        with tempfile.TemporaryDirectory(prefix="paths-", ignore_cleanup_errors=True) as temp:
            top = Path(temp).resolve() / "New place [2] \u0141 \u0418"
            stands = top / "portable"
            stands.mkdir(parents=True)
            (top / "stand.cs").write_text(STAND, encoding="utf-8")
            compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
            subprocess.run([compiler, "/nologo", f"/out:{stands / 'cmake.exe'}", top / "stand.cs"], check=True)
            for name in ("ninja", "clang++", "python", "python3", "stat", "ln"):
                shutil.copy(stands / "cmake.exe", stands / f"{name}.exe")
            with zipfile.ZipFile(ARCHIVE) as source:
                source.extractall(top)
            backend = next(top.glob("ps2-native-recomp-*")).rename(top / "backend")
            env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(top)}
            for patch in sorted((ROOT / "patches").glob("*.patch"), key=lambda path: path.name):
                subprocess.run([GIT, "-c", "core.autocrlf=false", "apply", "--no-index", patch], cwd=backend, env=env, check=True, stderr=subprocess.DEVNULL)
            for name in ("wgpu-native/lib/libwgpu_native.a", "sdl2/lib/libSDL2.dll.a", "dxc/dxcompiler.dll"):
                file = backend / "third_party" / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.touch()
            make_disc(top / "my disc [1].iso")
            place = Path(subprocess.run([GIT, "--exec-path"], stdout=subprocess.PIPE, text=True, check=True).stdout.strip())
            shell = next(folder / "usr/bin" for folder in place.parents if (folder / "usr/bin/bash.exe").is_file())
            log = top / "log.txt"
            env = {name: value for name, value in env.items() if name.upper() not in ("CXX", "CC", "CXXFLAGS", "PATH") and not name.upper().startswith("PS2_")}
            env.update(PATH=os.pathsep.join(map(str, (stands, shell, Path(os.environ["SystemRoot"]) / "System32"))), MSYSTEM="MINGW64", PS2_JOBS="2",
                       STAND_LOG=str(log), STAND_PYTHON=sys.executable)
            run = subprocess.run([shell / "bash.exe", "scripts/port.sh", "made-up", (top / "my disc [1].iso").as_posix(), "--native-only", "--no-explore"], cwd=backend, env=env,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace", timeout=300, check=False)
            calls = [line.split("\t") for line in log.read_text(encoding="utf-8").splitlines()]
        wrong = sorted({f"{call[0]}: {arg}" for call in calls for arg in call[1:] if re.search(r"(^|[=;])/", arg)})
        self.assertEqual(wrong, [], run.stdout[-3000:])
        self.assertEqual(run.returncode, 0, run.stdout[-3000:])
        self.assertLessEqual({"clang++", "cmake", "ninja", "eerecomp", "stat"}, {call[0] for call in calls})
        self.assertTrue(any(call[0].startswith("python") for call in calls))
        for_cmake = [arg for call in calls if call[0] == "cmake" for arg in call[1:] if arg.startswith("-DCMAKE_CXX_COMPILER=")]
        self.assertEqual(len(for_cmake), 3)  # the translator, the runtime and the game
        for arg in for_cmake:
            self.assertRegex(arg, r"^-DCMAKE_CXX_COMPILER=[A-Za-z]:/.*\[2\] \u0141 \u0418/portable/clang\+\+\.exe$")


if __name__ == "__main__":
    unittest.main()
