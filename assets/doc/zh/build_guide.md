# 构建与运行指南（Linux）

本 fork 以 Linux 源码运行为主，暂不提供官方 Linux 二进制发布包，也没有维护 Linux 专用的 PyInstaller spec。

## 环境配置

1. **Python 版本**：3.12+（推荐 3.13）
2. **系统依赖**：`gamescope`、系统 `7z`（图片资源同步）、KDE Plasma（gamescope 截图）
3. **游戏环境**：Steam + Proton

```bash
# openSUSE
sudo zypper install gamescope 7zip

# Debian/Ubuntu（包名可能不同）
sudo apt install gamescope 7zip
```

## 安装依赖

推荐使用 [uv](https://docs.astral.sh/uv/)：

```bash
uv sync --frozen
uv run main.py
```

或使用 pip：

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

`requirements.txt` 已包含平台标记；Linux 会安装 `python-xlib`、`dbus-next` 等依赖。

## 运行游戏

Steam → Limbus Company → 属性 → 启动选项：

```bash
# 1080p
gamescope -W 1920 -H 1080 -w 1920 -h 1080 -- %command%

# 原生 4K（AALC 窗口大小选择 3840*2160）
gamescope -W 3840 -H 2160 -w 2560 -h 1440 -- %command%
```

`-W/-H` 是游戏内部渲染分辨率，必须与 AALC 的“窗口大小”一致；`-w/-h` 是外层窗口大小，可自由缩放。

## 更新

```bash
git pull
uv sync --frozen
```

## 开发与检查

```bash
uv run python scripts/check_ruff.py
uv run pytest -ra
uv run python main_dev.py
```

更多开发说明见 [开发指南](develop_guide.md)。合并上游改动前请阅读 [UPSTREAM_MERGE.md](/UPSTREAM_MERGE.md)。

## 7z 依赖

仓库不内置 `7za.exe`，Linux 使用系统 `7z`/`7za`/`7zr`。图片资源同步需要解压 `.7z` 资源包，请确保 `7z` 在 PATH 中。
