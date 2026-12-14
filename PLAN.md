# Acceptance checklist

- [x] Read the US PS2 boot configuration and locate the executable and data on the supplied DVD.
- [ ] Build a native runner with an empty setup directory and reuse it after restart.
- [ ] Check video playback, menu navigation, race graphics, engine sound and radio messages.
- [x] Complete a Racing Life race.
- [ ] Check the rival pressure meter and an opponent's response.
- [x] Save the result to a private card, quit and verify progress in a fresh process.
- [x] Exercise partial and full trigger pressure, release and simultaneous digital input in the pad backend.
- [ ] Verify acceleration and braking in game with classic controls and racing triggers.
- [ ] Compare cold and warm runs at 1x and 2x, including frame stalls.
- [ ] Check the portable EXE, Easy Setup ZIP, AppImage and tarball. Exclude all disc content and saves.
- [ ] Publish verified builds and submit the release to RecompLauncher.

## Windows reference run

The SLUS-20721 v1.00 disc produced 216 translation units. On a GeForce RTX 4070 with Direct3D 12, the runner played the opening animation and reached Racing Life → New Game at field 3300. This run made no card writes. The SDL virtual controller test passed 62 classic and 64 racing checks on the patched runtime. Physical controls and the game's interpretation of both axes still need verification.

The EXE extracted from the Easy Setup ZIP recognized the reference disc and rejected the Sega Rally 2006 disc. The test reused the local toolchain. The [first packaging check](https://github.com/PipeKnight/r-racing-evolution/actions/runs/49256338901) passed on Windows and Linux including provenance attestation. Packaging tests do not run the game.

A second run with Vulkan reached the De Tomaso Pantera Cup at Twin Ring Motegi. At 1x, the game recorded lap one in 1:48.040 using scripted Cross input without steering. This checks lap counting only. At 2x, a virtual SDL controller steered, applied RT at 254, released it, applied LT at 254 until reverse engaged, and then used RT at 127 and 254. The engine and music were audible in the 18-second game mix. The capture took 168 seconds with audio stretching disabled. The device ran dry repeatedly. Real-time playback and physical controller response still need checking.

With an empty runtime cache and the existing build tools, Windows Easy Setup completed 6,600 fields on a disposable card. Direct launch at 2x loaded 36 VU programs from 11 files and ran 600 fields. No player saves were used.

The GitHub Actions Windows package identified the disc from an extraction directory with spaces. Its EXE matched the standalone download byte for byte. In the 1x Direct3D 12 steering check, scripted stick input reduced the first lap to 1:29.132. Both the steering and 2x trigger checks used a local checkpoint. Neither substitutes for loading a race result from the virtual memory card.

## Motegi result and cold restart

The Pantera completed three laps and the replay and reward screens opened. Lap two took 1:25.464. Finishing awarded 3,948 RP and raised the balance from 300,000 to 303,948. This was a finish without a chapter win. The test used the checkpoint from the first lap to repeat steering inputs and a post-finish checkpoint to test the menus.

To save, return to Main Menu, choose Save/Load, then Save Game. Use only a blank test card when prompted to format. The game reported "Save completed". A new process with no checkpoint selected Load Game, slot one and Yes. Event Challenge displayed 303,948 RP. A separate cold run using Continue reopened Chapter 1 at the Pantera setup. Starting New Game instead showed the initial 300,000 RP.

The 1x Direct3D 12 window test on the RTX 4070 produced 12 seconds of game sound in 45.58 seconds on a busy Windows host. Treat full-speed play and uninterrupted sound as open issues. This was a short test with a simulated audio device, not a benchmark of an idle machine.
