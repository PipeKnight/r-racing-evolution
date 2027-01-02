# R: Racing Evolution Recomp

## Settings before the start

Every setting of the F1 menu can be chosen before the game runs. All of them are saved in one file, `keys.ini` in the data folder, so the start window, RecompLauncher and F1 always show the same choice.

- **Windows:** the window that asks for the disc lists the settings. **Change keys...** opens the keyboard and gamepad pages once the first setup is done.
- **Linux and macOS:** the same menu as F1 opens before the game. It works with keyboard, mouse and controller. Choose **Play** to start. On Linux it opens when you start the AppImage without options, or with `--settings`.
- **RecompLauncher:** the settings on the game's page change the same file, the keyboard keys included.
- **In the game:** press **F1**. **Display settings**, **Sound** and **More settings** hold the rest. Most of them count from the next start; a line that says **at once** changes the running game.

To go straight to the game, select **Skip this window next time** on Windows, or set **More settings → Window before the start** to Skip. To see it again, hold **Shift** while opening the EXE or set it back to Show in F1. On Windows it also returns when the disc image has moved.

A setting on the command line counts for that start only and is not saved. `--help` lists all of them, for example `--camera-distance farther --look soft`.

## Camera distance

**Camera distance** moves the camera behind the car back: **Standard** is the game's own view, **Farther** and **Farthest** show more of the road around the car. In metres behind the car that is about 5.4, 7.3 and 9.2. It changes at once under **F1 → Display settings** and works together with the wide race camera. The driver's view, the replays and looking back stay as they are. Checked on the American disc (SLUS-20721).

## After v1.0.4

**F1 → Steering wheel**, also on **F6**, sets up a wheel in the picture instead of the window's title, so it works in full screen too. It has a line for everything you can do in this game, asks for all of them in turn or for one, and shows what each line uses. Until now only L1, R1, Circle, Cross and Start could be put on the wheel: gears could not be changed and the menus not be used with it. Your old settings are read. The page comes from Enthusia Professional Racing Recomp and is described in the [wheel guide](docs/wheel.md). The page also goes on with a gear lever that stays in gear, an axis that never rests or a wheel that does not turn back by itself, and when a wheel is plugged in while another controller layout is chosen, the game says so and F6 leads to the choice. It was tested with a virtual wheel only, not with a real one. The steering counts from the middle of the wheel's axis, wherever the wheel stood when it was set up, and older settings with a shifted middle are straightened; this comes from Enthusia Professional Racing Recomp (`d873c79`).

The F1 menu has bigger letters in small windows, and its settings stand on three pages now. **Display settings** has the display mode (F11 as before), window size, VSync, less input lag, the speed display, the camera distance and **Reset picture filters**. **Sound** has the mix headroom. The rest is under **More settings**. All of them work as before.

If the setup was closed or failed while it played the opening of the game unseen, every later start of the EXE or AppImage did that again before the game came, until it had once run to its end. That could take a quarter of an hour, and nothing on the screen said so. Now the game starts at once and compiles the rest while you play. `--prepare` or the setup in RecompLauncher prepares it again.

The game's disc image is read beside the game now. A hard disk that is slow for a moment stops picture and sound less often; the first read at a new place still waits. `PS2_DISC_BESIDE=0` turns this off.

On a slow computer the setup no longer stops preparing the game after a fixed time. It stops a step only when nothing new has happened for an hour, and a setup that was closed keeps the graphics programs it has finished.

**Auto** as the internal resolution takes no notice of pictures during which graphics programs are still being compiled. Until now it took them for a slow graphics card and went from 2x to 1x for the rest of the run. The change comes from my TOCA Race Driver 3 port (`61414bf`) by way of WRC II Extreme.

A window in the background lets go of the controller and the wheel. Until now a trigger that was held while switching to another window stayed pressed in the game. The change comes from my engine [ps2nr](https://github.com/PipeKnight/ps2nr) (`672bd3e`, MIT).

While the window is minimized, the computer may turn the screen off. Until now the game kept it awake as long as it ran. The change comes from ps2nr (`221f85b`).

On Windows the game's files can no longer go into the folder of another of my games or into a folder inside it, where they would be deleted together with that game. The rule comes from ps2nr (`b0b2f75`).

## Changes in v1.0.4

**Racing Triggers** and **Wheel and pedals** now give you a gradual throttle and brake on the American disc (SLUS-20721 version 1.00): a light press is a little throttle, a full press is full throttle. Until now both worked as switches, because the game only listens to the pressure after ANALOG was chosen under **Options → Controller → Accelerator/Brakes**. These two layouts now make that choice for you each time they are used, and the whole travel of the pedal is spread over the range the game answers to. The game's own options page still shows your earlier choice. **Classic** stays as it was. The way to spread the travel comes from Enthusia Professional Racing Recomp.

On the European, Japanese and Asian discs, choose an ANALOG entry with Cross and Square on that page yourself. I could not test those discs.

On Windows you can choose where the game's files go. The start window shows the folder and the free space of the drive, and **Change...** picks another one before the setup. Without a change everything goes next to the EXE, as before. If the game is set up already, the same button moves it: memory card, keys, quick saves and logs are copied and compared first, and only then the old folder is deleted. Nothing is moved while the game or its setup runs.

Less is left behind after the setup. The files that only the build needed are deleted: on Windows more than 600 MB of tools and the files of the build, on Linux about 250 MB. The game starts once without a window before anything goes for good, and if it does not run without them, they stay. On Windows the setup also kept a second name for your disc image, so deleting the image did not free its space. That name goes too. When the Linux setup has to install its tools again, for example after you moved the folder, the old set is deleted once the new one is checked and in place. An update that builds the game again downloads the tools once more on Windows, about 286 MB.

On macOS 14.4 and later the threads of the game wake each other at once. Until now a thread without work slept for a millisecond and then looked again.

Two new settings, both off at first: **Less input lag** lets no picture wait to be drawn, so a press shows sooner, but it can cost speed on slow computers. **Show speed** writes the pictures a second into the corner of the window, now / full. You find them in RecompLauncher, in the window before the start and under **F1 → More settings**, where they work at once. For one start: `--less-lag on`, `--show-speed on`.

The setup plays the opening of the game unseen and gives it 15 minutes. A computer that needs longer now still gets the graphics and physics programs of all scenes prepared. Until now they were left out as well.

When you close the game while it still compiles something, the compilers now end with it on Linux and macOS, also after a crash. Until now they went on until their work was done and slowed down whatever you did next.

The setup now also works in a folder with square brackets in its path, such as `Games [PS2]`. Until now the build tools did not recognise their own compiler there, and the setup stopped.

## Changes in v1.0.3

On Windows, the first setup stopped at the build tools with a message about a "network location" when the EXE came straight from a browser, because Windows marks such files. This affected every version from 0.1.20 to 1.0.2. It works now, and you do not need to unblock the file.

Setup now prepares the graphics and physics programs of every scene, for every disc edition it accepts. It reads them out of the boot program on your own disc. Until now it prepared only those of the first race on the American disc, and other scenes could stutter or stand still for a moment the first time. Setup takes a few minutes longer for this. I could only test it with the American disc (SLUS-20721). If it finds nothing on the European, Japanese or Asian disc, the game compiles its programs while you play, as before.

Setup now shows what it is doing in its long steps as well. The line could stand still for minutes while files were compiled or the opening was played unseen, which looked like a hang.

On a slow computer the setup now waits as long as the compiler needs, up to 45 minutes. Until now it stopped waiting after 90 seconds and could end with "Cache preparation failed".

A second start while the game is running is refused with a message. Until now it opened a second game without a memory card, so nothing played there could be saved. On Linux, closing the setup now ends the compilers too.

On Windows, when only the EXE is ended, for example in the Task Manager, the setup or the game behind it now ends too. Until now it went on unseen. A game that is ended this way gets no time to finish a save.

On Windows, when Direct3D 12 uses the older FXC shader compiler, startup now skips shaders for unused resolutions. Switching to another scale manually for the first time may take longer. Auto still prepares its fallback to 1×. DXC, Vulkan and Metal keep their existing behavior.

## Changes in v1.0.2

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v1.0.2)

If the first setup was closed at the wrong moment, while it unpacked the graphics library, every later setup failed. Setup now unpacks each library beside its place and moves it there only when it is complete, and this version starts with a fresh build folder, away from the damaged one. Your disc and saves are not touched.

Setup now shows what it is doing: which tool it downloads, and which step of the build it is at. It starts one compiler for each processor thread and at most one for every 2 GB of memory, up to eight. Until now it always started eight, on most computers. Downloaded libraries are kept for the next version.

On Windows, the game could fail to start from RecompLauncher with the message "[WinError 50] The request is not supported". It now starts there.

A disc image that ends too early, for example after an interrupted copy, is refused with a clear message.

On Linux with an NVIDIA card, the game could now and then stay at about one picture a second until it was started again. The game now measures how fast its pictures reach the card and changes over to another way by itself. The real fault never came up in the test runs of this version; the change was tested only with an imitated one.

When the sound device goes away while you play, for example a headset that switches off or a sound system that restarts, the game goes on and the sound comes back by itself. Until now it stayed silent until the next start. The fix comes from Kaido Racer Recomp, after a report and a correction by João Alano in [gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp) (MIT, commit `32001af`; no code taken).

The game now starts without a working sound driver, for example on Linux without a sound server. Until now it closed after a second. It plays without sound then, and the sound starts when a device appears.

## Changes in v1.0.1

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v1.0.1)

On Apple Silicon, the new macOS ZIP puts the RecompLauncher profile next to the app. It tells the launcher which app to open for setup and play, so it can find the memory cards in the managed data folder. The DMG remains available for standalone installs. Existing save filenames and locations are unchanged.

## Changes in v1.0.0

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v1.0.0) · [Release notes](docs/RELEASE-1.0.0.md)

The keyboard has new default keys, made for driving. W A S D drive, and the brake is no longer on the mouse. The table is under [Controls and display](#controls-and-display). If you have changed keys, your `keys.ini` stays as it is. Otherwise the new keys replace the old ones at the next start.

At the start the game says for five seconds how to leave it: **F1: menu and quit**.

When the game is too slow, the log now says how busy the processor was and how long the game waited for the graphics card.

A controller that comes back after an empty battery or a loose cable belongs to the same player as before. A message says whose controller is gone or back. The last line under **F1 → Change keys → Gamepad buttons**, Controllers, lets the players swap.

More controllers get the right button layout by themselves. If the game does not know a model, it now asks the community's list before it uses the usual layout for the pad's shape.

Setup builds each version in a folder of its own and removes the ones of older versions when the new one is ready. Updates no longer pile up on the disk, and an update can no longer fail over the files of the version before. If the new build fails, the old files are still there. Your disc and saves are not in these folders.

If setup cannot prepare the code caches, for example on a slow or busy PC, it still finishes and says so. The game then compiles during the first launch. Until now setup said "Ready to play" in that case, or stopped with an error if the preparation itself was closed.

The game no longer picks a graphics card that is only simulated, such as Microsoft's Basic Render Driver. Another game with the same choice crashed there at the start, on a PC whose graphics chip has neither Direct3D 12 nor Vulkan. Now the processor draws the picture, and a note on the screen names the cause. That is usually too slow to play.

## Changes in v0.1.21

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.21) · [Release notes](docs/RELEASE-0.1.21.md)

All settings of the F1 menu can be chosen before the start, and the camera behind the car can stand farther back. After a save, the memory card is copied in small steps instead of all at once, which can remove a short hitch on slower computers. A controller without a known layout, such as an 8BitDo pad in its D-input mode on Windows, now joins when you press a button on it. On Windows, no empty console window stays beside the game when RecompLauncher starts it. On Linux, the first start from RecompLauncher after the setup no longer stops with a message about damaged tools, and the setup works without binutils. Setup runs once more after the update. RecompLauncher players should check their settings once, because earlier choices there are not carried over.

## Changes in v0.1.20

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.20)

Windows now checks the installed build tools before use. If direct launch detects damage, run setup again to restore the affected tools from verified archives. The portable Linux SDK now checks installed files and compiler wrappers. Run `--prepare` once after updating to refresh an older SDK. Your disc and saves stay in place.

## Changes in v0.1.19

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.19)

The audio queue can now keep playing through a brief stall even when the game is already below full speed. This reduces short gaps in the sound. Sustained slowdowns can still interrupt playback.

Edge smoothing takes the output pixel footprint into account when reducing the image size.

On Windows, choose **Skip this screen next time** in the portable disc picker. Hold **Shift** when opening the EXE to change settings or select another disc. If the image moves, the picker opens again.

## Changes in v0.1.18

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.18)

The runtime now handles common linear transfers and repeated row fills more efficiently. New optional audio diagnostics distinguish inactive voices from voices running at zero register volume. These changes do not guarantee higher frame rates. The standalone Windows disc picker now remembers fullscreen or windowed mode and the race camera, 16:9 request or original 4:3 setting. A standalone play launch with --disc uses these preferences, initially fullscreen with a wide race camera. Explicit display flags override the defaults. Managed and direct launches keep their own settings.

## Changes in v0.1.17

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.17)

At 2× and higher, small indexed HUD sprites that shrink their source textures can keep fine strokes inside each pixel. This does not replace the original fonts. Native-scale GPU readback now shares a submission with preceding draws when possible. The desktop runtime also gains stereo voice diagnostics. Manual resolution changes can reuse shader pipelines at 1× through 4×. The VU0 compiler now handles more local subroutine calls.

## Changes in v0.1.16

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.16)

Choose 6× Ultra or 8× Extreme for higher internal resolution. The new road and mip filtering options help tune texture detail at a distance. The renderer checks GPU limits, warms up shaders and can return to 1× if a high scale fails. Windows setup also checks and repairs cached launcher files.

## Changes in v0.1.15

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.15)

Windows launch reports now show brief drops in refresh rate and how long audio playback needed tempo correction. With optional hitch tracing enabled, the report separates event polling, graphics submission and presentation delays. Linux and macOS now prepare a separate copy of the runtime sources per revision so setup can reuse a previous installation without applying overlapping patches twice.

## Changes in v0.1.14

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.14)

Windows setup and direct play now restore a missing libwinpthread-1.dll from the local toolchain for runners built with RetroAchievements. The repair retries brief file locks. Diagnostic logs capture graphics stalls and audio interruptions. Keep your existing data folder and saves when updating.

## Changes in v0.1.13

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.13)

Windows setup can now start the game when the player data path contains square brackets, such as `Games [PS2]`. Keep the existing data folder and saves. No folder rename is required.

## Changes in v0.1.12

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.12)

Press **F10** in the game window to sign in to RetroAchievements in Casual mode. **Shift+F10** signs out. Use an in-game memory card to continue. Loading a save state disables achievements until restart. The client is optional and requires a recognized disc and an active set. [Setup and limitations](https://github.com/PipeKnight/r-racing-evolution/blob/v0.1.12/docs/retroachievements.md). No active achievement set was confirmed for this game.

Low Spec and state restores now finish mipmap shader compilation before the first frame to avoid an in-race stall. Startup can take longer.

Windows setup handles longer installation paths.

## Changes in v0.1.11

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.11)

The runtime compiler now receives the camera header when a new part of the game loads. This prevents a missing `ps2/wide.hpp` error that could stop a race even with the standard camera. Run setup again after updating to rebuild the runner. Keep your saves.

Open **F1 → Change keys → Gamepad buttons** to swap any two face buttons, shoulder buttons or stick clicks. The layout is saved across restarts. The quick menu keeps its original controls so you can always undo a swap. Classic and Racing Triggers both support the new layout. Analog pressure now rounds to the nearest byte. Full trigger travel now reaches 255 on the tested SDL controller.

Windows setup now recovers from interrupted extraction of the runtime sources.

## Changes in v0.1.10

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.10)

Open **F1 → Change keys → Gamepad buttons** to swap any two face buttons, shoulder buttons or stick clicks. The layout is saved across restarts. The quick menu keeps its original controls so you can always undo a swap. Classic and Racing Triggers both support the new layout. Analog pressure now rounds to the nearest byte. Full trigger travel now reaches 255 on the tested SDL controller.

Windows setup now recovers from interrupted extraction of the runtime sources.

## Perspective texture filtering

Use Auto for dynamic scaling or Low Spec for reduced GPU load. For a fixed scale, choose 1× through 4×, **6× Ultra** (--render-scale 6) or **8× Extreme** (--render-scale 8). They reserve 576 MiB and 1024 MiB respectively for scale-dependent buffers, in addition to normal graphics memory. If the device rejects that reservation, the game starts at 1× or keeps the previous scale during play. A successful allocation does not guarantee full speed. Try 4× if the game clock slows down.

Starting at 6× or 8× prepares both high-scale shader sets and a return to 1× when the device supports them. Set `PS2_PREWARM_ULTRA=0` to prepare only the selected scale for a shorter startup. Set `PS2_PREWARM_ULTRA=1` to prepare both high scales when starting at a fixed 1×–4×. Live switches can still pause during graphics memory transfers.

If the graphics driver rejects a built-in shader during validation, the game skips further attempts at that scale until you restart. A failed memory allocation can be retried in the same session.

In builds made from this checkout, try `--road-filter 2` or `--road-filter 4` to sample distant road textures along their projected major axis. Use `--road-filter off` to restore original sampling. These options work independently of internal resolution. They can affect other perspective textures and increase GPU load. The default is off.

Use `--mip-filter guest` for the game's own mip settings, `base` for level zero or `blend` to interpolate existing levels. The last option has no effect on a surface with only a base texture.

## Changes in v0.1.9

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.9)

Choose **Low Spec (1x, fewer workers)** or **Low Spec (1x, single core)** under Internal resolution. On Windows and Linux you can also use `--render-scale low-spec` or `--render-scale low-spec-single`. Both limit background work and default to a 640 x 480 window unless you choose another size or fullscreen. Game effects and timing stay enabled. Compare with Native 1x on the same course. The single-core option combines drawing and game logic on one thread. Use it only if it improves frame times on your computer.

## Changes in v0.1.8

[Release files](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.8)

Download the Windows portable EXE or Easy Setup ZIP, Linux x64 AppImage or tarball, or the new macOS 15+ Apple Silicon DMG. Each package prepares the game from your own PS2 ISO.

Linux packages target x86-64. SteamOS gameplay is unverified. On macOS, install the Xcode command line tools and Homebrew under /opt/homebrew, then run `brew install bash coreutils gnu-sed cmake ninja sdl2 pkgconf python`. The app uses ad hoc signing without Apple notarization. CI checks the mounted app and launcher. A full race and save reload on a Mac still need testing.

## Changes in v0.1.7

Fix a VU1 compiler error in the previous release. Ordinary vector multiplies could emit two results with the same variable name, forcing the runtime to interpret the program. The exact SIMD path now runs only for instructions that request it. Install this build and let setup finish before playing.

## Changes in v0.1.6

The quick menu preserves buffered audio. The keyboard guide now shows the correct PS2 button labels. SDL presentation now overlaps drawing and downloads at high render scales. At 3x and 4x, eligible interlaced frames transfer half as many bytes while preserving every output row.

## Changes in v0.1.5

Windows setup retries a failed tar extraction of portable tools with .NET. A native build failure now saves the first detected error and up to 100 recent lines in logs/last-build-error.txt under your data folder. Remove personal paths before sharing it.

The window title now shows the guest refresh target. Windows launcher reports group measured refresh rates by internal render size. A refresh can repeat an animation frame.

## Window presentation

If the first few frames stall on Windows, try **Window presentation → SDL compatibility** in RecompLauncher or launch with `--presentation sdl`. The GPU still renders the game. SDL handles the final window copy, which can add overhead. Compare the same section at 1× first. Choose **Standard** or `--presentation standard` to return to direct presentation.

Use `--vsync auto` for the default, `--vsync on` to request synchronization or `--vsync off` to request immediate output. The display driver may override the request. This setting preserves the original game speed.

See [Race speed and internal resolution](docs/race-speed.md) for a fixed-scale comparison and timing checks.

## Changes in v0.1.4

### Wide race camera

In RecompLauncher choose **Picture format → Wide race camera (fit window)**. To see more of the track on both sides from the command line, run `RRacingRecomp-Windows-x64.exe --wide-camera --fullscreen`. For a window, try `--wide-camera --window-size 3440x1440`. Run normal setup once after upgrading before using `--direct`. The Linux launcher accepts `--wide-camera` too.

The camera follows the window from 4:3 through 32:9. Vertical framing stays the same and the racing HUD stays in the central 4:3 area. Scenes without a recognized perspective camera return to the original aspect. Omit the option for the original behavior. The older `--widescreen` option alone still changes presentation only. Choose `--render-scale 2` separately for more detail if your GPU can handle it.

Windows checks on SLUS-20721 covered the starts at Twin Ring Motegi, Green Field and Circuit de Monaco. The trackside video board now holds its last live image across alternating blank fields in wide mode. Other courses, regional editions and Linux gameplay still need verification.

The runner now writes a snapshot of the memory card in the background after 50 quiet frames. Normal exit waits for pending saves. Existing card files and backups keep their format. Set `PS2_CARD_TIMING=1` to log validation, backup and replacement times.

Open **F1 → Display settings → Reset picture filters** and confirm the reset to restore the default picture look and text filter. The picture look changes immediately. The text filter takes effect on restart. Launch overrides, resolution, fullscreen mode and controller bindings stay in place.

If loud sounds crackle, try **F1 → Sound → Mix headroom**. Start with 3 dB and raise it to 6, 9 or 12 dB if needed. Higher values make the whole mix quieter so peaks have more room before clipping. The change takes effect on resume and is saved as `mix_headroom_db` in `keys.ini`. Choose 0 dB for original volume. This setting cannot restore distortion in the original recording or prevent stalls.

The audio player can slow down sooner when a frame blocks sound production. It shortens the search for matching audio samples when the buffer is nearly empty and reduces the extra latency after a stall. This helps with brief interruptions. A long graphics or disk stall can still cause silence.

## Changes in v0.1.3

Auto Scale starts at 2x and can switch to 1x during play. The renderer prepares the 1x shaders at startup to reduce pauses. The F1 menu applies the final resolution choice when you finish adjusting it.

## Changes in v0.1.2

Setup checks the cached libraries again after a failed repair, including empty files. A manual graphics backend choice also applies to the preparation run. Choose **Wheel and pedals** in the controller layout and press F6 to calibrate. To choose a window size independently of internal resolution, try `--window-size 2560x1440` or `--window-size 3440x1440`. By default the original aspect ratio is preserved on ultrawide monitors. Prepare once after upgrading to rebuild the local runner. Motor output remains off by default. Virtual input and command tracing do not verify physical feedback.

The reference disc is SLUS-20721 version 1.00. Other editions are unverified.

Setup reads the game's graphics and physics programs out of the boot program on your own disc and prepares all of them, so that new scenes do not have to wait for the compiler. This makes the setup a few minutes longer. It works without fixed addresses, so it should also serve the European (SLES-52309), Japanese (SLPS-25300) and Asian (SCAJ-20048) editions, but I could only try it with the American disc. If the programs of another edition cannot be found, the game compiles its graphics programs while you play for the first time, as before, and runs its physics programs in a slower way.

This launcher builds a native executable from your own PlayStation 2 DVD image using [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp/tree/157e1781de61c1b338986a8f6350024838c048f1). It keeps the original game data on your disc. No game code, assets or memory cards are distributed.

See the [acceptance checklist](PLAN.md) for what has actually been tested. Identification checks SYSTEM.CNF, a PS2 executable and the game files. A recognized serial alone does not establish playability.

## Steering wheel and pedals

Choose **Wheel and pedals** under Controller layout or launch with
`--controller-layout wheel`. Press **F6** in the game or open **F1 → Steering wheel**.
See the [wheel guide](docs/wheel.md) for separate USB pedals, shared axes and testing.

## Windows

The game needs a graphics card with Direct3D 12 or Vulkan (Linux: Vulkan, macOS: Metal). Intel graphics of the 4th Core generation (2013, such as HD Graphics 4400) and older have neither on Windows. The game starts there too, but the processor has to draw the picture, and that is usually too slow to play.

Use the portable EXE or the Easy Setup ZIP in RecompLauncher. First setup downloads build tools and compiles locally. Use a writable directory and keep it when updating.

```powershell
.\RRacingRecomp-Windows-x64.exe --prepare --disc 'C:\Games\disc.iso'
.\RRacingRecomp-Windows-x64.exe --direct --disc 'C:\Games\disc.iso' --render-scale 1
```

The default data folder is RRacingRecompData next to the executable. It holds the memory card, keys, quick saves, logs, the build tools and the compiled game. On Windows the start window shows it, and **Change...** picks another folder or moves an existing installation there. A newer EXE in another folder finds the installation through the small file `RRacingRecompData.txt` in `%LOCALAPPDATA%`. Versions up to 1.0.3 did not write that file: put the new EXE next to the old one, or choose **Change...** and pick the folder with the old EXE. The path of the folder can have up to 90 characters.

`--move` moves the files without the start window, `--where` lists all places, and `--data-dir` names a folder for one start. Use the same data and setup directories for preparation and play. RecompLauncher chooses the folder itself.

## First race

Choose Racing Life, then New Game. In the first chapter, move down to Start Race to enter Twin Ring Motegi. Choose the visible menu item even if Free Practice is unavailable.

Easy Setup runs the opening sequence on a temporary memory card to cache VU1 programs. Starting with v0.1.1, setup also compiles supported VU0 programs on your machine. Setup may take longer the first time. If the optional compilation fails, setup keeps the previous executable and reports a warning. The opening sequence is played only for the tested disc revision. For every accepted edition setup also prepares the programs that it finds in the boot program. No ISO checksum is required. If the boot program changes, setup allocates a separate build directory. Repacked resources alone do not require a different runner.

## Checking the render size

After rebuilding the Windows runner from this source, check the window title during gameplay. The GPU path shows the active multiplier and the size of the image it generates before fitting it to the window. For example, `2x 1024x896` means the game supplied a 512 by 448 picture. The title samples the renderer about once a second. A brief transition can occur between samples.

The window dimensions, the picture aspect ratio and the internal render scale are independent. Changing the output size alone cannot widen the camera view. When reporting a display issue, include the title reading, the scene and whether you used Auto. Remove personal paths before sharing logs.

## Automatic render scale

Select **Auto (2x to 1x)** under render scale or pass `--render-scale auto` after preparing the updated runner. The GPU renderer starts at 2x and compiles the 1x shaders before gameplay. Startup takes longer. The output window and aspect ratio stay unchanged.

If the median refresh interval exceeds the original timing budget by more than 3% for two consecutive one-second windows, the renderer requests 1x for the rest of the session. A pause or interval above 100 ms resets the measurement. The test covers menus as well as racing. It measures timing, so CPU or storage delays can influence the decision. A lower scale cannot fix those delays.

Auto never writes the fallback into `keys.ini`. Choosing another resolution in F1 returns to manual control when you close the menu. Only the final choice takes effect. The first use of a new manual scale may still take time to compile shaders. Restart with Auto to try 2x again. For a fixed scale use `--render-scale 1` or `--render-scale 2`. This option does not change the default. The game may draw some HUD elements at a different internal resolution after the switch.

## VSync

Use the launcher setting or pass `--vsync auto`, `--vsync on` or `--vsync off`. Auto keeps the backend default. On requests FIFO presentation and Off requests Immediate, which can tear. If the surface does not offer a requested mode, the renderer logs the fallback. This setting leaves the game clock and sound pacing alone.

## Controls and display

| Keys | In a race | In the menus |
| --- | --- | --- |
| W, S | Throttle, brake | W chooses |
| A, D | Steer | |
| Arrow keys | The display at the lower left | Move |
| Space | Handbrake | |
| Q, E | Gear down, gear up | |
| C | Change view | |
| B | Look back | |
| Enter | Throttle | Choose |
| Esc | Pause and go on | Back |

The keys fit the standard layout in the game's own controller menu. There only the left stick steers, and Cross is the throttle and also chooses in every menu. So the arrow keys do not drive. **F1 → Change keys** changes them.

Classic is the default controller layout. The optional --controller-layout racing-triggers puts Cross on RT and Square on LT, which are throttle and brake in the game's standard controls. Both face buttons remain available. On the American disc (SLUS-20721 version 1.00) throttle and brake are gradual with this layout. On the other discs they work as switches until you choose an ANALOG entry with Cross and Square under Options, Controller, Accelerator/Brakes. Use --widescreen to request a 16:9 picture or --window-size 3840x2160 to change the output size independently of rendering resolution.

## Build

The [release workflow](.github/workflows/release-packages.yml) verifies the upstream archive and builds the Windows EXE, Easy Setup ZIP, Linux AppImage and tarball. Only the player's local setup step needs a disc.

## Low Spec settings

See [Low Spec and single-core settings](docs/low-spec.md) for the two optional CPU profiles and a comparison procedure.

## Controller layouts

The button layouts of controllers that SDL does not know come from the community's [SDL_GameControllerDB](https://github.com/mdqinc/SDL_GameControllerDB) at commit `70f82c2cf9390c3f0add552eb36b60d360c4f91d`, unchanged, under the [zlib licence](third_party/gamecontrollerdb/LICENSE).

## Gamepad button swaps

Open **F1 → Change keys → Gamepad buttons**. On a controller, hold Select (Back) and press Start to open the quick menu. Use the D-pad to highlight a physical button, press the bottom face button to select it, then do the same for the second button. The two PS2 actions trade places. For example, swapping Bottom and Right moves Cross to the right face button and Circle to the bottom one.

The right face button or Esc cancels an unfinished swap. **Restore gamepad buttons** asks for confirmation. The quick menu always uses the original controls, even if you swap Cross and Circle. The game's own menus use your swapped buttons.

The four face buttons, both shoulders and both stick clicks share one layout across both ports. The game stores the layout as `pad_buttons` in `keys.ini`. Keyboard bindings, wheel calibration, analog triggers, Start, Select, D-pad and stick axes stay independent. The classic and racing trigger presets still work. With racing triggers, pressing the newly assigned Cross or Square overrides the corresponding partial trigger until you release the digital button.

### Windows setup recovery

Setup checks the pinned backend archive before unpacking it in a temporary directory. If Windows tar fails, setup retries with .NET. A previously interrupted backend missing required files is moved aside as `incomplete-*` in the same setup folder once the replacement is ready. This recovery leaves your game image and saves in place.

The folder of the patched sources is named after the archive and all patches, `backend-` on Windows, `linux-backend-` and `mac-backend-` with twelve digits. Setup removes other folders with such a name once the new build is ready. Under a link it touches nothing.

[RetroAchievements sign-in and race startup](docs/retroachievements.md)
