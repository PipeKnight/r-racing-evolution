# Acceptance checklist

## Windows and distribution

- [x] Inspect the reference PS2 disc by boot configuration, executable and data layout.
- [x] Build with the installed toolchain, prepare an empty runtime cache and launch a new process.
- [x] Check the opening, menus, race graphics, engine and music on Windows.
- [x] Test partial pressure, full pressure, release and simultaneous digital input in the pad backend.
- [x] Verify acceleration and braking with virtual SDL triggers and scripted classic Cross/Square input.
- [x] Finish a race and check persistent progress on a separate cold boot using the memory card.
- [x] Test first play after preparation at 1x and 2x and repeat both with a real audio device.
- [x] Verify Windows EXE and Easy Setup ZIP equivalence and check the Linux packaging workflow.
- [x] Run both v0.1.0 Linux packages under Ubuntu 24.04 WSL2 and inspect the local disc.
- [x] Publish [v0.1.0](https://github.com/PipeKnight/r-racing-evolution/releases/tag/v0.1.0) and submit it to RecompLauncher. The form acknowledged receipt on 14 December 2026. Catalog approval is separate.

## Remaining checks

- [ ] Repeat first-time installation on a machine without the toolchain.
- [ ] Play with a physical controller using both layouts.
- [ ] Test Linux AppImage and tarball gameplay on a real Linux desktop.
- [ ] Observe the rival pressure meter and an opponent's response.

## Windows reference run

The SLUS-20721 v1.00 disc produced 216 translation units. On a GeForce RTX 4070 with Direct3D 12, the runner played the opening animation and reached Racing Life → New Game at field 3300. This run made no card writes. The SDL virtual controller test passed 62 classic and 64 racing checks on the patched runtime. The later trigger check used a virtual controller.

The EXE extracted from the Easy Setup ZIP recognized the reference disc and rejected the Sega Rally 2006 disc. The test reused the local toolchain. The [first packaging check](https://github.com/PipeKnight/r-racing-evolution/actions/runs/49256338901) passed on Windows and Linux including provenance attestation. Packaging tests do not run the game.

A second run with Vulkan reached the De Tomaso Pantera Cup at Twin Ring Motegi. At 1x, the game recorded lap one in 1:48.040 using scripted Cross input without steering. This checks lap counting only. At 2x, a virtual SDL controller steered, applied RT at 254, released it, applied LT at 254 until reverse engaged, and then used RT at 127 and 254. The engine and music were audible in the 18-second game mix. The capture took 168 seconds with audio stretching disabled. The device ran dry repeatedly. See the separate real-time test below.

With an empty runtime cache and the existing build tools, Windows Easy Setup completed 6,600 fields on a disposable card. Direct launch at 2x loaded 36 VU programs from 11 files and ran 600 fields. No player saves were used.

The GitHub Actions Windows package identified the disc from an extraction directory with spaces. Its EXE matched the standalone download byte for byte. In the 1x Direct3D 12 steering check, scripted stick input reduced the first lap to 1:29.132. Both the steering and 2x trigger checks used a local checkpoint. Neither substitutes for loading a race result from the virtual memory card.

## Motegi result and cold restart

The Pantera completed three laps and the replay and reward screens opened. Lap two took 1:25.464. Finishing awarded 3,948 RP and raised the balance from 300,000 to 303,948. This was a finish without a chapter win. The test used the checkpoint from the first lap to repeat steering inputs and a post-finish checkpoint to test the menus.

To save, return to Main Menu, choose Save/Load, then Save Game. Use only a blank test card when prompted to format. The game reported "Save completed". A new process with no checkpoint selected Load Game, slot one and Yes. Event Challenge displayed 303,948 RP. A separate cold run using Continue reopened Chapter 1 at the Pantera setup. Starting New Game instead showed the initial 300,000 RP.

The 1x Direct3D 12 window test on the RTX 4070 produced 12 seconds of game sound in 45.58 seconds on a busy Windows host. This was a short test with a simulated audio device, not a benchmark of an idle machine.

## Development build after v0.1.0

Windows Easy Setup started with an empty EE/VU cache and the existing compiler and native build directories. The warm-up used a temporary card. It compiled 12 VU0 programs and cached 38 VU1 programs. The 2x direct launch ran for 600 fields in a new process. The local recordings and resulting executable stay on the player's PC. Other disc revisions skip automated input and retain live compilation.

### Windows timing on 14 December 2026

Host with Core i7-12700, GeForce RTX 4070, Direct3D 12 and a 48 kHz stereo WASAPI device. The normal sound stretcher was enabled. Each short run started a new process from the same in-race checkpoint, with the prepared cache and a scripted virtual controller. Frame capture was off during timing. All four runs had zero audio underruns and zero dropped samples. No interval exceeded 50 ms.

| Render scale | Wall seconds for 12 s of audio | p95 ms | Max ms |
| --- | ---: | ---: | ---: |
| 1x | 11.91 | 16.72 | 16.85 |
| 2x | 11.93 | 16.75 | 26.11 |
| 1x repeat | 11.97 | 16.76 | 25.22 |
| 2x repeat | 11.90 | 16.72 | 25.67 |

The long 1x run started at a first-lap checkpoint and continued to the reward screen. Across refreshes 7502 through 21600, the runner averaged 60.00 refreshes/s with a p95 of 16.71 ms, p99 of 16.72 ms and maximum of 17.01 ms. No audio underrun was reported while driving. The reward screen showed 303,948 RP again. The process produced 275.20 seconds of sound in 275.29 seconds. Its sole underrun was 0.11 seconds at refresh 24001 immediately after the post-race diagnostic snapshot. No samples were dropped.

A separate 2x run from boot through the opening straight played 123.36 seconds of game sound in 123.40 seconds without underruns or dropped samples. The radio, engine and music were audible. In the scripted classic control check, Cross accelerated the Pantera to 81 mph and Square slowed it to a stop and engaged reverse. A separate 600-field VU0 verification compared at least 1,500,000 calls with the interpreter and reported zero mismatches.

These are refresh timings on one host. Background load, frame capture and the sound driver varied between earlier runs. The tests do not isolate the speedup from compilation alone.

To reproduce the measurement, set PS2_FRAME_LOG to a new absolute file path before launching the prepared runner. Record one run per file. Keep the corresponding runner log and exit normally so the device counters are flushed. Run the following in the repository, adjusting the filenames and inclusive range for your session.

```powershell
python scripts/race_metrics.py frames.csv runner.log --first 7502 --last 21600
```

The audio summary covers the entire process. Check the reported underrun frames against menu transitions and diagnostic captures before attributing a dropout to racing.

The [development packaging check](https://github.com/PipeKnight/r-racing-evolution/actions/runs/49321853879) passed on Windows and Linux and generated provenance attestations. The submitted v0.1.0 downloads remain unchanged.

In Chapter 1, three steering variations brought the Pantera directly behind another car while being lapped. The other driver's radio text was visible, but these brief encounters did not demonstrate a pressure bar or an AI mistake. Repeat with a sustained chase for position on the same lap.
