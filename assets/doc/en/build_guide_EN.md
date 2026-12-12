# Build and Run Guide (Linux)

This fork targets Linux source runs. There is no official Linux binary release or Linux-specific PyInstaller spec yet.

## Requirements

1. **Python**: 3.12+ (3.13 recommended)
2. **System dependencies**: `gamescope`, system `7z` (image resource sync), KDE Plasma (gamescope screenshots)
3. **Game**: Steam + Proton

```bash
# openSUSE
sudo zypper install gamescope 7zip

# Debian/Ubuntu (package names may differ)
sudo apt install gamescope 7zip
```

## Install dependencies

Using [uv](https://docs.astral.sh/uv/) (recommended):

```bash
uv sync --frozen
uv run main.py
```

Or with pip:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

`requirements.txt` contains platform markers; Linux installs `python-xlib`, `dbus-next`, and other Linux-only dependencies.

## Launch the game

Steam → Limbus Company → Properties → Launch Options:

```bash
# 1080p
gamescope -W 1920 -H 1080 -w 1920 -h 1080 -- %command%

# Native 4K (select 3840*2160 in AALC)
gamescope -W 3840 -H 2160 -w 2560 -h 1440 -- %command%
```

`-W/-H` is the game's internal render resolution and must match AALC's window-size setting; `-w/-h` is the outer window size and can be resized freely.

## Update

```bash
git pull
uv sync --frozen
```

## Development and checks

```bash
uv run python scripts/check_ruff.py
uv run pytest -ra
uv run python main_dev.py
```

See the [development guide](/assets/doc/zh/develop_guide.md) for details (Chinese). Read [UPSTREAM_MERGE.md](/UPSTREAM_MERGE.md) before merging upstream changes.

## 7z dependency

The repository no longer bundles `7za.exe`. Linux uses system `7z`/`7za`/`7zr`. Image resource sync extracts `.7z` archives, so make sure `7z` is on PATH.
