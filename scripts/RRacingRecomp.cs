using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading.Tasks;

[assembly: AssemblyTitle("R: Racing Evolution Recomp")]
[assembly: AssemblyDescription("Portable launcher for R: Racing Evolution Recomp")]
[assembly: AssemblyCompany("PipeKnight")]
[assembly: AssemblyProduct("R: Racing Evolution Recomp")]
[assembly: AssemblyVersion(RRacingRecomp.Version + ".0")]
[assembly: AssemblyFileVersion(RRacingRecomp.Version + ".0")]
[assembly: AssemblyInformationalVersion(RRacingRecomp.Version)]

internal static class RRacingRecomp
{
    internal const string Version = "1.0.4";
    internal const string RunnerRevision = "setup-30";
    private const string Backend = "ps2-native-recomp-157e1781de61c1b338986a8f6350024838c048f1.zip";
    private const string Help =
        "R: Racing Evolution Recomp\n\n" +
        "RRacingRecomp.exe [--disc PATH] [--data-dir PATH] [--setup-dir PATH]\n" +
        "              [--where | --move [PATH]]\n" +
        "              [--prepare | --inspect-disc | --direct]\n" +
        "              [--frame-limit N] [--headless] [--no-save]\n\n" +
        "--where lists where the game's files are. --move moves them to another folder; without PATH a window asks for it.\n" +
        "Choose a retail PlayStation 2 ISO. The launcher builds the runner locally.\n" +
        "Use --version to print the launcher version.\n\n" +
        "Settings are saved in keys.ini in the data folder, where the F1 menu keeps them too.\n" +
        "On the command line they count for this start only:\n";

    [DllImport("kernel32.dll")]
    private static extern uint GetConsoleProcessList(uint[] list, uint size);

    [DllImport("kernel32.dll")]
    private static extern bool FreeConsole();

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern IntPtr CreateJobObject(IntPtr security, string name);

    [DllImport("kernel32.dll")]
    private static extern bool SetInformationJobObject(IntPtr job, int kind, byte[] limits, uint size);

    [DllImport("kernel32.dll")]
    private static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);

    // Whoever ends this program, for example in the Task Manager, ends only this one process. Windows then ends the setup or the
    // game with it, because nobody else holds the job. From my port of the first WRC (1c14f6d).
    private static IntPtr together;

    private static bool EndTogether(bool wanted)
    {
        var limits = new byte[144];  // JOBOBJECT_EXTENDED_LIMIT_INFORMATION of a 64-bit program
        if (wanted) limits[17] = 0x20;  // LimitFlags at 16: JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, 0x2000
        return SetInformationJobObject(together, 9, limits, (uint)limits.Length);
    }

    private static void TieTogether()
    {
        together = CreateJobObject(IntPtr.Zero, null);
        if (together == IntPtr.Zero || !EndTogether(true) || !AssignProcessToJobObject(together, Process.GetCurrentProcess().Handle))
            Console.Error.WriteLine("The parts of the setup are not tied together");
    }

    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length == 1 && args[0] == "--version")
        {
            Console.WriteLine("R: Racing Evolution Recomp " + Version);
            return 0;
        }
        if (args.Length == 1 && args[0] == "--help")
        {
            Console.WriteLine(Help + Option.Usage());
            return 0;
        }
        try { return Run(args); }
        catch (ArgumentException error) { Console.Error.WriteLine(error.Message); return 2; }
        catch (IOException error) { Console.Error.WriteLine(error.Message); return 3; }
        catch (UnauthorizedAccessException error) { Console.Error.WriteLine(error.Message); return 3; }
        catch (Win32Exception error) { Console.Error.WriteLine(error.Message); return 3; }
    }

    private static int Run(string[] args)
    {
        string disc = null;
        string data = Environment.GetEnvironmentVariable("RECOMPLAUNCHER_DATA");
        string setup = null;
        string mode = "Play";
        bool direct = false;
        bool headless = false;
        bool where = false, move = false;
        string target = null;
        var options = new List<string>();
        var given = new Dictionary<string, string>();
        for (int i = 0; i < args.Length; i++)
        {
            switch (args[i])
            {
                case "--disc": disc = Value(args, ref i); break;
                case "--data-dir": data = Value(args, ref i); break;
                case "--setup-dir": setup = Value(args, ref i); break;
                case "--prepare": mode = "Prepare"; break;
                case "--inspect-disc": mode = "Inspect"; break;
                case "--direct": direct = true; break;
                case "--where": where = true; break;
                case "--move":
                    move = true;
                    if (i + 1 < args.Length && !args[i + 1].StartsWith("--", StringComparison.Ordinal)) target = Value(args, ref i);
                    break;
                case "--no-save": options.Add("-NoSave"); break;
                case "--headless": headless = true; options.Add("-Headless"); break;
                case "--frame-limit": AddOption(options, "-FrameLimit", Value(args, ref i)); break;
                default:
                    if (Option.Take(args, ref i, given)) break;
                    if (args[i].StartsWith("-", StringComparison.Ordinal) || disc != null)
                        throw new ArgumentException("Unknown argument " + args[i]);
                    disc = args[i];
                    break;
            }
        }

        // A launcher starts the finished game: no empty console window of our own beside it. One that somebody else
        // uses, such as a terminal, stays. (Taken from our Wangan Midnight launcher.)
        bool quiet = direct && GetConsoleProcessList(new uint[2], 2) < 2;
        if (quiet) FreeConsole();

        // RecompLauncher, or whoever else names the folder, decides; then nothing here changes it.
        bool interactive = disc == null && !direct && mode == "Play" && !where && !move;
        FolderLine files = null;
        if (String.IsNullOrEmpty(data))
        {
            files = new FolderLine(interactive);
            data = files.Data;
        }
        else if (move) throw new ArgumentException("--move does not go with --data-dir.");
        data = Path.GetFullPath(data);
        setup = String.IsNullOrEmpty(setup) ? null : Path.GetFullPath(setup);
        if (where)
        {
            FolderLine.Where(data, setup ?? Path.Combine(data, "cache", "setup"), files == null || files.Used);
            return 0;
        }
        if (move)
        {
            files.Move(target);
            return 0;
        }
        bool portable = !direct && mode == "Play" && !headless &&
            Environment.GetEnvironmentVariable("RECOMPLAUNCHER") != "1";
        var window = new StartWindow(data, setup, given, interactive ? files : null);
        if (portable) window.FirstChoices();
        if (interactive)
        {
            disc = window.SelectDisc(window.LastDisc(), "R: Racing Evolution", "PS2 DVD images (*.iso)|*.iso", portable && args.Length == 0);
            if (disc == null) return 0;
            data = window.Data;  // the player may have changed it in the window
        }
        setup = window.Setup;
        if (files != null && mode != "Inspect") Console.WriteLine("The game's files are in " + data);
        if (disc == null || !File.Exists(disc) || !String.Equals(Path.GetExtension(disc), ".iso", StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Choose a readable retail PS2 DVD ISO.");
        if (direct && mode != "Play") throw new ArgumentException("--direct is a play option.");

        if (given.Count > 0)
        {
            var pairs = new List<string>();
            foreach (var pair in given) pairs.Add(pair.Key + "=" + pair.Value);
            AddOption(options, "-Options", String.Join(";", pairs.ToArray()));
        }
        TieTogether();
        string support = InstallSupport(data);
        if (direct)
        {
            ToolIntegrity.Verify(Path.Combine(setup, "portable"));
            string python = Path.Combine(setup, "portable", "python", "python.exe");
            if (!File.Exists(python)) throw new IOException("Run --prepare with this disc before using --direct.");
            var prepared = new List<string> {
                "-B", "-I", Path.Combine(support, "scripts", "Run-PreparedWindows.py"),
                "-Disc", Path.GetFullPath(disc), "-DataDirectory", data, "-SetupDirectory", setup
            };
            prepared.AddRange(options);
            return RunProcess(python, prepared, data, quiet);
        }

        var command = new List<string> {
            "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "RemoteSigned", "-File", Path.Combine(support, "scripts", "Run-Windows.ps1"),
            "-LauncherAssembly", typeof(RRacingRecomp).Assembly.Location,
            "-Disc", Path.GetFullPath(disc), "-Mode", mode, "-DataDirectory", data, "-SetupDirectory", setup,
            "-BackendArchive", Path.Combine(support, "sources", Backend)
        };
        command.AddRange(options);
        if (mode != "Inspect") File.WriteAllText(window.DiscFile, Path.GetFullPath(disc), Encoding.UTF8);
        string powershell = Path.Combine(Environment.SystemDirectory, "WindowsPowerShell", "v1.0", "powershell.exe");
        return RunProcess(powershell, command, data) == 0 ? 0 : 3;
    }

    private static int RunProcess(string program, List<string> command, string data, bool quiet = false)
    {
        var start = new ProcessStartInfo(program) {
            UseShellExecute = false,
            Arguments = String.Join(" ", command.ConvertAll(Quote)),
            WorkingDirectory = data,
            CreateNoWindow = quiet, RedirectStandardOutput = quiet, RedirectStandardError = quiet
        };
        // Let Windows PowerShell construct its module path even when launched from PowerShell 7.
        start.EnvironmentVariables.Remove("PSModulePath");
        using (var process = Process.Start(start))
        {
            if (quiet)
            {
                // Without a console the messages have to be passed on to whoever started this program.
                var said = new[] {
                    process.StandardOutput.BaseStream.CopyToAsync(Console.OpenStandardOutput()),
                    process.StandardError.BaseStream.CopyToAsync(Console.OpenStandardError())
                };
                try { Task.WaitAll(said); } catch (AggregateException) { }
            }
            process.WaitForExit();
            // An editor that the player opened from the game with keys.ini belongs to the job too. It stays open.
            EndTogether(false);
            return process.ExitCode;
        }
    }

    private static string Value(string[] args, ref int index)
    {
        if (++index == args.Length || String.IsNullOrWhiteSpace(args[index]) || args[index].StartsWith("--", StringComparison.Ordinal))
            throw new ArgumentException("Missing value for " + args[index - 1]);
        return args[index];
    }

    private static void AddOption(List<string> args, string name, string value)
    {
        args.Add(name);
        args.Add(value);
    }

    internal static string InstallSupport(string data)
    {
        Assembly assembly = typeof(RRacingRecomp).Assembly;
        // Resolve short Windows names before comparing the root with full resource paths.
        string location = Path.GetFullPath(Path.Combine(data, "support",
            Version + "-" + assembly.ManifestModule.ModuleVersionId.ToString("N")));
        // A second launch can arrive while Windows is replacing a damaged file.
        using (var gate = new System.Threading.Mutex(false,
            @"Local\RecompSupport-" + assembly.ManifestModule.ModuleVersionId.ToString("N")))
        {
            try
            {
                if (!gate.WaitOne(TimeSpan.FromSeconds(30)))
                    throw new IOException("Timed out waiting for another launcher to finish setup.");
            }
            catch (System.Threading.AbandonedMutexException)
            {
                // The previous launcher exited. We own the mutex and must check every file.
            }
            try { RestoreSupport(assembly, location); }
            finally { gate.ReleaseMutex(); }
        }
        return location;
    }

    private static void RestoreSupport(Assembly assembly, string location)
    {
        foreach (string name in assembly.GetManifestResourceNames())
        {
            if (!name.StartsWith("support/", StringComparison.Ordinal)) continue;
            string file = Path.GetFullPath(Path.Combine(location, name.Substring("support/".Length)));
            if (!file.StartsWith(location + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase))
                throw new IOException("Invalid launcher resource path.");
            using (Stream source = assembly.GetManifestResourceStream(name))
            using (var contents = new MemoryStream())
            {
                if (source == null) throw new IOException("Missing launcher resource: " + name);
                source.CopyTo(contents);
                WriteSupportFile(file, contents.ToArray());
            }
        }
    }

    private static void WriteSupportFile(string file, byte[] contents)
    {
        if (MatchesSupportFile(file, contents)) return;

        Directory.CreateDirectory(Path.GetDirectoryName(file));
        string temporary = Path.Combine(Path.GetDirectoryName(file), Guid.NewGuid().ToString("N") + ".tmp");
        try
        {
            File.WriteAllBytes(temporary, contents);
            if (File.Exists(file))
                File.Replace(temporary, file, null, true);
            else
                File.Move(temporary, file);
        }
        catch (IOException)
        {
            // Another launch may have published the same complete file while this copy was being written.
            if (!MatchesSupportFile(file, contents)) throw;
        }
        finally
        {
            File.Delete(temporary);
        }
    }

    private static bool MatchesSupportFile(string file, byte[] contents)
    {
        try
        {
            using (var saved = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete))
            {
                if (saved.Length != contents.Length) return false;
                byte[] buffer = new byte[Math.Min(contents.Length, 65536)];
                int offset = 0;
                while (offset < contents.Length)
                {
                    int count = saved.Read(buffer, 0, Math.Min(buffer.Length, contents.Length - offset));
                    if (count == 0) return false;
                    for (int i = 0; i < count; ++i)
                        if (buffer[i] != contents[offset + i]) return false;
                    offset += count;
                }
                return true;
            }
        }
        catch (FileNotFoundException) { return false; }
        catch (DirectoryNotFoundException) { return false; }
    }

    private static string Quote(string value)
    {
        var result = new StringBuilder("\"");
        int slashes = 0;
        foreach (char character in value)
        {
            if (character == '\\') { slashes++; continue; }
            if (character == '"') result.Append('\\', slashes * 2 + 1);
            else result.Append('\\', slashes);
            result.Append(character);
            slashes = 0;
        }
        result.Append('\\', slashes * 2);
        return result.Append('"').ToString();
    }
}
