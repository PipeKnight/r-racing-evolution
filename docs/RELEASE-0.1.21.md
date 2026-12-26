**[Portable Windows x64 EXE](https://github.com/PipeKnight/r-racing-evolution/releases/download/v0.1.21/RRacingRecomp-Windows-x64.exe)**

[RecompLauncher Easy Setup ZIP](https://github.com/PipeKnight/r-racing-evolution/releases/download/v0.1.21/RRacingRecomp-v0.1.21-Windows-x64.zip) · [Linux x64 AppImage](https://github.com/PipeKnight/r-racing-evolution/releases/download/v0.1.21/RRacingRecomp-v0.1.21-Linux-x64.AppImage) · [Linux x64 tar.gz](https://github.com/PipeKnight/r-racing-evolution/releases/download/v0.1.21/RRacingRecomp-v0.1.21-Linux-x64.tar.gz) · [macOS Apple Silicon DMG](https://github.com/PipeKnight/r-racing-evolution/releases/download/v0.1.21/RRacingRecomp-v0.1.21-macOS-arm64.dmg)

Use your own PlayStation 2 disc image. Keep the existing data folder and saves when updating. Setup runs once more after the update, because the game program has changed.

**RecompLauncher players:** please check the game's settings once after updating. Choices made there in earlier versions are not carried over.

## Changes

**All settings before the start.** Everything in the F1 menu can now be chosen before the game runs, and it is saved in one place. F1 shows what you chose before the start, and the next start shows what you changed in F1.

- **Windows:** the window that asks for the disc lists the settings. **Change keys...** opens the keyboard and gamepad pages once the first setup is done. Your display mode and picture format are kept.
- **Linux and macOS:** the F1 menu opens before the game. Choose **Play** to start.
- **RecompLauncher:** the game's page now has all settings, the keyboard keys included.
- F1 now remembers the display mode and the 6× and 8× resolutions too.

**Camera distance.** The camera behind the car can stand farther back. **Standard** is the game's own view, about 5.4 m behind the car. **Farther** is 7.3 m and **Farthest** is 9.2 m. The setting changes at once in F1 and works together with the wide race camera. The driver's view, looking back and replays stay as they are.

**Controllers without a known layout.** Some controllers were ignored without a message, for example an 8BitDo pad in its D-input mode on Windows. Such a controller now joins when you press a button on it, and gets the usual layout for its shape. The picture says which player it is. If buttons are mixed up, swap them in F1 under **Change keys**. A steering wheel still needs **Controller layout → Wheel and pedals**, and the picture now says so.

**No empty console window on Windows.** When RecompLauncher starts the game, the black console window no longer stays open beside it. It may still flash for a moment.

**Saving.** After a save, the memory card is now copied in small steps instead of all at once. This can remove a short hitch on slower computers.

**Linux.** In v0.1.20, the first start from RecompLauncher after the setup could stop with "Linux tools are missing, outdated or damaged". This is fixed, and the update repairs an affected installation by itself. The setup also works on systems without `ar` and the other binutils programs now.

## Checks and limitations

Automated runs on Linux used the American disc (SLUS-20721). With the standard camera, 230 pictures from Motegi, Monaco and Waterbridge are identical to the previous build. The farthest camera was checked in short drives on ten courses. Frame rates were not measured.

On Linux, the full setup ran from the disc in an empty folder and as an update over v0.1.20. The memory card, keys and settings stayed as they were.

The Windows start window was tested under Wine. The console window was also checked under Wine, with a stand-in for the game. The new settings have not been tried on a real Windows PC or a Mac. The controller change was tested with virtual controllers, not with a real one.

[GitHub Actions](https://github.com/PipeKnight/r-racing-evolution/actions/runs/52002305533) built the packages and tested their launchers on all three platforms. [SHA-256 checksums](https://github.com/PipeKnight/r-racing-evolution/releases/download/v0.1.21/SHA256SUMS) are included.

On Apple Silicon, install the Xcode command line tools and Homebrew under `/opt/homebrew`, then run `brew install bash coreutils gnu-sed cmake ninja sdl2 pkgconf python`. The app uses ad hoc signing without Apple notarization.
