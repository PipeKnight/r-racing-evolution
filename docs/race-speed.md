# Race speed and internal resolution

## Check the active mode

1. After an update, let setup refresh the runner. Start the same single-player race twice. Use **Internal resolution → Native PS2 (1x)** first, then **2x**. Keep the same camera, window size, display and VSync setting for both passes. Skip Auto for this comparison.
2. In windowed mode check the title during driving. Read the actual render size alongside the speed. For example, 2x at Motegi on SLUS-20721 shows 1024x896 even in a 3440x1440 window. The display scales this image to the selected aspect. A larger window by itself only changes output size.
3. Look at moving cars, track edges and fencing. Text and other low-resolution artwork can stay soft. For more horizontal scenery select **Picture format → Wide race camera (fit window)** separately.
4. If you see 30 FPS, note the track, camera, game mode, scale, approximate location and which counter reported it. Compare the time it takes the lap timer to advance ten seconds to a stopwatch. In the launcher report include the short video summary if present. Remove personal paths before sharing any local log.

For a fixed-scale comparison on Windows, keep your normal disc and data arguments and add `--wide-camera --window-size 1680x720 --render-scale 1`, then change the last argument to `2`. F1 changes take effect after closing the menu. Auto can fall back to 1x and stays there for the session.

## Reading the counters

The runner uses a guest timing target of 60 Hz for NTSC and 50 Hz for PAL. Its window counter measures guest display updates. It cannot count unique animation poses or confirm the monitor presents every update. Changing the guest clock can change race speed, so a PAL disc must retain its own timing unless a separate conversion has been verified.

The new diagnostic build adds the target to the window title and records approximately one sample per second. It excludes the first interval, observed F1 menu activity and scale changes. In Windows prepared mode the bounded console summary groups samples by observed scale and retains the most recent resolution per scale. For example, `refresh-2x=1024x896/59.9of60Hz/n=12` means 12 samples at 2x, with a median of 59.9 updates per second against a 60 Hz target. Long logs contribute only the head and tail. Loading and in-game pauses can affect a sample. Check individual intervals when investigating a hitch.

## Motegi check on Windows

Tested with NTSC SLUS-20721, RTX 4070, Direct3D 12 and a 3440x1440 window. The runner replayed identical input from a private race checkpoint. Separate image captures at guest updates 6300 and 6780 showed lap times 1.500 and 9.500 seconds.

| Mode | Wall time over 480 intervals without capture | Updates per second |
| --- | ---: | ---: |
| 4:3 at 1x | 8.005 s | 59.96 |
| Wide at 1x | 8.002 s | 59.99 |
| Wide at 2x | 7.998 s | 60.01 |

To distinguish field alternation from scene changes, a local probe counted perspective-textured triangles with nonconstant depth before rasterization. For each update it hashed the last vertex depth of each triangle in draw order and compared depth histograms independently of vertical screen position. The sequence changed on all 480 transitions at each setting. In the two wide runs the median fraction of unmatched depth samples was 86.8% and 86.9% across even and odd transitions. This supports 60 distinct scene updates per second during this race segment. Physics steps, monitor scanout and all other game modes remain unmeasured.

Separate captures of update 6556 measured 512x448, 1024x896, 1536x1344 and 2048x1792 at fixed 1x through 4x. At 2x, in the left trackside area (native x 0–184, y 150–304), 14,502 adjacent horizontal pixel pairs inside the native pixel grid differed by more than ten levels in at least one channel. Simple pixel doubling would give zero. This check covers the raw rendered picture before window scaling. Recording images can slow the race, so measure speed separately.

## Open PAL check

The reported SLES-52309 session provided a path to the runner log without timing samples. Repeat the comparisons on that disc and GPU before drawing conclusions. A PAL 60 Hz option would require independent checks of timer, car speed, opponents, audio and input with unchanged elapsed time. No alternate clock is enabled here.
