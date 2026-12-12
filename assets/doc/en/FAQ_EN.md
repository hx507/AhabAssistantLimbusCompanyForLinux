<div align="center">

# FAQ

[简体中文](/assets/doc/zh/FAQ.md) | **English**

[*README*](README_EN.md) | [*How To Use*](How_to_use_EN.md)

</div>

---

Q: Infinity is stuck on the crafting module interface

A: Turn off “Experimental Features” at the bottom of Settings, then check AALC's “Game Language” setting and make sure it matches the game.

If it still does not work, check whether you changed the game's image quality, enabled monitor HDR, modified the game font, or use other mods (such as battle voice bubbles).

---

Q: After a battle ends, the script does not click the page and takes a while to exit

A: You selected an announcer with a very long voice line. Turn off the option to wait for the announcer's voice at the bottom of the basic settings.

---

Q: Why does the script crash immediately after starting?

A: Check whether you use a translation module or other mods; disable them and try again. On Linux, also verify gamescope and KDE Plasma are working and check `logs/debugLog.log`.

---

Q: Why does it stop in battle? Why don't P / Enter respond?

A: Make sure the game window has input focus and check your keyboard layout/IME. Under Wayland + gamescope, global hotkeys may be limited; prefer the AALC GUI start/pause/stop buttons.

---

Q: Can I still use the keyboard/mouse, or switch to another window while it runs?

A: The recommended Linux setup is gamescope background mode: the game runs in gamescope's nested X11 and AALC injects input inside that display without taking desktop focus. Without gamescope it falls back to foreground mode, which focuses the game before input. See [Linux Usage](How_to_use_EN.md#linux-usage).

---

Q: I'm stuck on a screen / something is never recognized

A: Check whether night mode/color temperature is enabled; screenshots and OCR are sensitive to color changes. See [this issue](https://github.com/KIYI671/AhabAssistantLimbusCompany/issues/70).

---

Q: A theme pack wiped my team. Can I prevent entering it?

A: Yes, configure the [theme-pack weights](/assets/doc/en/README_EN.md#theme-pack-weights).

---

Q: AALC does not automatically select the highest EXP/Thread Luxcavation

A: AALC only selects the highest Luxcavation you have already cleared. Clear the highest level manually in-game first.

---

Q: GitHub is inaccessible / image resource sync is slow

A: On Linux, the image resource `Auto` source prefers GitHub and falls back to Gitee. If GitHub is unreachable, switch the image resource source to Gitee in Settings. Update the program with `git pull`.

---

## Linux

Q: I see “checking resource source Gitee failed” at startup. Is that a problem?

A: It is a non-fatal warning. AALC automatically falls back to GitHub. On Linux, the `Auto` source prefers GitHub and falls back to Gitee. If GitHub is also unavailable, switch the image resource source in Settings.

---

Q: Linux background mode does not work, or the game is brought to the foreground when input is sent.

A: True background input requires the game to run inside gamescope/Xephyr (a nested X11 display). Check that Steam launch options use gamescope. If the game runs directly on the desktop XWayland display, select **Foreground** input mode instead.

---

Q: gamescope screenshots fail or are always black.

A: gamescope screenshots use KDE/KWin ScreenShot2. Use KDE Plasma, do not minimize the gamescope window, and keep the outer window reasonably large. If it still fails, try fullscreen or resize the outer window.

---

Q: Resource sync wants to delete 87 images (Schemacraft/pass assets).

A: The remote image-resource manifest may be older than the app repository; exact-mirror sync deletes local-only images. If you still need them, cancel the prompt or disable “Image resource auto sync” in Settings. If they were already deleted, restore them with `git checkout -- assets/images`.

---

Q: Linux says 7z is missing / resource archive extraction fails.

A: Install system 7-Zip, for example `sudo zypper install 7zip` on openSUSE or `sudo apt install 7zip` on Debian/Ubuntu. On Linux, `utils/archive_7z.py` uses system `7z`/`7za`/`7zr`.

---

Q: How do I update AALC on Linux?

A: Auto-update is disabled on Linux. Run `git pull` to update the source, then `uv sync --frozen` again. Image resource sync is separate and does not update the program code.

---

Q: Can I use MuMu or BlueStacks on Linux?

A: No. The MuMu/BlueStacks integrations are Windows-only; Linux keeps only the generic ADB simulator option.

---

Q: Linux hotkeys (Ctrl+Q / Alt+P / Alt+R) sometimes do not work.

A: Global hotkeys are limited under Wayland, especially when the game runs in gamescope. Use the AALC GUI start/pause/stop buttons instead.
