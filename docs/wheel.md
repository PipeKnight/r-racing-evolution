# Steering wheel and pedals

The optional **Wheel and pedals** layout reads raw SDL2 joystick axes on Windows and Linux.
It feeds a DualShock 2 on port 1. Steering uses the left stick. Gas and brake press Cross
and Square with pressure, spread over the range that the game answers to (2 to 88 of 255).
On the American disc (SLUS-20721 version 1.00) this layout also makes the game use that
pressure, so throttle and brake are gradual. On other discs choose an ANALOG entry with Cross
and Square under Options, Controller, Accelerator/Brakes; until then the pedals work as
switches. The game can apply its own steering assist. Keep the original in-game pad bindings for this mapping.

## First drive

1. Connect the wheel and any separate USB pedals before starting. Check that the OS sees
   them.
2. Select **Controller layout → Wheel and pedals** in RecompLauncher, in the window before
   the start or under **F1 → More settings** (it counts from the next start), or add
   `--controller-layout wheel` to the launch command.
3. Press **F6** in the game, or open **F1 → Steering wheel**. The game waits. The page has a
   line for each thing you can do in this game, and shows what the line uses and how far it
   is pressed. It works in full screen too.
4. Choose **Ask for all, one after the other** with Enter. Take hands and feet off for a moment,
   then do what the page asks: turn the wheel to the left and hold, turn it to the right and hold, press each
   pedal to the floor, then press the button, paddle or pedal for each line. The line shows what
   the game receives. Space leaves a line as it is, Esc stops. A gear lever that stays in gear,
   a wheel that does not turn back by itself or a pedal that is never quite still do no harm.
   The wheel need not stand straight: the steering always counts from the middle of its axis.
5. To change a single line, choose it with Enter. Delete empties it. If something is used
   twice, the line says so.
6. Close the page with F6 and release both pedals to enable driving. If the devices change
   while the page asks, it asks for the same line again.

If the game names your wheel and says "to steer with it press F6", the controller layout is
another one. F6 then leads to the choice. RecompLauncher and the game each remember a layout
of their own, so set it in the one that you start with.

The lines are those of the game's standard controls: accelerator, brake, gear up and down, hand
brake, change view, rear view, pause, OK and cancel for the menus, and the four directions, which
move in the menus and change the display while you drive. If you change buttons in the game's own
controller menu, the lines no longer fit. OK is Cross, the button of the accelerator, so in a race
it is full throttle.

Wheel mode reserves SDL joystick input for the wheel profile. Use **Classic** or **Racing
triggers** to play with a normal gamepad. Keyboard buttons remain available. A digital
Cross or Square overrides partial pedal pressure while held. A combined pedal axis can
only represent one direction at a time. Independent axes allow simultaneous inputs.

## Calibration and compatibility

Settings are stored in `wheel.ini` next to `keys.ini`. A file of an older version is read, and
older versions can read a new one: they use steering, pedals and the five buttons they know.
Close the game before editing. The line that starts with `wheel-v2` counts, by default
`wheel-v2 3 100`. The two numbers set the dead zone (0–20 percent) and steering travel at full
lock (25–100 percent). Try `wheel-v2 4 50` for a small center dead zone and full lock halfway
through the calibrated travel. The rows below it name the action, the device, the kind (`a` axis,
`b` button, `h` hat), its number, the rest position and the endpoint. Set the wheel up again after
changing drivers or swapping the order of identical devices. An invalid profile leaves the wheel
inactive. If the page says that it could not save, check write access to the settings directory.

For optional USB force feedback in source builds, see the section below.
Physical hardware compatibility still needs confirmation. When reporting results, include
the game and version, OS, wheel model, pedal connection, whether centering and both pedal
ranges work, and whether calibration survives a restart.

## Repeating the input test

Build the patched backend target `ps2padtest`. Run it three times with `PS2_PAD_PROFILE`
set to `classic`, `racing-triggers` and `wheel`. Keep physical gamepads idle.
The wheel suite attaches virtual SDL steering and pedal devices, goes through the page's
questions and reads the guest pad protocol. It checks inverted axes, dead zone, independent and
combined pedals, every line of the page, hats, lines that are changed alone, files of older
versions, release and disconnection. `ps2wheelpagetest` goes through the page with 16 kinds of
wheels and pedals, for example with a button that is always down. `PS2_WHEEL_ACTIONS` gives it the lines of this game, see
`WHEEL_ACTIONS` in `scripts/options.py`. It uses a temporary profile. This test does not measure
real hardware latency or force feedback.

## Optional force feedback (source builds)

R: Racing Evolution (SLUS-20721) recognized the virtual wheel. Two Windows
runs reached 7,180 frames with physical output disabled. A test runner varied
the USB reports at the virtual controller boundary, bypassing host calibration.
With the USB pedals released, pad Cross alone left the car stationary on the
grid. In the second run, USB gas changed from 0 to 130 at USB time 96 s and
255 at 100 s. Without the race Cross presses, the HUD showed 81 mph at frame
6,700 and 49 mph against the barrier at frame 7,160.

The menu reported -15 and +18 on opposite sides. Adjacent center samples
511 and 512 produced -7 and +2. The moving run included levels from -89 to
+118. A high level persisted at the barrier. This is a command trace and
does not isolate a collision effect. Keep physical output off for now.
Check neutral bias, stop behavior and the actual host pedal path separately
before testing the motor.

The normal wheel layout still works without USB emulation. No force is sent by default. This is a first
implementation for physical testing. I have not verified direction or strength on a
real wheel base.

1. Set up steering and both pedals with F6 as described above. Verify the input-only
   layout first. Use the keyboard in menus and keep the wheel centered.
2. Start the new build with the same wheel profile and `PS2_WHEEL_FFB=trace`. This
   connects a virtual Logitech Driving Force on PS2 USB port 1. It logs game output
   without opening a haptic device. Check the game log for `[wheel-usb]` and `FX`.
   The startup sweep should read `blocked`. During a stage, turn left and right and
   look for new signed levels. If nothing follows the sweep, report the log first.
3. To try the motor, exit the game. Limit torque in the wheel manufacturer's software,
   keep the emergency stop accessible and start at the lowest setting. The percentage
   controls the requested effect level. It does not specify torque in Nm.
4. Set `PS2_WHEEL_FFB=1` before restarting. In a stage, center the wheel, release both
   pedals, focus the window and press **F7**. The title shows the requested level.
   Turn slightly. If the wheel pulls away from center, press F7 to disarm and stop
   testing. Set `PS2_WHEEL_FFB_INVERT=1` before restarting to reverse the sign.
   Never change direction while the motor is active.
5. Press **F7** again to stop output. Loss of focus, calibration, device changes,
   Start, quick load and USB reset also disarm the motor. Resume with F7. A driver
   failure leaves the pad path available. Check the log for `[wheel]`.

For a Windows executable built from these sources, run both commands in the same PowerShell window.

```powershell
$env:PS2_WHEEL_FFB = 'trace'
.\RRacingRecomp-Windows-x64.exe --controller-layout wheel
```

On Linux, prefix the existing launch command with `PS2_WHEEL_FFB=trace` and pass
`--controller-layout wheel`. Only `trace` and integer percentages from 1 to 20
are accepted. Clear the variable or set it to `0` to restore input-only operation.
Keep this setting local to the game session.

### What the game controls

The pad path stays active for driving and menus. The USB device also receives steering
and pedal positions. The IOP processes the game's own USB transfer lists and decodes
the signed level of constant and variable Logitech forces, including slot play and
stop commands. The SDL host sends a short constant effect only to the calibrated
steering device. Separate pedals cannot be selected as the force target by pedal
movement. The driver must support SDL2 constant force. No vibration fallback,
automatic spring, friction, damper, clutch or H-pattern shifter is implemented.

The first ten seconds of USB polling after reset or stop-all are muted. Arming
ignores earlier commands. An effect lasts 80 ms and the host stops refreshing
a command after 200 ms without a new one. Games that only send changes may lose
sustained force. Test results on real hardware are still needed.

Design references include the [GT5 Recomp wheel command and host split](https://github.com/MormonFTP-hub/gt5-recomp/blob/main/GT5/patches/ps3recomp.patch)
and the [PCSX2 Driving Force protocol](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/USB/usb-pad/usb-pad-ff.cpp).
The PS2 transfer handling and SDL2 output here are specific to this backend.

### Repeating the feedback tests

With a patched backend in `$b`, a C++20 compiler and the project root as the
working directory, run the following in PowerShell. Adjust the SDL2 header directory
if using a system installation. Neither test sends force to hardware.

```powershell
clang++ -std=c++20 "-I$b/runtime/include" "-I$b/runtime/src/iop" scripts/Test-WheelFeedback.cpp -o local/test-feedback.exe
.\local\test-feedback.exe
clang++ -std=c++20 "-I$b/runtime/include" "-I$b/host" "-I$b/third_party/sdl2/include/SDL2" scripts/Test-WheelMotor.cpp -o local/test-motor.exe
.\local\test-motor.exe
```

### Virtual driving check

The R: Racing Evolution HUD went from 19 to 2 mph. The trace contained
11,647 post-start commands with levels from -99 to +44.

### Scope of the virtual tests

The Windows QA runner attached a virtual SDL2 steering device and a separate
two-axis pedal device inside the test process. The test supplied calibration,
substituted focus for the hidden window and used trace mode. No system
wheel driver was installed and the host motor stayed off. The signed levels
are game commands, not physical torque or a vendor compatibility rating.
A physical test must confirm discovery, calibration, direction, force level,
loss of focus and reconnect behavior on the actual driver.
