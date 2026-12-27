**Happy New Year!** 🎄

This is version 1.0.0 of my independent port of R: Racing Evolution, released on the same day as the new versions of all my other racing ports. Thank you to everyone who played, sent logs and told me what was broken. Many of the fixes in these games started with your reports.

1.0.0 doesn't mean finished. It's a new starting point, and I'll keep improving the games in the new year. Have a great 2027, and drive carefully, at least outside the game!

### What is new

- **A keyboard made for driving.** W A S D drive, Space is the handbrake, Q and E change gear. The brake is no longer on the mouse. If you have changed any keys, yours stay; otherwise the new ones replace the old ones at the next start. The table is below.
- **How to leave the game.** For five seconds at the start it says **F1: menu and quit**.
- **More controllers get the right buttons by themselves.** If the game does not know a model, it now asks a list that players keep together before it guesses.
- **A controller that comes back** after an empty battery or a loose cable belongs to the same player as before. A message says whose controller is gone or back. If two players want to swap, use the last line under **F1 → Change keys → Gamepad buttons**.
- **No usable graphics card:** the game needs Direct3D 12 or Vulkan, on a Mac Metal. On Windows it could pick a card that is only simulated, and another of my games crashed with one at the start. Now it starts, says so, and lets the processor draw the picture, which is usually too slow to play. Intel graphics of the 4th Core generation (2013) and older are such a case on Windows.
- **Setup finishes on slow or busy computers too.** If the last step, preparing the game's code, takes too long, setup now says so and still finishes. The game then compiles during the first launch.
- **Updates** no longer pile up on the disk, and one that fails leaves the old files in place.
- **For your reports:** when the game is too slow, the log now says how busy the processor was and how long the game waited for the graphics card.

### Start here

You need your own PlayStation 2 disc image as an ISO file, of the American edition `SLUS-20721`. I have not tried other editions.

Setup builds the game on your computer. On my test machine, busy with other work, that took 9 to 12 minutes; a slower PC needs longer.

- **Windows x64:** [download the portable EXE](https://github.com/PipeKnight/r-racing-evolution/releases/download/v1.0.0/RRacingRecomp-Windows-x64.exe), run it and choose the disc image. The [Easy Setup ZIP](https://github.com/PipeKnight/r-racing-evolution/releases/download/v1.0.0/RRacingRecomp-v1.0.0-Windows-x64.zip) is for RecompLauncher.
- **Linux x64:** [AppImage](https://github.com/PipeKnight/r-racing-evolution/releases/download/v1.0.0/RRacingRecomp-v1.0.0-Linux-x64.AppImage) or [tar.gz](https://github.com/PipeKnight/r-racing-evolution/releases/download/v1.0.0/RRacingRecomp-v1.0.0-Linux-x64.tar.gz).
- **Apple Silicon:** [DMG](https://github.com/PipeKnight/r-racing-evolution/releases/download/v1.0.0/RRacingRecomp-v1.0.0-macOS-arm64.dmg). Install the Xcode command line tools and Homebrew under `/opt/homebrew`, then run `brew install bash coreutils gnu-sed cmake ninja sdl2 pkgconf python`. The app is signed ad hoc, without Apple's notarization.

**Coming from an older version:** the setup builds the game once more, so keep the disc image at hand. Your memory card, keys and settings stay.

### Driving

| | Keyboard | Controller |
| --- | --- | --- |
| Throttle, brake | W and S | Cross and Square |
| Steer | A and D | Left stick |
| Handbrake | Space | Circle |
| Gear down, gear up | Q, E | L2, R2 |
| Change view | C | R1 |
| Look back | B | L1 |
| Display at the lower left | Arrow keys | D-pad |
| Pause | Esc | Start |
| Menu of this program: picture, keys, quit | F1 | Hold Select, then press Start |

In the menus, the arrow keys move, Enter chooses and Esc goes back. This is the standard layout of the game's own controller menu. The arrow keys do not drive, because the button for the throttle also chooses in every menu. **F1 → Change keys** changes the keys.

### What I tested

I tested with programs that press the buttons and compare pictures, on Linux.

- The new keys in the menus and in a race at Monaco.
- Starts with an NVIDIA card, without any graphics driver and with one that only imitates a card.
- A race that loses its controller for a moment, and two controllers of one model. The controllers were virtual.
- The pictures of the way to a race and of its start are the same as in v0.1.21.

### Known limits

- **Nobody has driven with the new keys by hand yet.** Please tell me how they feel.
- Not tried: the game on a real Windows PC with this version, a Mac, a Steam Deck, AMD and Intel graphics cards, real controllers and wheels.
- The buttons in the game's own texts are still those of the PlayStation controller.

If something is wrong, please [open an issue](https://github.com/PipeKnight/r-racing-evolution/issues) with your system, your graphics card and the log. Please do not post disc data.

I use AI coding tools to help implement and test the port.

[Setup and controls](https://github.com/PipeKnight/r-racing-evolution/blob/v1.0.0/README.md) · [What was tested](https://github.com/PipeKnight/r-racing-evolution/blob/v1.0.0/docs/STATUS.md) · [Checksums](https://github.com/PipeKnight/r-racing-evolution/releases/download/v1.0.0/SHA256SUMS)
