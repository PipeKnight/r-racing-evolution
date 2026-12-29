### Changes since v1.0.2

Setup now prepares the graphics and physics programs of every scene, for every disc edition it accepts. It reads them out of the boot program on your own disc. Until now it prepared only those of the first race on the American disc, and other scenes could stutter or stand still for a moment the first time. Setup takes a few minutes longer for this. I could only test it with the American disc (SLUS-20721). If it finds nothing on the European, Japanese or Asian disc, the game compiles its programs while you play, as before.

Setup now shows what it is doing in its long steps as well. The line could stand still for minutes while files were compiled or the opening was played unseen, which looked like a hang.

A second start while the game is running is refused with a message. Until now it opened a second game without a memory card, so nothing played there could be saved. On Linux and macOS, closing the setup now ends the compilers too.

On Windows, when Direct3D 12 uses the older FXC shader compiler, startup now skips shaders for unused resolutions. Switching to another scale manually for the first time may take longer. Auto still prepares its fallback to 1×. DXC, Vulkan and Metal keep their existing behavior.
