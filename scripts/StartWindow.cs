using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;

// One setting of options.json. OptionList.cs holds the generated list.
internal sealed class Option
{
    internal readonly string Id, Key, Label, Help, Normal, First;
    internal readonly bool Size;
    internal readonly string[] Words, Labels, Flags, Short;

    // choices: word, label, flag and short word, one after the other
    internal Option(string id, string key, string label, string help, string normal, string first, bool size, params string[] choices)
    {
        Id = id; Key = key; Label = label; Help = help; Normal = normal; First = first; Size = size;
        int count = choices.Length / 4;
        Words = new string[count]; Labels = new string[count]; Flags = new string[count]; Short = new string[count];
        for (int i = 0; i < count; ++i)
        {
            Words[i] = choices[4 * i];
            Labels[i] = choices[4 * i + 1];
            Flags[i] = choices[4 * i + 2];
            Short[i] = choices[4 * i + 3];
        }
    }

    // The list's spelling of a value, or null. Names compare as in the runner: letters and digits only.
    internal string Word(string value)
    {
        for (int i = 0; i < Words.Length; ++i)
            if (SettingsFile.Squash(value) == SettingsFile.Squash(Words[i]) || SettingsFile.Squash(value) == SettingsFile.Squash(Short[i]))
                return Words[i];
        if (Size && Regex.IsMatch(value.Trim(), "^[0-9]{3,4}x[0-9]{3,4}$")) return value.Trim();
        // a button layout made in the game: every name once
        if (Id == "gamepad-buttons")
        {
            var names = new List<string>(Normal.Split(new[] { ", " }, StringSplitOptions.None));
            var given = new List<string>();
            foreach (string part in value.Split(','))
            {
                string name = names.Find(delegate(string n) { return SettingsFile.Squash(n) == SettingsFile.Squash(part); });
                if (name == null || given.Contains(name)) return null;
                given.Add(name);
            }
            if (given.Count == names.Count) return String.Join(", ", given.ToArray());
        }
        return null;
    }

    internal string Choices()
    {
        return "Choose --" + Id + " " + String.Join(", ", Short) + (Size ? " or WIDTHxHEIGHT." : ".");
    }

    internal static Option Find(string id)
    {
        return Array.Find(OptionList.All, delegate(Option o) { return o.Id == id; });
    }

    // The settings part of --help
    internal static string Usage()
    {
        var text = new StringBuilder();
        foreach (Option option in OptionList.All)
        {
            var flags = Array.FindAll(option.Flags, delegate(string flag) { return flag != ""; });
            text.Append(flags.Length > 0 ? "  " + String.Join(" | ", flags)
                : "  --" + option.Id + " " + (option.Size ? "auto|WIDTHxHEIGHT" : String.Join("|", option.Short))).Append('\n');
        }
        return text.ToString();
    }

    // Reads one setting from a command line. False when the argument is something else.
    internal static bool Take(string[] args, ref int index, IDictionary<string, string> given)
    {
        foreach (Option option in OptionList.All)
        {
            int flag = Array.IndexOf(option.Flags, args[index]);
            if (flag >= 0) { given[option.Id] = option.Words[flag]; return true; }
            if (args[index] != "--" + option.Id) continue;
            if (index + 1 == args.Length || args[index + 1].StartsWith("--", StringComparison.Ordinal))
                throw new ArgumentException("Missing value for " + args[index]);
            string word = option.Word(args[++index]);
            if (word == null) throw new ArgumentException(option.Choices());
            given[option.Id] = word;
            return true;
        }
        return false;
    }
}

// keys.ini: the game's F1 menu and RecompLauncher keep the settings there as well.
internal sealed class SettingsFile
{
    internal readonly string Path;
    readonly List<string> rows = new List<string>();
    readonly string end = "\n";
    bool changed;

    internal SettingsFile(string path)
    {
        Path = path;
        if (!File.Exists(path)) return;
        string text = File.ReadAllText(path, Encoding.UTF8);
        if (text.Contains("\r\n")) end = "\r\n";
        rows.AddRange(text.Replace("\r\n", "\n").TrimEnd('\n').Split('\n'));
    }

    internal static string Squash(string text)
    {
        var result = new StringBuilder();
        foreach (char c in text.ToLowerInvariant())
            if ((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) result.Append(c);
        return result.ToString();
    }

    int Row(string key)
    {
        // the last line of a name counts, as in the runner
        for (int i = rows.Count - 1; i >= 0; --i)
        {
            string row = rows[i].Trim();
            int equals = row.IndexOf('=');
            if (equals > 0 && row[0] != '#' && row[0] != ';' && row[0] != '[' && Squash(row.Substring(0, equals)) == Squash(key)) return i;
        }
        return -1;
    }

    // The saved word, or null without a readable line
    internal string Get(Option option)
    {
        int at = Row(option.Key);
        if (at < 0) return null;
        string value = rows[at].Substring(rows[at].IndexOf('=') + 1);
        int comment = value.IndexOf(" #", StringComparison.Ordinal);
        return option.Word((comment < 0 ? value : value.Substring(0, comment)).Trim());
    }

    internal void Set(Option option, string word)
    {
        string line = option.Key + " = " + word;
        int at = Row(option.Key);
        if (at >= 0 && rows[at] == line) return;
        if (at < 0) rows.Add(line);
        else rows[at] = line;
        changed = true;
    }

    internal void Save()
    {
        if (!changed) return;
        Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Path));
        string partial = Path + ".new";
        File.WriteAllText(partial, String.Join(end, rows.ToArray()) + end, new UTF8Encoding(false));
        if (File.Exists(Path)) File.Replace(partial, Path, null, true);
        else File.Move(partial, Path);
        changed = false;
    }
}

// The window before the game: the disc image and every setting of the F1 menu.
internal sealed class StartWindow
{
    readonly string data, setup;
    readonly FolderLine files;
    readonly IDictionary<string, string> given;
    readonly Dictionary<Option, string> first = new Dictionary<Option, string>();  // choices of a first start that are not saved yet
    readonly Dictionary<Option, ComboBox> boxes = new Dictionary<Option, ComboBox>();
    static readonly Option Skip = Option.Find("start-window");

    // files: the folder that the player can change here, or null when somebody else names it. setup: null for the usual place in the data folder.
    internal StartWindow(string data, string setup, IDictionary<string, string> given, FolderLine files = null)
    {
        this.data = data;
        this.setup = setup;
        this.given = given;
        this.files = files;
    }

    internal string Data { get { return files != null ? files.Data : data; } }
    internal string Setup { get { return setup ?? Path.Combine(Data, "cache", "setup"); } }
    internal string DiscFile { get { return Path.Combine(Data, "disc.txt"); } }
    string KeysFile { get { return Path.Combine(Data, "keys.ini"); } }
    string QuickFile { get { return Path.Combine(Data, "quick-play.txt"); } }

    internal string LastDisc() { return File.Exists(DiscFile) ? File.ReadAllText(DiscFile).Trim() : ""; }

    // A start of its own, not one by RecompLauncher: full screen and the wide race camera until the player chooses.
    // Versions before 0.1.21 kept these two choices in display.txt. In a folder that nobody has chosen yet nothing is written before Play.
    internal void FirstChoices()
    {
        bool save = files == null || files.Used;
        first.Clear();
        var file = new SettingsFile(KeysFile);
        string old = Path.Combine(Data, "display.txt");
        string[] before = File.Exists(old) ? File.ReadAllLines(old) : new string[0];
        foreach (Option option in OptionList.All)
        {
            if (option.First == option.Normal || file.Get(option) != null) continue;
            string word = option.First;
            foreach (string flag in before)
            {
                int at = flag == "" ? -1 : Array.IndexOf(option.Flags, flag);
                if (at >= 0) word = option.Words[at];
            }
            if (save) file.Set(option, word);
            else first[option] = word;
        }
        file.Save();
    }

    // Only skip the form. Keep the same disc checks, runner selection and update path.
    internal bool CanResume(string previous, bool shift)
    {
        if (shift || String.IsNullOrEmpty(previous) || !previous.EndsWith(".iso", StringComparison.OrdinalIgnoreCase)) return false;
        try
        {
            string saved = new SettingsFile(KeysFile).Get(Skip);
            if (saved == "show" || !File.Exists(QuickFile)) return false;
            return String.Equals(File.ReadAllText(QuickFile), previous, StringComparison.OrdinalIgnoreCase) && File.Exists(previous);
        }
        catch (IOException) { return false; }
        catch (UnauthorizedAccessException) { return false; }
    }

    internal void RememberChoice(string path, bool enabled)
    {
        var file = new SettingsFile(KeysFile);
        file.Set(Skip, enabled ? "skip" : "show");
        file.Save();
        if (enabled || File.Exists(QuickFile)) File.WriteAllText(QuickFile, enabled ? Path.GetFullPath(path) : "");
    }

    // The runner of an earlier setup shows the F1 menu without a game: the way to the keyboard and gamepad buttons.
    internal string PreparedRunner()
    {
        if (!Directory.Exists(Setup)) return null;
        string newest = null;
        foreach (string backend in Directory.GetDirectories(Setup, "backend-*"))
        {
            string build = Path.Combine(backend, "build");
            if (!Directory.Exists(build)) continue;
            foreach (string folder in Directory.GetDirectories(build, "native-*"))
            {
                string runner = Path.Combine(folder, "ps2run.exe"), ready = Path.Combine(folder, ".rre-ready");
                if (File.Exists(runner) && File.Exists(ready) && File.ReadAllText(ready).Trim() == RRacingRecomp.RunnerRevision &&
                    (newest == null || File.GetLastWriteTimeUtc(runner) > File.GetLastWriteTimeUtc(newest))) newest = runner;
            }
        }
        return newest;
    }

    internal void Fill()
    {
        var file = new SettingsFile(KeysFile);
        foreach (var pair in boxes)
        {
            Option option = pair.Key;
            ComboBox box = pair.Value;
            string word;
            box.Enabled = !given.TryGetValue(option.Id, out word);  // given for this start: shown, not saved
            if (word == null) word = file.Get(option);
            if (word == null && !first.TryGetValue(option, out word)) word = option.Normal;
            int at = Array.IndexOf(option.Words, word);
            if (at < 0)
            {
                // a window size or button layout of the player's own
                if (box.Items.Count == option.Words.Length) box.Items.Add("");
                at = option.Words.Length;
                box.Items[at] = option.Size ? word : "As set in the game";
                box.Tag = word;
            }
            box.SelectedIndex = at;
        }
    }

    internal void Save()
    {
        var file = new SettingsFile(KeysFile);
        foreach (var pair in boxes)
        {
            if (!pair.Value.Enabled) continue;
            int at = pair.Value.SelectedIndex;
            string word = at < pair.Key.Words.Length ? pair.Key.Words[at] : (string)pair.Value.Tag;
            // leave out what is not set and stays as it was
            if (file.Get(pair.Key) == null && word == pair.Key.Normal && !first.ContainsKey(pair.Key)) continue;
            file.Set(pair.Key, word);
        }
        file.Save();
    }

    void EditKeys(Form form, string runner)
    {
        Save();
        var start = new ProcessStartInfo(runner) {
            UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(runner), CreateNoWindow = true,
            Arguments = "--settings \"" + KeysFile + "\""
        };
        start.EnvironmentVariables["PS2_WINDOW_TITLE"] = form.Text;
        start.EnvironmentVariables["PS2_PAD_LIST"] = Path.Combine(RRacingRecomp.InstallSupport(Data), "third_party", "gamecontrollerdb", "gamecontrollerdb.txt");
        form.Enabled = false;
        try
        {
            using (var process = Process.Start(start))
                while (!process.WaitForExit(50)) Application.DoEvents();
        }
        finally { form.Enabled = true; form.Activate(); }
        Fill();
    }

    internal Form Build(string previous, string title, string filter, bool quickAllowed, bool resume, out TextBox path, out CheckBox quick)
    {
        var form = new Form { Text = title, StartPosition = FormStartPosition.CenterScreen,
            FormBorderStyle = FormBorderStyle.FixedDialog, MaximizeBox = false, MinimizeBox = false,
            AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink, AutoScaleMode = AutoScaleMode.Font };
        var table = new TableLayoutPanel { ColumnCount = 2, AutoSize = true, Dock = DockStyle.Fill, Padding = new Padding(12) };
        form.Controls.Add(table);
        var hints = new ToolTip { AutoPopDelay = 20000 };

        table.Controls.Add(new Label { Text = "PS2 disc image", AutoSize = true, Anchor = AnchorStyles.Left });
        var line = new FlowLayoutPanel { AutoSize = true, WrapContents = false, Margin = new Padding(0) };
        var image = new TextBox { Text = previous, Width = 270, Anchor = AnchorStyles.Left };
        line.Controls.Add(image);
        var browse = new Button { Text = "Browse...", AutoSize = true };
        browse.Click += delegate {
            using (var picker = new OpenFileDialog { Title = title, Filter = filter, RestoreDirectory = true })
            {
                if (File.Exists(image.Text)) picker.FileName = image.Text;
                if (picker.ShowDialog(form) == DialogResult.OK) image.Text = picker.FileName;
            }
        };
        line.Controls.Add(browse);
        table.Controls.Add(line);
        Action show = null;
        if (files != null) files.Attach(form, table, hints, delegate { show(); });

        foreach (Option option in OptionList.All)
        {
            if (option == Skip) continue;
            table.Controls.Add(new Label { Text = option.Label, AutoSize = true, Anchor = AnchorStyles.Left });
            var box = new ComboBox { Width = 270, DropDownStyle = ComboBoxStyle.DropDownList, Margin = new Padding(3, 2, 3, 2) };
            box.Items.AddRange(option.Labels);
            if (option.Help != "") hints.SetToolTip(box, option.Help);
            table.Controls.Add(box);
            boxes[option] = box;
        }
        string runner = null;
        table.Controls.Add(new Label { Text = "Keyboard and gamepad", AutoSize = true, Anchor = AnchorStyles.Left });
        var keys = new Button { Width = 270 };
        keys.Click += delegate { EditKeys(form, runner); };
        table.Controls.Add(keys);

        quick = new CheckBox { Text = "Skip this window next time (hold Shift for settings)", AutoSize = true, Checked = resume, Visible = quickAllowed };
        table.Controls.Add(quick);
        table.SetColumnSpan(quick, 2);
        var play = new Button { Text = "Play", Height = 36, Dock = DockStyle.Fill };
        play.Click += delegate {
            string value = image.Text.Trim().Trim('"');
            if (File.Exists(value) && String.Equals(Path.GetExtension(value), ".iso", StringComparison.OrdinalIgnoreCase))
            {
                image.Text = value;
                form.DialogResult = DialogResult.OK;
            }
            else MessageBox.Show(form, "Choose an existing disc image.", title);
        };
        table.Controls.Add(play);
        table.SetColumnSpan(play, 2);
        form.AcceptButton = play;
        show = delegate {
            if (files != null && files.Used)  // also after the player picked the folder of an installation
            {
                first.Clear();
                if (image.Text.Trim() == "") image.Text = LastDisc();
            }
            runner = PreparedRunner();
            keys.Text = runner == null ? "Change keys (after the first setup)" : "Change keys...";
            keys.Enabled = runner != null;
            Fill();
        };
        show();
        path = image;
        return form;
    }

    internal string SelectDisc(string previous, string title, string filter, bool quickAllowed)
    {
        bool resume = quickAllowed && CanResume(previous, false);
        if (resume && (Control.ModifierKeys & Keys.Shift) == 0) return previous;
        Application.EnableVisualStyles();
        TextBox path;
        CheckBox quick;
        using (Form form = Build(previous, title, filter, quickAllowed, resume, out path, out quick))
        {
            if (form.ShowDialog() != DialogResult.OK) return null;
            if (files != null) files.Accept();
            Save();
            if (quickAllowed) RememberChoice(path.Text, quick.Checked);
            return path.Text;
        }
    }
}
