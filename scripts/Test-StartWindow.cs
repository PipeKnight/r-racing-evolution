// Checks the start window without a disc: saved settings come back, choices for one start are not saved.
// Build: csc /r:System.Windows.Forms.dll /r:System.Drawing.dll /main:TestStartWindow Test-StartWindow.cs StartWindow.cs
//        OptionList.cs RRacingRecomp.cs ToolIntegrity.cs GameFolder.cs FolderLine.cs. Argument: an empty folder.
using System;
using System.Collections.Generic;
using System.IO;
using System.Windows.Forms;

internal static class TestStartWindow
{
    static int failures;

    static void Check(bool good, string what)
    {
        Console.WriteLine((good ? "ok   " : "FAIL ") + what);
        if (!good) failures++;
    }

    static string Saved(string data, string id) { return new SettingsFile(Path.Combine(data, "keys.ini")).Get(Option.Find(id)); }

    static ComboBox Box(Form form, string id)
    {
        var table = (TableLayoutPanel)form.Controls[0];
        for (int i = 0; i + 1 < table.Controls.Count; ++i)
            if (table.Controls[i] is Label && table.Controls[i].Text == Option.Find(id).Label) return (ComboBox)table.Controls[i + 1];
        return null;
    }

    static Form Open(string data, Dictionary<string, string> given, out StartWindow window)
    {
        TextBox path;
        CheckBox quick;
        window = new StartWindow(data, Path.Combine(data, "none"), given);
        Form form = window.Build("", "R: Racing Evolution", "PS2 DVD images (*.iso)|*.iso", true, false, out path, out quick);
        form.CreateControl();
        return form;
    }

    [STAThread]
    static int Main(string[] args)
    {
        Application.EnableVisualStyles();
        string root = Path.GetFullPath(args[0]);
        var none = new Dictionary<string, string>();
        StartWindow window;

        string data = Path.Combine(root, "first");
        new StartWindow(data, data, none).FirstChoices();
        Check(Saved(data, "display") == "fullscreen" && Saved(data, "picture-format") == "wide", "a first start is full screen with the wide camera");

        data = Path.Combine(root, "old");
        Directory.CreateDirectory(data);
        File.WriteAllLines(Path.Combine(data, "display.txt"), new[] { "--windowed", "--original-aspect" });
        new StartWindow(data, data, none).FirstChoices();
        Check(Saved(data, "display") == "windowed" && Saved(data, "picture-format") == "original", "the choices of v0.1.20 are taken over");
        new SettingsFile(Path.Combine(data, "keys.ini"));
        File.WriteAllText(Path.Combine(data, "keys.ini"), "display = fullscreen\npicture_format = 16:9\n");
        new StartWindow(data, data, none).FirstChoices();
        Check(Saved(data, "display") == "fullscreen" && Saved(data, "picture-format") == "16:9", "only once");

        // a folder that is only suggested: nothing is written before Play, and the other choice is kept as well
        var files = new FolderLine(false);
        if (files.Used) Check(false, "there is an installation beside this program");
        files.Data = Path.Combine(root, "suggested");
        window = new StartWindow(null, null, none, files);
        window.FirstChoices();
        TextBox disc1;
        CheckBox quick1;
        using (Form form = window.Build("", "R: Racing Evolution", "PS2 DVD images (*.iso)|*.iso", true, false, out disc1, out quick1))
        {
            form.CreateControl();
            Check((string)Box(form, "display").SelectedItem == "Fullscreen" && !Directory.Exists(files.Data), "the first choices are shown, but not saved before Play");
            Box(form, "display").SelectedIndex = Array.IndexOf(Option.Find("display").Words, "windowed");
            window.Save();
        }
        Check(Saved(files.Data, "display") == "windowed" && Saved(files.Data, "picture-format") == "wide", "after Play they are saved, a changed one too");
        files.Used = true;
        new StartWindow(null, null, none, files).FirstChoices();
        Check(Saved(files.Data, "display") == "windowed", "and stay at the next start");

        data = Path.Combine(root, "every");
        // all settings at once, round after round, until the longest list is through
        for (int round = 0; round < 9; ++round)
        {
            using (Form form = Open(data, none, out window))
            {
                foreach (Option option in OptionList.All)
                    if (option.Id != "start-window") Box(form, option.Id).SelectedIndex = round % option.Words.Length;
                window.Save();
            }
            using (Form form = Open(data, none, out window))
                foreach (Option option in OptionList.All)
                {
                    int i = round % option.Words.Length;
                    if (option.Id != "start-window" &&
                        (Box(form, option.Id).SelectedIndex != i || (Saved(data, option.Id) ?? option.Normal) != option.Words[i]))
                        Check(false, option.Id + " " + option.Words[i] + " is not kept");
                }
        }
        foreach (Option option in OptionList.All) if (option.Words.Length > 9) Check(false, option.Id + " needs more rounds");
        Check(true, "every value of every setting was saved and shown again");

        data = Path.Combine(root, "own");
        Directory.CreateDirectory(data);
        string keys = "# my keys\r\ncross = Space, Enter\r\nwindow_size = 1000x700\r\npad_buttons = Triangle, Circle, Square, Cross, L1, R1, L3, R3\r\nlook = crisp # nice\r\n";
        File.WriteAllText(Path.Combine(data, "keys.ini"), keys);
        using (Form form = Open(data, none, out window)) window.Save();
        Check(File.ReadAllText(Path.Combine(data, "keys.ini")).StartsWith("# my keys\r\ncross = Space, Enter\r\nwindow_size = 1000x700\r\npad_buttons = Triangle, Circle, Square, Cross"), "own values and comments stay");
        Check(Saved(data, "look") == "crisp", "a comment behind a value is fine");

        var given = new Dictionary<string, string>();
        given["look"] = "soft";
        using (Form form = Open(data, given, out window))
        {
            Check(!Box(form, "look").Enabled && (string)Box(form, "look").SelectedItem == "Soft", "a choice of the command line is shown and fixed");
            window.Save();
        }
        Check(Saved(data, "look") == "crisp", "and not saved");

        string disc = Path.Combine(data, "disc.iso");
        File.WriteAllText(disc, "x");
        window = new StartWindow(data, data, none);
        window.RememberChoice(disc, true);
        Check(window.CanResume(disc, false) && !window.CanResume(disc, true) && Saved(data, "start-window") == "skip", "skip the window next time, Shift brings it back");
        var file = new SettingsFile(Path.Combine(data, "keys.ini"));
        file.Set(Option.Find("start-window"), "show");
        file.Save();
        Check(!window.CanResume(disc, false), "the F1 menu brings it back too");

        using (Form form = Open(Path.Combine(root, "first"), none, out window))
        {
            form.Show();
            Console.WriteLine("window " + form.Width + "x" + form.Height);
            Console.Out.Flush();
            // with a second argument it stays on the screen that many seconds, for a picture
            DateTime until = DateTime.UtcNow.AddSeconds(args.Length > 1 ? Double.Parse(args[1]) : 0);
            do { Application.DoEvents(); System.Threading.Thread.Sleep(20); } while (DateTime.UtcNow < until);
        }
        Console.WriteLine(failures == 0 ? "all fine" : failures + " failed");
        return failures == 0 ? 0 : 1;
    }
}
