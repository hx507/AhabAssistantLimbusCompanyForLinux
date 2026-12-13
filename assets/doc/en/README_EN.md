<div align="center">

![image](../../logo/my_icon_256.png)

### AhabAssistantLimbusCompany — Linux

### FACE THE <font color= #ff0000>S</font><font color= #b40001>I</font><font color= #690001>N</font>,SAVE THE <font color=#ffd700>E</font><font color=#f8da39>.</font><font color=#f1dd72>G</font><font color=#eae0aa>.</font><font color= #e3e3e3>O</font>

---
<br>
<div>
    <a href="https://discord.gg/vUAw98cEVe">
        <img src="https://cdn.simpleicons.org/discord" alt="Discord" width="24" height="24">
    </a>
</div>
<div>
    <img alt="language" src="https://img.shields.io/badge/Language-Python-blue">
    <img alt="platform" src="https://img.shields.io/badge/platform-Linux-blue?style=flat-square&color=4096d8">
</div>

[简体中文](/README.md) | **English**

See the [FAQ](FAQ_EN.md) before asking for help.

</div>

---

This is the Linux port of [AALC (AhabAssistantLimbusCompany)](https://github.com/KIYI671/AhabAssistantLimbusCompany), an image/OCR-based automation helper for Limbus Company.

The Linux build runs the game through Steam/Proton and uses a **gamescope** nested X11 display for background screenshots and input. It does not steal desktop focus or move the real mouse.

You can download a Linux binary package from [GitHub Releases](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/releases), or run from source.

## Features

- **Daily automation**: EXP/Thread Luxcavation, daily/weekly rewards, mail
- **Lunacy to Enkephalin**: automatic conversion and module crafting
- **Mirror Dungeon automation**
  - Multiple teams and battle loops
  - Per-team E.G.O gift/status preferences
  - Weighted theme-pack selection
  - Route planning that prefers event nodes
- MAA-style GUI
- Multi-resolution game windows, including monitor-native and resized gamescope windows
- Optional after-run actions: close game, exit emulator/AALC, sleep/hibernate/lock/shutdown
- **Input humanization (experimental)**: randomized click offsets, action timing, mouse movement and drag paths; off by default

### Highlights

- Team selection by OCR name (keep default names like `TEAM #1`) or by index
- Weighted Mirror Dungeon theme-pack selection
- English (`EN`) and Simplified Chinese (`zh_cn`) game languages
- Custom Mirror Dungeon flow settings

See the [advanced settings guide](Custom_setting_EN.md).

---

## Requirements

- Linux x86_64
- Python 3.12+, [uv](https://docs.astral.sh/uv/) recommended
- Steam + Proton
- `gamescope` (background input)
- KDE Plasma (Wayland recommended; gamescope screenshots use KWin ScreenShot2)
- System `7z` for image resource sync (package name is usually `7zip` or `p7zip`)
- Optional: `notify-send` for desktop notifications

## Install and run

### Option 1: download the binary package (recommended)

Download the latest `AALC_*_linux_x86_64.tar.gz` from [GitHub Releases](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/releases):

```bash
tar -xzf AALC_*_linux_x86_64.tar.gz
cd AALC
./AALC
```

The `.tar.gz` archive opens directly in Ark and other archive managers. A smaller `.tar.zst` is also available, but requires `zstd`.

The package bundles Python, Qt and OCR dependencies. The system still needs `gamescope` and `7z`, and KDE Plasma is recommended for gamescope background screenshots. To upgrade, download the new release and replace the program directory; your configuration is preserved.

### Option 2: run from source

```bash
git clone https://github.com/hx507/AhabAssistantLimbusCompanyForLinux
cd AhabAssistantLimbusCompanyForLinux
uv sync --frozen
uv run main.py

# Update
git pull
uv sync --frozen
```

Or with pip:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Example Linux dependencies:

```bash
# openSUSE
sudo zypper install gamescope 7zip

# Debian/Ubuntu (package names may differ)
sudo apt install gamescope 7zip
```

## Launch the game

Set Steam launch options for Limbus Company. The **internal** resolution (`-W/-H`) must match AALC's window-size setting; the outer window (`-w/-h`) can be resized freely:

```bash
# 1080p
gamescope -W 1920 -H 1080 -w 1920 -h 1080 -- %command%

# Native 4K (select 3840*2160 in AALC)
gamescope -W 3840 -H 2160 -w 2560 -h 1440 -- %command%
```

Use matching `-w/-h` values (or `-f`) for a native-resolution outer window.

AALC reads the actual client size; nothing is hardcoded to 1080p. If the game resolution differs when a task starts, AALC adopts it automatically. You can also select the window size manually in Settings.

### Recommended game settings

- Run at 1920×1080 or higher.
- Settings → Image: Material Quality and Render Scale High, Normal/Combat FPS 60, Post-Processing Off.
- Avoid covering the game with the Steam performance overlay.
- Simplified Chinese is supported only with the Zero Association localization pack and font.

---

## Usage

### [How to use](How_to_use_EN.md)

### Input modes

Settings → Game Settings → Input mode:

- **Background (gamescope nested X11)**: recommended. The game runs inside gamescope/Xephyr; AALC injects XTest input into the nested display without taking desktop focus.
- **Foreground**: activates the game window before input; use it when the game runs directly on the desktop XWayland display.

### Input humanization (experimental)

Settings → Experimental:

- **Input humanization**: master switch, off by default. When off, AALC keeps its original fixed timing.
- **Humanization profile**: Subtle (recommended), Normal, Cautious. Higher profiles add more click offset, timing variance and occasional longer pauses.
- **Mouse movement path**: when enabled, the pointer follows a curved path and drags get a small lateral wobble. When disabled, only position offsets and timing randomization remain.

Humanization only changes input position, timing and paths; recognition and task decisions are unchanged. If clicks start missing, switch to Subtle or turn it off.

### Hotkeys

**CTRL+Q** stops the task, **ALT+P** pauses, and **ALT+R** resumes. Hotkeys can be changed in Settings.

Global hotkeys may be limited under Wayland, especially with gamescope; use the GUI start/pause/stop buttons if needed.

### Theme-pack weights

Running AALC once creates `theme_pack_list.yaml`. Edit it to configure theme-pack weights and recognition text, then restart AALC. See the example image in the [Chinese README](/README.md#主题包权重设置).

### Image resource sync

Image resource sync mirrors the remote `AALCImageResources` repository exactly:

- On Linux, `Auto` prefers GitHub and falls back to Gitee.
- System `7z` is required.
- If the remote manifest is older than the local app repository, sync may delete newer local images (for example Schemacraft assets). Cancel the prompt or disable “Image resource auto sync” if you want to keep them.

### Scheduled tasks and autostart

- Daily tasks use `systemd --user` timers.
- Autostart uses `~/.config/autostart`.
- Auto-update is disabled on Linux: source users update with `git pull`; binary users download a new release and replace the program directory.

### Emulator

Only the generic ADB emulator option is available on Linux. MuMu/BlueStacks integrations are Windows-only and are not part of this fork.

---

## Notes

- Do not minimize the gamescope window; KWin ScreenShot2 captures may fail or turn black.
- The game is switched to windowed mode when a task starts; temporary fullscreen transitions are normal.
- Administrator/root privileges are not required.
- Game language, resolution, and image settings affect recognition; keep them consistent.

---

## Declaration

This software is open source and free, for learning and communication only.

If a merchant charges you for using this software, the equipment/time costs and any consequences are unrelated to this project.

Except for update checks and announcements, the program runs offline; program auto-update is disabled on Linux.

The software icon is from the internet and is not part of the AGPL v3 licensed content. If there is an infringement, please contact the author for removal.

Some images and audio come from the [Limbus Company Chinese Wiki](https://limbuscompany.huijiwiki.com/wiki/) and [月海伦娜](https://yuehailunna.lofter.com/).

Users must follow the relevant platform rules and terms of service. The author is not responsible for game account bans or other consequences caused by using this software. You are responsible for your own actions and risks.

---

## Screenshots

(For reference only; actual UI may differ.)

### Main window

![image](../image/README1_en.png)

### Mirror Dungeon team settings

![image](../image/README2_en.png)

---

## Acknowledgements

### Individual acknowledgements

AALC would not exist without these open-source projects:

| Project | Link | Note |
|---------|------|------|
| LALC | [LixAssistantLimbusCompany](https://github.com/HSLix/LixAssistantLimbusCompany) | Learned the project structure and approach |
| OCR | [PaddleOCR-json](https://github.com/hiroi-sora/PaddleOCR-json) | Team and theme-pack recognition |
| GUI widgets | [PyQt-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets) | Fluent-style UI |
| March7thAssistant | [March7thAssistant](https://github.com/moesnow/March7thAssistant) | Development ideas and patterns |
| BAAS | [blue_archive_auto_script](https://github.com/pur1fying/blue_archive_auto_script) | Emulator-related code |

[ChineseFont.ttf](../../app/fonts/ChineseFont.ttf) is from [Sarasa-Gothic](https://github.com/be5invis/Sarasa-Gothic) under the **SIL Open Font License**.

### General thanks

Everyone who directly or indirectly contributed to this project, shared tutorials, or open-sourced their code.

---

## Contributors

Thanks to the developers of the original AALC project:

<a href="https://github.com/KIYI671/AhabAssistantLimbusCompany/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=KIYI671/AhabAssistantLimbusCompany" />
</a>

Linux port and adaptation: see the commit history of this fork.

## Future plans

- [ ] Post-run statistics for pass levels, EXP cards, and Thread
- [ ] Adaptive window position
- [ ] Excel/chart reports for run statistics
- [ ] Improve code documentation
- [ ] GUI for theme-pack configuration
- [x] Linux binary release packages
- [ ] Continue fixing bugs
- [ ] …

---

## Build and development

- [Build guide](build_guide_EN.md) (source runs and Linux binary packaging)
- Development guide (Chinese): [develop_guide.md](/assets/doc/zh/develop_guide.md)
- [Upstream merge guide](/UPSTREAM_MERGE.md) (for maintainers/agents)
- i18n: [translateGuide.md](translateGuide.md)
- Linux packaging: `uv run python scripts/build_linux.py --version <version>`; pushing a `V*-linux*` tag builds a draft release with `.github/workflows/release-linux.yaml`

## Contributing

- This fork: <https://github.com/hx507/AhabAssistantLimbusCompanyForLinux>
- Upstream: <https://github.com/KIYI671/AhabAssistantLimbusCompany>
- Read [UPSTREAM_MERGE.md](/UPSTREAM_MERGE.md) before merging upstream changes
- Report Linux issues in this fork's [Issues](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/issues). PRs are welcome.

## Final words

If this project helps you, please give it a star. We hope this Linux port makes Limbus Company automation less repetitive and lets you enjoy the story, presentation, and mechanics more.
