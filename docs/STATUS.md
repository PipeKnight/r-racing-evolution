# Status

## Next version

Not released. The checks used the American disc (SLUS-20721) on Linux, with the runner of a complete setup.

- [x] The faster VU0 sums (`b5b1ac7`): `scripts/check_vu0_add.py` passes, and 54 pictures from power-on to the Monaco start are the same as in v0.1.21.
- [x] This game does not pause when controller 1 is lost, not even with port 1 empty for 300 frames: the lap time runs on. The starts set `PS2_PAD_EMPTY=0`, so the game never sees the port empty. With that, all 75 pictures of a race that loses the controller for a second are the same as in v0.1.21.
- [x] The update of the patched sources from v0.1.21, replayed with git.
- [x] The start window of the EXE under Wine opens the keys and gamepad page, and the game gets the list of layouts. The game was a stand-in window.
- [ ] Real controllers.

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

- [ ] Read the score of v0.1.21 on the Developer Hub card once RecompLauncher has taken the version.
