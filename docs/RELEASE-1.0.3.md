### Changes since v1.0.2

On Windows, the first setup stopped at the build tools with a message about a "network location" when the EXE came straight from a browser, because Windows marks such files. This affected every version from 0.1.20 to 1.0.2. It works now, and you do not need to unblock the file.

Setup now prepares the graphics and physics programs of every scene, for every disc edition it accepts. It reads them out of the boot program on your own disc. Until now it prepared only those of the first race on the American disc, and other scenes could stutter or stand still for a moment the first time. Setup takes a few minutes longer for this. I could only test it with the American disc (SLUS-20721). If it finds nothing on the European, Japanese or Asian disc, the game compiles its programs while you play, as before.

Setup now shows what it is doing in its long steps as well. The line could stand still for minutes while files were compiled or the opening was played unseen, which looked like a hang.

On a slow computer the setup now waits as long as the compiler needs, up to 45 minutes. Until now it stopped waiting after 90 seconds and could end with "Cache preparation failed".

A second start while the game is running is refused with a message. Until now it opened a second game without a memory card, so nothing played there could be saved. On Linux, closing the setup now ends the compilers too.

On Windows, when only the EXE is ended, for example in the Task Manager, the setup or the game behind it now ends too. Until now it went on unseen. A game that is ended this way gets no time to finish a save.

On Windows, when Direct3D 12 uses the older FXC shader compiler, startup now skips shaders for unused resolutions. Switching to another scale manually for the first time may take longer. Auto still prepares its fallback to 1×. DXC, Vulkan and Metal keep their existing behavior.

**Known limit:** the setup does not work yet in a folder with square brackets in its path, such as `Games [PS2]`. Please choose another folder.
