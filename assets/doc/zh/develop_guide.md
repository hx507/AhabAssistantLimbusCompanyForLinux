# 开发指南

## 环境配置

1. **Python 版本**：项目要求 Python 3.12+（推荐 3.13）
2. **平台**：以 Linux 为主要开发平台；Windows 后端仅保留用于上游兼容。Linux 后台输入/截图需要 gamescope 与 KDE Plasma

### 使用 uv（推荐）

```bash
uv sync --frozen
uv run main.py
```

Linux 额外需要：

```bash
# openSUSE
sudo zypper install gamescope 7zip
# Debian/Ubuntu（包名可能不同）
sudo apt install gamescope 7zip
```

Linux 的主机环境变量需要能连接到桌面 X11/XWayland（`DISPLAY`），gamescope 版游戏会在其嵌套显示中运行。

### 使用 Conda

```bash
# 创建 Python 3.12 虚拟环境
conda create -n aalc python=3.12
conda activate aalc

# 升级 pip 并安装依赖
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 启动开发服务器

```bash
# 默认：启用热重载（自动重启 + Ctrl+R）
python main_dev.py

# 仅手动重载：禁用自动热重载，但保留 Ctrl+R
python main_dev.py --no-reload
```

## 上游合并

本 fork 需要定期合并 `KIYI671/AhabAssistantLimbusCompany` 的更新。合并规则、文件映射和检查清单见 [UPSTREAM_MERGE.md](/UPSTREAM_MERGE.md)。

关键原则：

- `screen.py` / `input.py` / `hdr.py` 是平台门面；上游对 Windows 实现的修改请落到 `*_windows.py`，不要把 Windows 代码搬回门面。
- 保留 `pyproject.toml` 中的平台标记，合并后重新生成 `uv.lock` 和 `requirements.txt`。
- 不要重新加入 `assets/binary/7za.exe`；Linux 使用系统 7z。
- 合并后运行 `uv run python scripts/check_ruff.py`、`uv run pytest -ra`，并在 gamescope 环境实际测试截图/输入/返回主界面。
- 图片资源同步可能删除本地较新的素材；提交前检查 `git status assets/images`，不要提交非预期的删除。

## Linux 平台结构

Linux 支持通过平台后端分离实现，Windows 逻辑保持不变：

- `module/game_and_screen/linux_x11.py`：X11 显示连接、窗口查找/管理、X11 截图、XSendEvent/XTest 输入。
- `module/game_and_screen/handle_linux.py` / `handle_windows.py`：统一的窗口操作接口。
- `module/game_and_screen/kwin_capture.py`：通过 KWin ScreenShot2 捕获 gamescope 外层窗口，并归一化到游戏实际分辨率。
- `module/automation/input_handlers/input_linux.py` / `input_windows.py`：输入后端；Linux 优先使用嵌套 X11 的 XTest，未检测到 gamescope 时退化为前台 XSendEvent。
- `utils/process_utils.py`：跨平台识别真正的游戏进程，排除 Steam/Proton 启动器。
- `tests/test_linux_backend.py`：Linux 后端纯逻辑测试（不依赖 X 服务）。

新增/修改 Linux 相关代码后，至少运行：

```bash
uv run python scripts/check_ruff.py
uv run pytest -ra
```

## 开发特性

- **热重载**：
  - 默认：代码修改后自动重新加载
  - `--no-reload`：只在按下 `Ctrl+R` 时才重启
- **快捷键**：
  - `Ctrl+R`：手动触发重载
  - `Ctrl+C`：退出程序

## 翻译

```bash
# 提取可翻译文本到 .ts 文件
uv run python scripts/translation_files_build.py
# 或者
python scripts/translation_files_build.py

# 手动编辑翻译
pyside6-Linguist i18n/myapp_en.ts

# 编译生成 .qm 文件
uv run python scripts/translation_files_compile.py
# 或者
python scripts/translation_files_compile.py
# 或者
pyside6-lrelease i18n/myapp_en.ts -qm i18n/myapp_en.qm

```

注意事项：

- 新增包含可翻译文案的源文件时，需将其加入 `pyproject.toml` 的 `[tool.pyside6-project].files`。
- `pyside6-project lupdate` 会按文件修改时间判断是否重新提取，`.ts` 较新时可能静默跳过；验证或强制全量提取时，可直接运行 `pyside6-lupdate <文件列表> -ts i18n/myapp_en.ts`。
- 提交前可运行 `uv run python scripts/check_ruff.py` 和 `uv run pytest -ra` 做与 CI 一致的静态规范与测试检查。
- 完整 UI 主题配色表、i18n 写法与 CI 历史白名单说明见 [UI 组件开发说明](ui_components.md)。
