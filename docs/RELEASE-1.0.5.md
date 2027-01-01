<!-- Draft, not published. Number and date are open. Before publishing: take out what the check did not confirm, and this comment. -->
### Changes since v1.0.4

You can now set up a steering wheel inside the game. Press **F6** or open **F1 → Steering wheel**. The page has a line for everything you can do in this game: steering, accelerator, brake, both gears, hand brake, camera, rear view, pause and the menus. It asks for all of them in turn, or only for the one you choose. Until now only a few buttons could be put on the wheel, and you could not change gear with it.

The wheel does not have to stand straight while you set it up. A gear lever that stays in gear or a wheel that does not turn back by itself is no problem either. Your old settings are kept, and if their middle was a little off to one side, the game corrects it. If you plug in a wheel while another controller layout is chosen, the game tells you. I could only test all this with a virtual wheel, so I am glad about every report from a real one.

The F1 menu is easier to read in small windows, and its settings are sorted into three pages: **Display settings**, **Sound** and **More settings**.

The game no longer makes you wait again and again after a setup that was interrupted. If the setup was closed or failed while it played the opening, every later start of the EXE or AppImage repeated that step without a word, which could take a quarter of an hour. Now the game starts right away and prepares the rest while you play. Starts through RecompLauncher never had this problem.

The setup no longer gives up on slow computers while it is still working. Until now some steps were stopped after a fixed time. Now a step ends early only when nothing new has happened for an hour. If you close the setup, it keeps the graphics programs it has finished.

A hard disk that is slow for a moment stops picture and sound less often, because the game now reads ahead from the disc image. The first read after a jump to another place can still make you wait.

If you choose **Auto** as the internal resolution, the game no longer drops to 1x just because it is still compiling graphics programs. Until now it took the slow moments for a slow graphics card and stayed at 1x until you closed it.

If you switch to another window while you hold a trigger, a button or the stick, the game now lets go of them. Until now the car could drive on by itself. Back in the game, let go of the buttons once and press them again.

I tested this version with the American disc on Linux. On Windows I could only test the setup with a made-up disc, not with a real one. I could not play the game on a Mac, and I could not test the European, Japanese and Asian discs.
