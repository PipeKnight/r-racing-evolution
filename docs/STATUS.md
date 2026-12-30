# Status

## After version 1.0.3

- [ ] Gradual throttle and brake with the racing triggers and the wheel (`scripts/analog-pedals-slus-20721.txt`, `patches/ps2-native-recomp-zzzzzzzzzzzzzz-pad-pedal-range.patch` after Enthusia Professional Racing Recomp `cd51d2d`).
  - [x] How the game answers, American disc 1.00, 30 December 2026: with its choice ANALOG the throttle and the brake begin at pressure 2, rise evenly and are full from 88. With the standard choice every pressure is full. After 16 s from the start a pressure of 20 held 23 mph, 45 gave about 58 mph, and 88 the same as 255.
  - [x] Player 1: the choice made from outside in the main menu holds through the menus into the race, for each pedal by itself and for both.
  - [x] Player 2: the bytes are those that the game sets when ANALOG is chosen on that player's page. No race with two players was driven.
  - [x] A fresh Linux package of `6d8978a` on an installed game: with Classic the game keeps its standard choice, with the racing triggers and with the wheel both players have ANALOG. Controller tests with native SDL2: 192 checks classic, 185 with the triggers, 22 for the wheel, and with the pedal range 31 for the triggers and 22 for the wheel, none failed. The complete setup, 959 s, ran with `5e7b288`, which has the same patches.
  - The options page keeps showing the player's own choice. Not looked at: whether the choice made from outside gets into a saved game.
  - [ ] The other three editions keep these bytes elsewhere. Their players choose ANALOG in the game. Needs the discs.
  - [ ] A real controller and a real wheel in a race.
- [ ] Folder of the game's files on Windows (`scripts/GameFolder.cs`, the shared file of The Fast and the Furious Recomp, unchanged; `scripts/FolderLine.cs` after WRC: Rally Evolved Recomp `2e29f88`). The start window shows the folder and the free space, **Change...** picks another one or moves an installation, `--move` and `--where` do it without the window. RecompLauncher and `--data-dir` decide alone, as before.
  - [x] `scripts/check_folder_choice.py` works the real windows with stand-ins for PowerShell and the game, without a disc: first start, a later program elsewhere, an installation of 1.0.x, moving on one drive and to another, during the setup and the game.
    - Windows 11, 30 December 2026: 41 checks, seven runs, none failed. Only one drive was used there.
    - Wine: 30 of them passed in two runs, the move to another drive letter among them. In one of two runs the program did not end within 60 s after its start window was closed. The cause is not known; it did not happen on Windows 11.
  - [x] The same 41 checks on GitHub's Windows machine, [run 52786490509](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52786490509) of `4f42727`: the installation was moved from its drive D: to C:.
  - The files of 1.0.x lie beside the EXE and are used there. It left no note about them, so a newer EXE in another folder has to be shown the old one.
  - By reading the code, a finished game does not depend on its folder: the programs that are compiled late are found by the generator, the headers and the flags, and the headers are inside the game. Only CMake's own notes name the folder. They are deleted after a move, and a game that was not prepared to the end is built again.
  - A path of more than 90 characters is refused, not 110 as in other ports: the setup checks its tools in a folder of their own, up to 163 characters deeper, and Windows stops at 260 unless long paths are switched on. Worked out, not tried.
  - Open: a finished game moved and started on a real Windows computer.
- [ ] Clean-up after the setup (`scripts/Tidy-Build.py`, from WRC: Rally Evolved Recomp `b763258` and `33b0114`, after The Fast and the Furious Recomp). It waits until every edition built in the folder is prepared to the end, because the preparation links the game once more.
  - [x] Linux, American disc, 30 December 2026: a whole setup in 1,040 s; the folder of the build has 69 MB instead of about 330 afterwards. The game starts, a second setup finds it ready after 3 s, and a build from what is left works without a download (780 s). After both builds the memory after 900 pictures is the same.
  - [x] Windows' tools: what is left of the real compiler archive (339 of 714 MB) has the checksum that `scripts/ToolIntegrity.cs` accepts for a start. With made-up tools, the check on Windows 11 accepts the small set for a start and refuses it for a build, which fetches what is missing; damaged files are refused.
  - [ ] The whole setup, the clean-up and an update after it on a real Windows computer. An update there needs about 286 MB from the internet again.
  - Not cleaned: on Linux 444 MB of downloaded packages stay, so that damaged tools can be repaired without a download.
- [ ] Waking the waiting threads on a Mac (`mac-wake.patch`, `queue-stress-stopped-thread.patch`, unchanged from Racing Battle: C1 Grand Prix Recomp `91f3246`, by way of Kaido Battle 2 Recomp `3872c3f`). Linux and Windows keep their way.
  - [x] `scripts/check_queue_wakes.py` builds the queue of the patched sources with its stress test. Linux, 30 December 2026: ten million messages through six ring setups, none wrong, no wake-up lost. With one of 400 wake-ups left out on purpose the test stops after 4 s.
  - [x] The same on GitHub's Windows and Mac, [run 52802380069](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52802380069) of `28dd39f`, and in every "Release packages" run from now on.
  - [ ] What it brings in this game on a Mac is not measured.
- [ ] The setup in a folder with square brackets in its path, such as "Games [PS2]". It failed in every version up to 1.0.3, on Windows and on Linux.
  - Causes: CMake searches for its list of compilers with a pattern, and brackets have a meaning there. On Windows the edit of TOCA Race Driver 2 Recomp is used (`Repair-CompilerSearch` in `scripts/VerifiedTools.ps1`), on Linux the same one (`linux_sdk_brackets` in `scripts/LinuxPortableTools.sh`), there also for SDL2 and the other libraries of the set. The files of the achievements library were searched in the same way (`patches/ps2-native-recomp-zzzzzzzzzzzzzzzz-brackets.patch`). On Linux the installer of the tools also reads the folder of its packages as a YAML list.
  - [x] CMake alone on Windows 11, 30 December 2026, in "New place [2] Ł И": it knows none of its 38 compilers before the edit and all of them after it. `scripts/test_brackets.py` repeats this with the CMake of the computer.
  - [x] Linux, American disc, 30 December 2026: the whole setup in "New place [2] Ł И" in 849 s with the clean-up, the game starts, and a second setup finds it ready. The memory after 900 pictures is the same as in a plain folder.
  - [x] Wine, the same day, with the real disc, the Windows tools and the EXE, in the same folder: the game is built with the achievements library and starts, with the same memory after 900 pictures as on Linux. A script stood in for PowerShell and bash, which do not work there. The preparation after the build failed in this run, because Wine's Direct3D 12 cannot compile the shaders, so the clean-up had nothing to do.
  - [x] Real Windows showed one more cause, [run 52812598325](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52812598325) of `bd5c6b7`: in a folder with brackets Git's shell gives other programs the compiler's path as `/c/...`, and CMake then finds no compiler. The run under Wine could not show it, because no bash works there. `scripts/test_windows_paths.py` runs the real `port.sh` in Git's shell with stand-ins for the programs and reads every path they are given.
  - [x] GitHub's Windows, [run 52818911442](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52818911442) of `6e6407e`: the whole game compiled in `[2] José Ł Ж`, 168 s, without BusyBox. The finished EXE still stopped there without a word: the `stat` of BusyBox got the path as `/c/...` too. The test had used Git's own `stat`. With stand-ins for BusyBox it fails at the same place, and `patches/ps2-native-recomp-zzzzzzzzzzzzzzzz-compiler-path.patch`, now the one of the Tokyo Xtreme Racer games, repairs both.
  - [ ] GitHub's Windows, in every "Release packages" run: the whole setup with a made-up disc in such a folder up to the compiled game (`scripts/New-LettersTest.ps1`, `scripts/check_marked_setup.py --built`). BusyBox is left out there, because its site refuses those machines.
- [x] The delay of XGKICK (`vu-xgkick-delay.patch`, `vu-kick-store.patch` of other games) is not needed: it matters only where the instruction after an XGKICK writes to the drawing unit's memory, and none of the 466 in the 184 drawing programs of the American disc does. The same search finds such places in Kaido Battle 2 and Wangan Midnight. The other editions were not looked at.

## Version 1.0.3, in preparation

Release commit `8b0397c`, checked on 30 December 2026. An earlier build, `359444f`, had been through the full check; the game, its patches and all files inside the Linux and macOS packages are the same in both. So driving, sound, picture scale and the 61 settings were not run again.

- [x] All six files of [run 52646210357](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52646210357): checksums, contents as in the commit, 77 of 77 patches, icons, version. Of the DMG only the checksum.
- [x] The EXE under Wine with a stand-in for PowerShell and the game: start without a console, a wrong disc and an empty file refused, a folder of 0.1.20, a second start refused. When only the EXE was ended, the open game ended too.
- [x] A complete setup on Linux with the American disc: 1,065 s, 191 lines, never backwards, no pause longer than 17 s, 182 graphics and 25 physics programs.
- [x] The update over the published 1.0.2: 954 s, saved game, keys, settings and quick saves unchanged, the old build folder removed.
- [x] After that update, in a window on the NVIDIA card: a quick save of 1.0.2 loaded with F8, F1 opened and closed the menu, a second start was refused and the first game went on, card, keys and saves stayed as they were. The opening was shown, no race.
- [x] Folders with letters outside Windows' code page ("José Ł Ж"), on GitHub's Windows machine with a made-up disc, [run 52689482267](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52689482267) of the branch `check-folder-letters` (`2f00e17`): the game was compiled with `--prepare` as in a plain folder, and its program was translated by double-click. BusyBox was left out in that test, because its site refuses GitHub's machines. Not covered: BusyBox's commands in such folders, preparing the graphics programs, playing.
- [ ] A complete setup and the game on a real Windows computer, and on a Mac. The setup interrupted and repaired.

- [x] The setup on Windows works with an EXE that Windows marked as a download (`scripts/VerifiedTools.ps1` and `scripts/test_marked_exe.py` from WRC: Rally Evolved Recomp, `4436a1b`). The setup takes its tool check out of the EXE, and .NET refuses to load a marked file by its path. The EXE is read as bytes now. **All published versions from 0.1.20 to 1.0.2 have this fault**; there the EXE can be unblocked in its properties. A folder of build tools that a virus scanner holds for a moment is moved with up to ten seconds of patience.
  - [x] Windows 11, the finished EXE of `359444f` with the mark: the way as it was ends with "network location", the new one loads the tool check. Without the mark both load it.
  - [x] GitHub's Windows machine: `scripts/check_marked_setup.py` marks the finished EXE and begins the whole setup twice, with `--prepare` and like a double-click with a press on Play, until the first file is compiled. Then it ends only the EXE and looks for programs that go on. The disc image is made up. Before that it ends the EXE of two other starts while the build tools are downloaded. In [run 52644215726](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52644215726) the marked EXE got past the fault with `--prepare` and installed five of the six tools, but the site of BusyBox refused GitHub's machine with a 403; the output of the double-click was not kept. The check passes over that one case with a warning, and then nothing has been compiled. In [run 52646210357](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52646210357) the site answered: both ways reached the compiler after 47 and 48 s, of 18 and 17 programs none was left after the EXE was ended, and none of 2 during the downloads. With a made-up setup on Windows 11 this check fails for the EXE as it was and passes for the new one.
- [ ] On Windows nothing outlives the EXE (`TieTogether` from the first WRC's Recomp, `1c14f6d`; the test after Battle Gear 3 Recomp, `cef1aaa`). When the setup or the game ends by itself, the EXE lets go of the rest first: F1 can open `keys.ini` in the player's editor, and that would be closed with unsaved text.
  - [x] `scripts/test_windows_end.py` on Windows 11 with a made-up setup and game: two of two programs went on after the EXE as it was, none after the new one. An editor stays open after a normal end; without letting go it was closed.
  - [x] On GitHub's Windows machine with the real setup, see above.
  - [ ] On Windows with the real game.
- [ ] The racing triggers and the pedals of the wheel layout work as switches. The finished 1.0.3 with the American disc in an arcade race, one constant pressure per run from the same state (30 December 2026): from 1 to 255 on Cross, and on Square while braking, the picture and the whole memory were the same except for the four words that hold the pressure. Runs that reached their time limit are not counted; 0 and 255 differed clearly. So a range of pressures as in Enthusia Professional Racing would change nothing here.
  - [x] README and `docs/wheel.md` of 1.0.3 say so.
  - The game has an analog way that is off by default: Options, Controller, Accelerator/Brakes, the choices with ANALOG. The version after this one uses it, see above.
- [ ] Setup prepares the vector programs of every accepted edition from the player's boot program (`scripts/Vector-Programs.py`, second step of `scripts/Warm-Stage.py`, `patches/ps2-native-recomp-zzzzzzzzzzzz-vu1-prepare-programs.patch` from Kaido Battle 2 Recomp).
  - [x] The reader names no address. On the boot program of SLUS-20721 it finds 182 different programs of the drawing unit and 26 of the physics unit, among them all that any run of this game has ever compiled (42 and 15). Unit tests read a made-up boot program at three addresses.
  - [x] A complete setup on Linux with the American disc treated as an unknown edition, so without the opening sequence: 1,149 s on a busy server, 111 s of them for these programs. All 182 were compiled.
  - [x] With what that setup made, a race on the oval with its replay (17,500 pictures of the game): nothing is compiled while playing, and all 119 compared pictures are those of the published build.
  - [x] The physics programs were missing in that setup: the translator left all of them out because their file names did not hold its key, and the pictures did not show it. The names hold the key now, a unit test compares it with the runner's own code. The corrected step on the same installation: 25 of the 26 are in the runner, among them all 15 of the published build; the translator leaves the last one (at 0410) to the interpreter. The first 8,000 pictures of the same drive: all 40 compared ones are the same, nothing compiled while playing.
  - Cannot be shown without their discs: that SLES-52309, SLPS-25300 and SCAJ-20048 keep their programs in the same kind of tables. If not, the game compiles while it runs, as before.
  - [x] The normal way of SLUS-20721 in that setup of `5fb4f5c`: 40 programs from the opening sequence, then the 142 others, and 25 for the physics unit.
  - [x] The same with the finished files.
  - [ ] A complete setup on Windows.
- [ ] The setup's progress counts every long step: the translator and the runtime (`patches/ps2-native-recomp-zzzzzzzzzzzzz-setup-counts-everything.patch`, after WRC: Rally Evolved Recomp `e34ac73`), the opening played unseen and the vector programs (`scripts/Warm-Stage.py`, after Initial D Recomp `7733ea5`). After five seconds without news every finished step is reported. Before, the runtime took 111 to 205 s in four setups while the line still said "Translating the program of the game".
  - [x] Unit tests, those of the unseen steps on Linux and Windows.
  - [x] A complete setup of `5fb4f5c` on Linux with two compile jobs, 1,441 s on a busy server: 234 lines, never backwards, no pause longer than 18.9 s. The count of the graphics programs left out those of the opening there and ended at 137 of 184; it has them now.
- [ ] On Linux and macOS a closed setup leaves no compiler behind (`scripts/Together.py` from the first WRC's Recomp, `e7a758f`, unchanged): `AppRun` starts its two long parts through it.
  - [x] Unit tests on Linux: a killed setup, a part that ends by the broken pipe, the time limit of the unseen steps.
  - [x] The finished files on Linux: `AppRun` of the tar.gz killed while it built the translator and the runtime, played the opening and compiled the graphics programs, and the AppImage while it built the runtime. None of their programs was left. Not tried on a Mac.
- [ ] A second start while the game runs is refused (after TOCA Race Driver 3 Recomp, `8438146`). It opened a game without a memory card. A start while another one still prepares the game says so on Windows.
  - [x] Unit tests: on Linux with a held lock; on Windows 11 with the lock file held as the game holds it, for both ways of starting. A lock file that a crash left behind stops nothing.
  - [x] With the real game on Linux: the second start ends with code 3 and the message, the first game goes on. The finished EXE under Wine does the same with a small program in the game's place, lets a start without saving in, and starts again once the game has ended.
- [x] An earlier build that was not published because of the fault with marked files: the finished files from GitHub, built from `359444f` in [run 52608086213](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52608086213), on Linux with the disc `SLUS-20721` 1.00 (29 December 2026).
  - Checksums of all six files. The AppImage, the tar.gz and the macOS ZIP hold the files of the commit with all 77 patches. The DMG was not opened.
  - A complete setup from an empty folder in 1,213 s on a busy server: 206 progress lines, never backwards, no pause longer than 21 s. 182 graphics and 25 physics programs are ready. The AppImage and the tar.gz start.
  - The update over the public 1.0.2 in 998 s, its longest pause 32 s: memory card, keys, settings and quick saves stay as they were, the old build folder goes, and a quick save of 1.0.2 loads in a window on an NVIDIA card.
  - A race, saving, loading the card of 1.0.2 and loading its quick save, against the recordings of the finished 1.0.2: all 412 compared pictures, the sound and the card are the same, and no graphics program was compiled while playing.
  - The internal resolution changed in the F1 menu during a race on an NVIDIA card: 0.5 s with the other scales prepared. With `PS2_PREWARM_STANDARD=0`, which leaves them out as `202290c` does under FXC, the first change to a scale took 4.4 to 4.5 s, a later one 0.5 s. Direct3D 12 with FXC itself was not run.
  - A start with each of the launcher's settings, 61 starts, three beside each other.
  - The Windows EXE under Wine takes the disc, refuses another game's disc and a file that is no disc image, and begins the setup.
  - Left out: another game's disc and a shortened image in the Linux setup, because the disc check has not changed since 1.0.2. Not tried: going on after an interrupted setup, a complete setup on Windows, a Mac, the other three editions.

## Version 1.0.2

Published on 29 December 2026 from `837a1f5`, built in [run 52476461548](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52476461548). The six public files have the checksums of the ones checked here.

- [x] The finished files from GitHub, built from `837a1f5`, on Linux with the disc `SLUS-20721` 1.00 (29 December 2026). `202290c`, which skips unused shaders under Direct3D 12's old compiler, is not in them and has not had this check.
  - Checksums of all six files. The AppImage, the tar.gz and the macOS ZIP hold the files of the commit with all 75 patches. The DMG was not opened.
  - A complete setup from an empty folder in 906 s, starts of the AppImage and the tar.gz; another game's disc and an image that ends too early are refused.
  - The update over 1.0.1 in 766 s: memory card, keys, settings and quick saves stay as they were, the old build folder goes, and a quick save of 1.0.1 loads in a window on an NVIDIA card.
  - The same pictures, sound and memory cards as v1.0.0, byte for byte: a race (198 pictures), saving (86), loading (108), a race from a quick save (20).
  - The sound scenes, and the AppImage without a sound system.
  - A start for each of the 61 choices of RecompLauncher's settings, 60 on an NVIDIA card and one with software drawing.
  - The EXE under Wine: takes the disc, refuses another game and a file that is no disc, begins the setup. A small program stood in for the game.
  - Not done: the interruption of this version's setup, a complete setup on Windows, a Mac.
- [ ] A setup that was closed while it unpacked wgpu-native no longer blocks every later one (`patches/ps2-native-recomp-zzzzzzzzzz-setup-complete-downloads.patch`, from Drift 2 Recomp).
  - The fault, with the published 1.0.1 for Linux: stopped with 4 of 52 MB unpacked, the next start fails while linking after 14.5 minutes, the one after it again after 24 s. Only a fresh build folder helped there. Windows has the same check in its script; the fault was not provoked there.
  - [x] The repair, on Linux (30 December 2026): the stuck build folder of 1.0.1 with its 4 of 52 MB and this patch added. The next normal start noticed the half library, fetched it whole, finished the setup in 118 s, and the game started.
  - Open: the same interruption with the finished files of this version, and an update over a stuck 1.0.1, on Linux and Windows. An update over a sound 1.0.1 passed on Linux.
- [x] The sound comes back after its device was lost (`patches/ps2-native-recomp-zzzzzzzzzzz-sound-device-back.patch`, from Kaido Racer Recomp `eacab98`).
  - [x] On Linux, in a race in a window with a sound server of its own: killed and started again, the server has the game's sound again within two seconds, without the patch never. Frozen for five seconds, or with its device removed beside a second one, the sound goes on with and without the patch. That was on a build that also held changes which are not in this version.
  - [x] 15 pictures of a race are the same with and without the patch, at 1x and at 2x.
  - [x] The same scenes with the runner of a complete setup of `40ebed6`: killed, the sound is back within a second of the server's return; frozen and removed as before. The pictures at 1x and 2x are the same as without the patch.
  - [x] Closing the game while an attempt to open a device still ran could crash: SDL was taken down under the helper thread. Seen under Wine without a sound driver with the patch as of `40ebed6`, in 11 of 12 closings; with the change in none of 12. Now SDL stays up then, and never two attempts run at once. `ps2sounddevicetest` finds both faults in the earlier form.
  - [x] The scenes again with the runner of a complete setup of `9df4135`, which holds this change: same results. On the busy server four of them reached the time limit of the test before their last picture.
  - [ ] A real headset, on any system.
- [x] The game starts without a usable sound driver (`patches/ps2-native-recomp-zzzzzzzzzzz-sound-driver.patch`, from Battle Gear 3 Recomp `c58e2d3`). Without the patch it ends after a second, seen on Linux without any sound server.
  - [x] On Linux without any sound server, in a window: 1,500 pictures of a race with the runner of that setup, and 900 pictures from the AppImage: with `--direct`, without it, and after "Play" in the settings window. When a sound server appears later, the game's sound arrives there within two seconds, from the AppImage too.
  - [x] The Windows game, built with the installer's tools under Wine, 600 pictures from power-on in a window: with a driver name that SDL does not know it ends at once without the patch and runs with it. With Wine's own drivers switched off it runs with and without the patch.
  - [ ] A real Windows PC without a sound device.
- [x] The game keeps its speed without a sound device (`patches/ps2-native-recomp-zzzzzzzzzzz-sound-silent-clock.patch`, from Battle Gear 3 Recomp `1156b53`): light scenes such as menus could run a few percent too fast. With sound nothing changes. Test: `ps2frameclocktest`, with made-up time; passed. Not measured in the game.
- [x] The Windows game starts when the launcher leaves an input handle that Windows cannot pass on ("[WinError 50] The request is not supported", reported by a player for two sibling ports, not for this game). `scripts/test_starts.py` on Windows 11: with such a handle, and with a number that belongs to nothing (error 6), the start as it was fails and the new one runs. A small program stood in for the game.
- [x] Complete Linux setups in an empty folder on a busy server: `40ebed6` in 1,428 s and `9df4135` in 832 s, the first with 66 lines of progress, never backwards; each with two starts with `--direct` and a second setup of 1 to 3 s. After `9df4135` only texts changed.
- [x] The runner of that setup against the one of v1.0.0, whose game sources v1.0.1 kept: the same pictures, sound and memory cards, byte for byte, in a race from power-on (198 pictures), saving (86), loading that save (108) and a race continued from a quick save of the old version (20).
- [ ] Known gap, named in the README of that version: setup prepares the vector programs only for SLUS-20721 1.00. See 1.0.3 above.
- [ ] Setup shows each download and the steps of the build (`patches/ps2-native-recomp-zzzzzzzzzz-setup-progress.patch`, from Drift 2 Recomp). The compile jobs follow the processor's threads and the memory. Unit tests: eight computers from 1 to 125 GB, unknown threads or memory, a given number stays, the progress never goes back on Linux, there also in a complete setup. Open: a complete setup on Windows.

- [x] Slow starts on Linux with an NVIDIA card (Vulkan): the driver can lose the fast way into the card's memory, and the game then showed about one picture a second until it was started again (3 of 59 starts with v0.1.21, 1 of 60 with 1.0.0, two at a time on a busy server). The game now measures its uploads and changes over to ordinary memory by itself (`patches/ps2-native-recomp-zzzzzzzzz-host-uploads.patch`, from Battle Gear 3 Recomp).
  - With the fault imitated from the start, for textures only (both at 1x and 2x) and later in the race (1x), it changes over and finishes. With the change forbidden it stays slow.
  - The 15 race pictures of every variant are the same as in 1.0.0, at 1x and 2x.
  - 24 normal starts, four at a time: none slow, none changed over, all 360 pictures the same as in 1.0.0. That is too few to show how much rarer slow starts are: the real fault did not come up in these runs.
- [x] A disc image that ends before the game does is refused with a clear message, whichever file is cut. The real disc passes, also without its empty `DUMMY.BIN`. After a finding by João Alano in [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp) (`516e58a`); no code taken.
- [x] Alarms that the game's sound and controller drivers cancel are forgotten at once (`patches/ps2-native-recomp-zzzzzzzzzz-alarm-cancel.patch`, from Kaido Racer Recomp with a corrected test). They were kept for ever before, which makes a driver that cancels one in every picture slower and slower and its quick saves larger. After a finding and its correction by João Alano in [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp) (`3254ddb`, MIT).
  - `ps2alarmtest`: after 10,000 cancelled alarms the saved state holds 140 bytes instead of 202,160, and 1,000 more pairs take 0.1 ms instead of 150 ms. It fails without the patch.
  - The 15 race pictures at 1x and 2x and 40 pictures from power-on, with the controller and with a virtual wheel, are the same as before the patch.
  - This game shows no gain in those 3,000 pictures: its quick saves were as large as before the patch.
- [x] A voice's level is worked out for the moment the game asks for it (`patches/ps2-native-recomp-zzzzzzzzzz-spu2-start-level.patch`, from Tourist Trophy Recomp `9ab1e10`; two places moved to fit). A driver that finds 0 right after the start takes the sound for ended and starts it again and again.
  - `ps2soundstarttest`: 0 of 16,184 checks fail with the patch, 12,380 without it.
  - This game does not have the fault: 25 seconds of a race (at 1x and 2x) and 9,000 pictures from power-on give the same pictures, the same number of cycles and the same sound, byte for byte, with and without the patch.

## Version 1.0.0

The checks used the American disc (SLUS-20721) on Linux, with the runner of a complete setup.

- [x] The faster VU0 sums (`b5b1ac7`): `scripts/check_vu0_add.py` passes, and 54 pictures from power-on to the Monaco start are the same as in v0.1.21.
- [x] The later VU0 flags (`4be5bcb`): `scripts/check_vu0_add.py` passes on the whole patch stack.
- [x] The finished files, built from `f96028c` in [run 52183254977](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52183254977), checked on 28 December 2026:
  - All five checksums are right. The AppImage and the tarball hold the files of the commit, and the EXE in the ZIP is the single EXE.
  - The EXE under Wine takes the real disc, refuses the disc of another game and a file that is no disc, and begins the setup. The game itself was a stand-in window there.
  - A complete Linux setup in an empty folder (696 s on a busy server), two starts, and a second setup of 3 s.
  - The update over the published v0.1.21 (586 s): saved game, changed keys, settings and quick save stay as they were, and the old build folder goes. The new version loads the saved game and the quick save.
  - With the VU0 flags, all 226 pictures compared are the same as in v0.1.21: from power-on into a race at Monaco, and on the way through saving a game. The memory cards are the same too.
  - 61 starts, one with each choice of each launcher setting and two with changed keys. The hint about F1, looked at in the window.
- [x] Speed against v0.1.21: the same place in a race needs about the same number of processor instructions. On a server with other heavy work, some starts stay at about one picture a second to their end: 3 of 59 with v0.1.21, 1 of 60 with v1.0.0. This is an older fault. Its cause is not known.
- [x] This game does not pause when controller 1 is lost, not even with port 1 empty for 300 frames: the lap time runs on. The starts set `PS2_PAD_EMPTY=0`, so the game never sees the port empty. With that, all 75 pictures of a race that loses the controller for a second are the same as in v0.1.21.
- [x] The pad test of the final sources with native SDL2: 192 checks classic, 185 with the trigger layout, 22 for the wheel, 148 for the list of layouts, none failed. With the `sdl2-compat` of the setup's own tools, "game stops the motors" fails for the test's virtual controllers only.
- [x] Two controllers of one model that only the list knows, connected in the same frame, join as players 1 and 2 in the running game.
- [x] Source folders named after their patches, on Linux: setup over the folder of a v0.1.21 setup (540 s on a busy server), the old folder removed, other folders, links, memory card, keys and settings left as they were, two starts with `--direct`, a second setup of 2 s.
- [x] The same on Windows: `scripts/Test-WindowsUpdate.ps1` passes in Windows PowerShell 5.1, and the EXE under Wine finds the new folder.
- [x] The start window of the EXE under Wine opens the keys and gamepad page, and the game gets the list of layouts. The game was a stand-in window.
- [x] The end of setup on Linux, with a game built before: when the preparation of the code caches runs out of time or is killed, setup ends with 0 and says so, the old folders go and the game starts. When it leaves no game, setup fails and keeps the old folders. A normal preparation ends with "Ready to play" (87 s; the last relink was left out, it is in the complete setups above). The same three endings of the Windows step in PowerShell 5.1.
- [x] A computer without a usable graphics card, on Linux in a window: without any driver, with a software driver (lavapipe), with the same asked for by name, and with a controller connected at the same moment, the processor draws and the note names the cause. The seven pictures compared are the same as those of the older runner without a driver. The note goes after 12 s, with a picture every second for 40 s; when a controller's message comes in between, it returns for the rest of its time. `PS2_GPU_SOFTWARE_ADAPTER=1` takes the software driver again. With an NVIDIA card nothing changes: no note, seven of seven pictures the same.
- [x] The game's own controller page and a try of every button in the menus and in a race. In the standard layout only the left stick steers, Cross and Square are throttle and brake, L2 and R2 change gear, Circle is the handbrake, R1 changes the view, L1 looks back, the D-pad changes the display at the lower left. In the menus only the D-pad moves. Triangle, Select, L3, R3 and the right stick do nothing in a race.
- [x] The new default keys, pressed as real keys in the window: each gives the button it should. Esc (Start and Triangle together) pauses and goes on in a race and goes back one step in the Arcade, Options and Racing Life menus. An untouched `keys.ini` of v0.1.21 gets the new keys, one with a changed key stays byte for byte, and one line written by RecompLauncher before the first start counts together with the new keys.
- [x] "F1: menu and quit" at the start, looked at in 1280x720 and 640x480: once, for five seconds, clear of the texts below it. Not with `PS2_START_HINT=0`.
- [x] Sounds are not started again and again, as they were in the port of Tourist Trophy: 0 to 14 starts a second in 35 seconds of a race at Monaco, 17 to 43 in the five seconds before the start with spinning wheels, 0 to 4 in the menus. The game itself repeats sounds there every three pictures, never closer, and at full level.
- [x] A slow second leaves its line in the log, with the graphics card and without one.
- [ ] Driving with the new keys by hand.
- [ ] The start without a usable graphics card on Windows with Microsoft's Basic Render Driver. Only Enthusia's runner with this patch was started there; the crash itself was not reproduced. Without a usable card, the preparation of the code caches took longer than its limit of 900 s on a busy server, before and after this change. Setup then says so and finishes.
- [ ] Real controllers. The whole setup on a real Windows PC. The game on a Mac: its package is built and passes the checks on GitHub.

## Release v0.1.21

Published on 26 December 2026 from `7b39344`, built in [run 52002305533](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52002305533). The checks used the American disc (SLUS-20721).

- [x] The finished EXE under Wine: it accepts the right disc, refuses another game and a file of zeros, holds the files of the commit, and starts the setup. The game was a stand-in window.
- [x] A complete setup on Linux without a compiler of the computer's own, and one with only the programs of SteamOS and without `ar`. Two starts with `--direct` after each. v0.1.20 and the first candidate refused the first of them.
- [x] The update over the folder that v0.1.20 leaves behind: the memory card, keys and settings stayed as they were, and the game found the save.
- [x] The update of the patched sources on Windows: from all 21 earlier releases replayed with git, from v0.1.20 and v0.1.12 also in Windows PowerShell 5.1. A candidate that had changed a released patch would have stopped with "Could not apply". It was found before publishing.
- [x] 98 pictures from power-on to the Monaco start are the same as in v0.1.20.
- [x] The finished AppImage: a start with pictures up to the load menu, and two starts with `--direct`.
- [ ] The whole setup and the game on a real Windows PC. Anything on a Mac. A real controller without a known layout.

## Launcher Features in RecompLauncher

RecompLauncher counts four features since December 2026. v0.1.21 adds the last one, "Straight to Game" (`"opens": "game"`).

- [x] The Developer Hub card on 27 December 2026 at 07:20: v0.1.21 with 4 of 4 Launcher Features, none missing.
