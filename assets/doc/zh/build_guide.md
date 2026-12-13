# 构建与运行指南（Linux）

本 fork 同时支持源码运行和 Linux 二进制发布包。二进制包由 `scripts/build_linux.py` 生成；推送到 `V*-linux*` 标签时，`.github/workflows/release-linux.yaml` 会在 Ubuntu 22.04 上构建草稿 release。Linux 与 Windows 共用 `main.spec`，仅 UAC/图标等 Windows 专属选项按平台启用。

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

## 构建 Linux 二进制包

```bash
uv sync --frozen
uv run python scripts/build_linux.py --version V1.6.3-linux.1
```

脚本会调用 PyInstaller、复制 `assets`/翻译/README，并生成：

```text
dist/AALC_<version>_linux_x86_64.tar.gz
dist/AALC_<version>_linux_x86_64.tar.zst  # 系统有 zstd 时额外生成
```

运行打包结果：

```bash
cd dist/AALC
./AALC
```

发布包不内置 `gamescope`、`7z`、Steam/Proton 或显卡驱动；这些仍由系统提供。CI 以 Ubuntu 22.04 为基线（glibc 2.35），比本地滚动发行版构建的兼容性更好，并会在 Xvfb 下解压启动发布包做冒烟测试。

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

源码运行：

```bash
git pull
uv sync --frozen
```

二进制包：从 GitHub Releases 下载新版本并覆盖程序目录，保留 `config.yaml` 即可。

## 开发与检查

```bash
uv run python scripts/check_ruff.py
uv run pytest -ra
uv run python main_dev.py
```

更多开发说明见 [开发指南](develop_guide.md)。合并上游改动前请阅读 [UPSTREAM_MERGE.md](/UPSTREAM_MERGE.md)。

## 7z 依赖

仓库不内置 `7za.exe`，Linux 使用系统 `7z`/`7za`/`7zr`。图片资源同步需要解压 `.7z` 资源包，请确保 `7z` 在 PATH 中。发布包默认提供 `.tar.gz`；如果构建机安装了 `zstd`，还会额外生成体积更小的 `.tar.zst`。
