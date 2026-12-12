<div align="center">

# 常见问题

**简体中文** | [English](/assets/doc/en/FAQ_EN.md)

[*项目说明*](/README.md) | [*用法详解*](/assets/doc/zh/How_to_use.md)

</div>

---

Q: 无限卡在换饼界面

A: 先关闭设置最下方的“实验性功能”，然后检查 AALC 的“游戏使用语言”设置，确保与游戏一致。

如果还是无法解决，请检查是否变更了游戏画面质量、启用了显示器 HDR，或者修改了游戏字体、使用了其他 MOD（如战斗语音气泡等）。

---

Q: 战斗结束后，脚本不会自动点击页面，拖了一段时间才退出战斗界面

A: 这是因为您选择了语音特别长的播报员。请在设置页面——基础设置的最下方，关闭等待播报员语音播放完毕的选项。

---

Q: 为什么我启动脚本后会闪退

A: 检查是否使用了语言翻译模块（指汉化）或其他 MOD，尝试关闭后再运行脚本。Linux 用户还应确认 `gamescope` 与 KDE Plasma 环境正常，并查看 `logs/debugLog.log`。

---

Q: 为什么一进战斗就不动了？按键 P / Enter 不响应？

A: 请确认游戏窗口获得了输入焦点，并检查输入法/键盘布局。Linux 下如果使用 Wayland + gamescope，全局快捷键可能受限；请优先使用 AALC 界面上的开始/暂停/停止按钮。

---

Q: 开始运行后还能使用键盘鼠标 / 切换到后台吗？

A: Linux 版推荐使用 gamescope 后台模式：游戏运行在 gamescope 的嵌套 X11 中，AALC 在嵌套显示内发送输入，不抢占桌面焦点。没有 gamescope 时会退化为前台模式，输入前会激活游戏窗口。详见 [Linux 用法](How_to_use.md#linux-用法)。

---

Q: 我在某个界面卡死了 / 识别不到

A: 检查是否启用了夜间模式（色温调节）；截图/OCR 对颜色变化比较敏感。参考 [这个 Issue](https://github.com/KIYI671/AhabAssistantLimbusCompany/issues/70)。

---

Q: 我遇到了某个主题包，导致全员战死，能不能设置不要进入

A: 可以设置不要进入，请自行配置 [主题包权重](/README.md#主题包权重设置)。

---

Q: AALC 不会自动选择最高等级的经验本与纽本

A: AALC 只会自动选择已经通关过的最高等级日常本。请先在游戏里手动通关一次最高等级。

---

Q: 无法访问 GitHub / 图片资源同步很慢

A: Linux 上图片资源 `Auto` 源优先 GitHub，失败时回退 Gitee。如果当前网络无法访问 GitHub，可在设置中把“图片资源同步源”切换为 Gitee；程序更新请使用 `git pull`。

---

## Linux

Q: 启动时提示“检查资源源 Gitee 失败”怎么办？

A: 这是非致命警告。AALC 会自动回退到 GitHub 继续检查；Linux 上 `Auto` 源已调整为 GitHub 优先、Gitee 回退。如果 GitHub 也不可用，可在设置中切换图片资源同步源。

---

Q: Linux 后台模式不生效，或者输入时游戏被切到前台？

A: 真正的后台输入需要游戏运行在 gamescope/Xephyr 等嵌套 X11 中，并且 AALC 能读取到游戏的嵌套显示。请检查 Steam 启动选项是否使用 gamescope；如果游戏直接运行在桌面 XWayland，请选择“前台模式”。

---

Q: gamescope 模式下截图失败或一直是黑屏？

A: gamescope 截图依赖 KDE/KWin 的 ScreenShot2。请使用 KDE Plasma，确保没有最小化 gamescope 窗口，外层窗口不要缩得太小；如果仍然失败，可尝试全屏或调整外层窗口大小。

---

Q: 图片资源同步提示要删除 87 个图片（图式构筑/通行证素材）？

A: 远端图片资源仓库的清单可能比 app 仓库旧，同步会按“精确镜像远端”删除本地多出的图片。如果还需要本地素材，请在弹窗中取消同步，或在设置中关闭“图片资源自动同步”。误删后可以通过 `git checkout -- assets/images` 恢复。

---

Q: Linux 提示找不到 7z / 解压图片资源失败？

A: 安装系统 7-Zip，例如 openSUSE 的 `sudo zypper install 7zip`，Debian/Ubuntu 的 `sudo apt install 7zip`。`utils/archive_7z.py` 会在 Linux 上使用系统 `7z`/`7za`/`7zr`。

---

Q: Linux 如何更新 AALC？

A: Linux 上自动更新已禁用，请使用 `git pull` 更新源码，然后重新 `uv sync --frozen`。图片资源同步是独立的，不会更新程序代码。

---

Q: Linux 能用 MuMu 或蓝叠模拟器吗？

A: 不能。MuMu/BlueStacks 的集成为 Windows 专用；Linux 只保留通用 ADB 模拟器选项。

---

Q: Linux 下快捷键（Ctrl+Q / Alt+P / Alt+R）有时无效？

A: Wayland 下全局快捷键支持受限，尤其是游戏使用 gamescope 时。建议使用 AALC 界面上的开始/暂停/停止按钮。
