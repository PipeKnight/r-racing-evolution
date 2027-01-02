using System;
using System.Drawing;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;

// The line of the start window that says where the game's files are, with a button to choose another folder. GameFolder.cs does the work.
// After FolderLine in my port of WRC: Rally Evolved (2e29f88, 33b0114).
internal sealed class FolderLine
{
    const string Name = "RRacingRecompData", Title = "R: Racing Evolution";
    // The setup checks its tools at up to 163 characters inside this folder, and Windows stops at 260. GameFolder.cs allows 110 characters.
    const int Longest = 90;
    const string Running = "The game or its setup is still running. Please close it first.";
    static readonly string[] Marks = { "disc.txt", "keys.ini", "display.txt", @"cache\setup",
        "rre-slus-20721.ps2", "rre-sles-52309.ps2", "rre-slps-25300.ps2", "rre-scaj-20048.ps2" };

    readonly GameFolder folder;
    bool chosen;
    Label shown;
    internal string Data;
    internal bool Used;  // an installation is there already, so another folder means moving it

    // interactive: the start window follows and shows the folder. Otherwise a new installation goes beside the program, as in every version before.
    internal FolderLine(bool interactive)
    {
        folder = new GameFolder(Title, Name, 2560L << 20, 768L << 20, Marks);
        folder.AfterMove = "The compiled game moves along. A setup that was not finished starts again at the next start.";
        string found = folder.Find(interactive);
        Used = found != null;
        Data = found ?? Path.Combine(AppDomain.CurrentDomain.BaseDirectory, Name);
        if (!Used && interactive && (Data.Length > Longest || folder.Suggested() != Data || Foreign(Data) != null)) Data = folder.Usual;
    }

    static bool Installed(string target)
    {
        return Array.Exists(Marks, delegate(string mark) { return File.Exists(Path.Combine(target, mark)) || Directory.Exists(Path.Combine(target, mark)); });
    }

    // Other ports of mine keep files of the same names, so the folder of one of them could pass for ours.
    static bool Others(string target)
    {
        if (!Installed(target)) return false;
        string about = Path.Combine(target, "About this folder.txt");  // the newer ones write their title into its first line
        if (File.Exists(about))
            using (var text = new StreamReader(about))
            {
                string title = (text.ReadLine() ?? "").Trim();
                if (title.Length > 0) return title != Title;
            }
        if (String.Equals(Path.GetFileName(target), Name, StringComparison.OrdinalIgnoreCase)) return false;
        string[] cards = Directory.GetFiles(target, "*.ps2");
        if (Array.Exists(cards, delegate(string card) { return Path.GetFileName(card).StartsWith("rre-", StringComparison.OrdinalIgnoreCase); })) return false;
        string cache = Path.Combine(target, "cache");
        foreach (string revision in Directory.Exists(cache) ? Directory.GetDirectories(cache) : new string[0])
            if (Directory.GetDirectories(revision, "rre-*").Length > 0) return false;
        return cards.Length > 0 || Path.GetFileName(target).IndexOf("Recomp", StringComparison.OrdinalIgnoreCase) >= 0;
    }

    // The folder of another game that this one is or lies in, or null. Moved or deleted together with it, our files would be gone.
    // The rule comes from the setup kit of ps2nr (b0b2f75). An installation that is there already may stay.
    static string Foreign(string target)
    {
        target = Path.GetFullPath(target).TrimEnd('\\');
        for (string at = target; !String.IsNullOrEmpty(at) && Path.GetPathRoot(at).Length < at.Length; at = Path.GetDirectoryName(at))
        {
            try
            {
                if (Others(at)) return at;
                if (at == target && Installed(at)) return null;
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }  // a folder above that only others may read
        }
        return null;
    }

    void Show()
    {
        string free = "";
        try
        {
            free = "\n" + (new DriveInfo(Path.GetPathRoot(Data)).AvailableFreeSpace / (double)(1 << 30)).ToString("0.0") + " GB free there" +
                (Used ? "" : ", the setup needs 2.5 GB");
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        catch (ArgumentException) { }
        shown.Text = Data + free;
    }

    // changed: the window shows the settings of the new folder.
    internal void Attach(Form form, TableLayoutPanel table, ToolTip hints, Action changed)
    {
        table.Controls.Add(new Label { Text = "Game's files", AutoSize = true, Anchor = AnchorStyles.Left });
        var line = new FlowLayoutPanel { AutoSize = true, WrapContents = false, Margin = new Padding(0) };
        shown = new Label { AutoSize = true, MaximumSize = new Size(270, 0), Margin = new Padding(3, 4, 3, 4), UseMnemonic = false };
        var change = new Button { Text = "Change...", AutoSize = true };
        hints.SetToolTip(change, "Choose another folder, or the one of an installation that you already have. Existing files are moved with everything in it.");
        change.Click += delegate {
            form.UseWaitCursor = true;
            try { if (Change(null, form)) changed(); }
            catch (IOException error) { MessageBox.Show(form, error.Message, form.Text); }
            catch (UnauthorizedAccessException error) { MessageBox.Show(form, error.Message, form.Text); }
            finally { form.UseWaitCursor = false; }
            Show();
        };
        line.Controls.Add(shown);
        line.Controls.Add(change);
        table.Controls.Add(line);
        Show();
    }

    void Say(string text)
    {
        Console.WriteLine(text);
        if (shown == null) return;
        shown.Text = text;
        shown.Refresh();
    }

    // Asks for the folder if there is no target. Returns whether the files are in another place now, or will go there.
    bool Change(string target, IWin32Window owner)
    {
        string setup = Path.Combine(Data, "cache", "setup");
        bool ask = target == null;
        if (Used)
        {
            CheckIdle();
            ForgetDisc(setup);
        }
        if (ask) target = folder.Ask(Used ? Data : null);
        if (target == null) return false;
        string foreign = Foreign(target);
        if (foreign != null) throw new IOException("These are the files of another game:\n" + foreign);
        if (Used)
        {
            CheckIdle();
            // GameFolder.cs adds the folder's name to a place with other files in it.
            bool filled = Directory.Exists(target) && Directory.GetFileSystemEntries(target).Length > 0;
            if (Path.GetFullPath(target).Length + (filled ? Name.Length + 1 : 0) > Longest) throw new IOException(TooLong(target));
            target = folder.Move(Data, target, Say);
            ForgetPaths(target);
        }
        else
        {
            Used = Installed(target);
            if (!Used && target.Length > Longest) throw new IOException(TooLong(target));
        }
        Data = target;
        chosen = true;
        return true;
    }

    static string TooLong(string target)
    {
        return "This path is too long for the build tools. " + Longest + " characters are possible.\n" + target;
    }

    // Run-Windows.ps1 holds this file while it sets the game up; GameFolder.cs looks for running programs.
    void CheckIdle()
    {
        GameFolder.CheckNotRunning(Data);
        string held = Path.Combine(Data, "cache", "setup", ".setup.lock");
        if (!File.Exists(held)) return;
        try { using (new FileStream(held, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { } }
        catch (IOException) { throw new IOException(Running); }
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetFileInformationByHandle(Microsoft.Win32.SafeHandles.SafeFileHandle file, [Out] uint[] information);

    // The build gives the player's disc image a second name in its folder (a hard link). On another drive that would become a copy of several GB.
    // An image without another name is the only one and moves along.
    static void ForgetDisc(string setup)
    {
        foreach (string backend in Directory.Exists(setup) ? Directory.GetDirectories(setup, "backend-*") : new string[0])
        {
            string games = Path.Combine(backend, "games");
            foreach (string game in Directory.Exists(games) ? Directory.GetDirectories(games) : new string[0])
            {
                string image = Path.Combine(game, "disc.iso");
                try
                {
                    if (!File.Exists(image)) continue;
                    var information = new uint[13];  // BY_HANDLE_FILE_INFORMATION; number 10 counts the names
                    using (var file = new FileStream(image, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))
                        if (!GetFileInformationByHandle(file.SafeFileHandle, information)) continue;
                    if (information[10] > 1) File.Delete(image);
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }

    // CMake and Ninja note the folder that they work in. A finished game needs neither file. One whose preparation is not done yet would link
    // once more with them (Warm-Stage.py), so it counts as not built.
    static void ForgetPaths(string data)
    {
        string cache = Path.Combine(data, "cache"), setup = Path.Combine(cache, "setup");
        try
        {
            foreach (string backend in Directory.Exists(setup) ? Directory.GetDirectories(setup, "backend-*") : new string[0])
            {
                string build = Path.Combine(backend, "build");
                foreach (string native in Directory.Exists(build) ? Directory.GetDirectories(build, "native-*") : new string[0])
                {
                    string slot = Path.GetFileName(native).Substring("native-".Length);
                    bool prepared = Array.Exists(Directory.GetDirectories(cache), delegate(string revision) {
                        string at = Path.Combine(revision, slot);
                        return Directory.Exists(at) && Directory.GetFiles(at, ".easy-setup-*").Length > 0;
                    });
                    if (!prepared) File.Delete(Path.Combine(native, ".rre-ready"));
                }
                foreach (string notes in Directory.GetFiles(backend, "CMakeCache.txt", SearchOption.AllDirectories))
                {
                    File.Delete(Path.Combine(Path.GetDirectoryName(notes), "build.ninja"));
                    File.Delete(notes);
                }
            }
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    // The player started the game with this folder.
    internal void Accept()
    {
        if (chosen || !Used) folder.Remember(Data);
    }

    // --move [PATH]
    internal void Move(string target)
    {
        if (!Used) throw new IOException("There are no files of the game to move yet.");
        bool ask = target == null;
        if (!Change(target, null)) return;
        Console.WriteLine("The game's files are in " + Data);
        if (ask) MessageBox.Show("The game's files are now in\n" + Data, Title);
    }

    // --where
    internal static void Where(string data, string setup, bool used)
    {
        string[] cards = Directory.Exists(data) ? Directory.GetFiles(data, "rre-*.ps2") : new string[0];
        if (cards.Length == 0) cards = new[] { Path.Combine(data, "rre-slus-20721.ps2") };
        foreach (string line in new[] { "Everything|" + data, "Memory card|" + String.Join(", ", cards), "Keys and settings|" + Path.Combine(data, "keys.ini"),
            "Quick saves|" + Path.Combine(data, "states"), "Logs|" + Path.Combine(data, "logs"), "Build tools|" + Path.Combine(setup, "portable"),
            "Compiled game|" + setup, "Temporary files|" + Path.Combine(setup, "temp") })
            Console.WriteLine(line.Split('|')[0].PadRight(19) + line.Split('|')[1]);
        if (!used) Console.WriteLine("Nothing is there yet. The start window shows the folder and can change it.");
    }
}
