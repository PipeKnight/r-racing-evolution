<!-- Draft, not published. Number and date are open. Before publishing: take out what the check did not confirm, and this comment.

Before the packages are built:
- Version in scripts/RRacingRecomp.cs. Take main in first, and look whether main's README or STATUS has moved on.
- Number of patches: 95 now. next-release.sh expects it as WANT_PATCHES, change it there when more are added.

GitHub, workflow "Release packages" (started by hand) and "Engine tests", both of the same commit, all jobs green:
- Windows: portable EXE and Easy Setup ZIP, the update test, the setup of the finished EXE with a made-up disc, folders with brackets and foreign letters.
- Linux: AppImage and tarball. macOS: disk image and ZIP, without a game.

With the finished files and the real disc, American 1.00, on the Linux server. The script next-release.sh in the folder of kept things
shows the pass conditions with "list". In this order:
1. files: SHA256SUMS, commit, number of patches, version. A minute. Look by hand that EXE, AppImage and disk image carry the official picture as their icon.
2. setup: whole setup in an empty folder and a start. 12 to 40 minutes, parts of 20 minutes in the queue; a second part goes on where the first ended.
3. update: 1.0.4 set up, a player's card, keys and quick saves put in, the new version over it. Two whole setups. Needs the AppImage of 1.0.4 as OLD.
4. drives with PAIR=1, only if patches or the start scripts have changed after 10d9500. Long, because the processor draws: first DRIVES="save" LAST=3200.

Passed with a trial package of ba6b34f on 1 January 2027, to be repeated only after a change to the part: closed setup, recorded drives on an NVIDIA card,
wheel page in the real game, 65 launcher settings. After it came only changes to the wheel page, to the minimized window, to the folder choice on Windows, to the
clean-up after the setup and to tests.

Nobody has checked, and the text has to say so: a real disc on Windows, a real wheel, playing on a Mac, the European, Japanese and Asian discs.

After publishing: download the files once from the release page and compare the checksums; the version on the Developer Hub card of RecompLauncher and its
number of features; in scripts/options.py the option list's patch goes from LIST_CHANGES
up into RELEASED_CHANGES, because it is released then. -->
### Changes since v1.0.4

You can now set up a steering wheel inside the game. Press **F6** or open **F1 → Steering wheel**. The page has a line for everything you can do in this game: steering, accelerator, brake, both gears, hand brake, camera, rear view, pause and the menus. It asks for all of them in turn, or only for the one you choose. Until now only a few buttons could be put on the wheel, and you could not change gear with it.

The wheel does not have to stand straight while you set it up. A gear lever that stays in gear or a wheel that does not turn back by itself is no problem either. Your old settings are kept, and if their middle was a little off to one side, the game corrects it. If you plug in a wheel while another controller layout is chosen, the game tells you. I could only test all this with a virtual wheel, so I am glad about every report from a real one.

The F1 menu is easier to read in small windows, and its settings are sorted into three pages: **Display settings**, **Sound** and **More settings**.

The game no longer makes you wait again and again after a setup that was interrupted. If the setup was closed or failed while it played the opening, every later start of the EXE or AppImage repeated that step without a word, which could take a quarter of an hour. Now the game starts right away and prepares the rest while you play. Starts through RecompLauncher never had this problem.

The setup no longer gives up on slow computers while it is still working. Until now some steps were stopped after a fixed time. Now a step ends early only when nothing new has happened for an hour. If you close the setup, it keeps the graphics programs it has finished.

A hard disk that is slow for a moment stops picture and sound less often, because the game now reads ahead from the disc image. The first read after a jump to another place can still make you wait.

If you choose **Auto** as the internal resolution, the game no longer drops to 1x just because it is still compiling graphics programs. Until now it took the slow moments for a slow graphics card and stayed at 1x until you closed it.

If you switch to another window while you hold a trigger, a button or the stick, the game now lets go of them. Until now the car could drive on by itself. Back in the game, let go of the buttons once and press them again.

While the game's window is minimized, the computer may turn the screen off again.

On Windows the game's files can no longer go into the folder of another of my games. If you had deleted that game, your memory card would have been gone too.

I tested this version with the American disc on Linux. On Windows I could only test the setup with a made-up disc, not with a real one. I could not play the game on a Mac, and I could not test the European, Japanese and Asian discs.
