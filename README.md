<div align="center">

![image](./assets/logo/my_icon_256.png)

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

**简体中文** | [English](assets/doc/en/README_EN.md)

遇到问题，请在提问前查看：[FAQ](assets/doc/zh/FAQ.md)

</div>

---

本项目是 [AALC (AhabAssistantLimbusCompany)](https://github.com/KIYI671/AhabAssistantLimbusCompany) 的 Linux 移植版，基于图像识别和文字识别自动完成 Limbus Company 的日常任务、镜牢挑战等操作。

Linux 版通过 Steam/Proton 运行游戏，并使用 **gamescope** 的嵌套 X11 进行后台截图与输入；不会抢占桌面焦点，也不会移动真实鼠标。

可以直接下载 [GitHub Releases](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/releases) 中的 Linux 二进制包，也可以从源码运行。

## 功能简介

- **自动日常**：自动刷经验本、纽本，领取日常/周常奖励，领取邮件
- **狂气换体**：自动识别并使用狂气换体力，自动合成脑啡肽模块（饼）
- **自动镜牢**：全自动坐牢
  - 支持多队伍轮换、循环战斗
  - 支持自定义队伍饰品体系选择
  - 支持镜牢主题包根据权重自动识别筛选
  - 配置智能路线规划（优先选择事件节点）
- 仿 MAA 式 GUI
- 所见即所得，操作简单
- 支持多分辨率游戏窗口执行，自动适配显示器原生分辨率与缩放后的 gamescope 窗口
- 支持任务完成后自动关闭游戏、退出模拟器/AALC、睡眠/休眠/锁屏/关机等操作
- **输入随机化（实验性）**：点击偏移、操作节奏、鼠标移动与拖拽路径随机化，默认关闭

### 特色功能

- 自动选队，有两种模式：
  - 根据 OCR 获取队伍名称选择队伍（必须保持初始队伍名称，如【TEAM #1】）
  - 根据队伍序号选择队伍
- 镜牢根据权重自动选择主题包
- 支持英语（EN）和简体中文（zh_cn）作为游戏语言
- 客制化的镜牢刷取体验

关于镜牢配队的自定义设置和流程加速，请见 [AALC 进阶使用指南](/assets/doc/zh/Custom_setting.md)。

---

## 环境要求

- Linux x86_64
- Python 3.12+，推荐使用 [uv](https://docs.astral.sh/uv/)
- Steam + Proton（Limbus Company 为 Windows 游戏）
- `gamescope`（后台输入）
- KDE Plasma（推荐 Wayland；gamescope 截图依赖 KWin ScreenShot2）
- 系统 `7z`（图片资源同步/解压资源包；Linux 包名通常为 `7zip` 或 `p7zip`）
- 可选：`notify-send`（桌面通知）

## 安装与运行

### 方式一：下载二进制包（推荐）

从 [GitHub Releases](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/releases) 下载最新的 `AALC_*_linux_x86_64.tar.zst`：

```bash
tar --zstd -xf AALC_*_linux_x86_64.tar.zst
cd AALC
./AALC
```

发布包已经包含 Python、Qt 与 OCR 依赖；系统仍需安装 `gamescope`、`7z`，并推荐使用 KDE Plasma 以获得 gamescope 后台截图能力。升级时下载新 release 覆盖程序目录即可，配置文件会保留。

### 方式二：从源码运行

```bash
git clone https://github.com/hx507/AhabAssistantLimbusCompanyForLinux
cd AhabAssistantLimbusCompanyForLinux
uv sync --frozen
uv run main.py

# 更新
git pull
uv sync --frozen
```

也可以使用 pip：

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Linux 依赖安装示例：

```bash
# openSUSE
sudo zypper install gamescope 7zip

# Debian/Ubuntu（包名可能不同）
sudo apt install gamescope 7zip
```

## 启动游戏

在 Steam 中为 Limbus Company 设置启动选项。**内部分辨率**（`-W/-H`）必须与 AALC 的“窗口大小”设置一致；外层窗口（`-w/-h`）可以随意缩放：

```bash
# 1080p
gamescope -W 1920 -H 1080 -w 1920 -h 1080 -- %command%

# 显示器原生 4K（AALC 窗口大小请选择 3840*2160）
gamescope -W 3840 -H 2160 -w 2560 -h 1440 -- %command%
```

如果希望外层窗口也使用原生分辨率，把 `-w/-h` 改成与 `-W/-H` 相同即可；也可以使用 `-f` 全屏。

AALC 会读取游戏的实际客户区大小，不写死 1920×1080。任务启动时如果检测到游戏分辨率与配置不同，会自动采用游戏当前分辨率并在日志中提示；也可以在设置界面手动选择“窗口大小”。

### 建议的游戏设置

- 建议使用 1920×1080 或更高分辨率运行。
- 设置 → 图像：材质质量和渲染比例设为高，普通 FPS 和战斗 FPS 设为 60，后处理设为关闭。
- 如果开启了 Steam 性能覆盖层，请避免遮挡游戏画面。
- 脚本支持简体中文游戏语言，但仅支持零协的中文本地化语言包与字体。

---

## 使用说明

### [堂吉诃德都能学会的操作方法](/assets/doc/zh/How_to_use.md)

### 操控方式

设置 → 游戏设置 → 操控方式：

- **后台模式（gamescope 嵌套 X11）**：推荐。游戏需要运行在 gamescope/Xephyr 中，AALC 在嵌套显示内发送 XTest 输入，不占用桌面焦点。
- **前台模式**：输入前激活游戏窗口，适用于游戏直接运行在桌面 XWayland、没有嵌套显示的情况。

### 输入随机化（实验性）

设置 → 实验性：

- **输入随机化**：总开关，默认关闭；关闭时保持原有固定节奏。
- **输入随机化强度**：轻微（推荐）/ 中等 / 谨慎。强度越高，点击偏移、操作间隔和偶发长停顿越明显。
- **鼠标移动路径**：开启后鼠标移动使用带弧线的路径，拖拽加入轻微横向抖动；关闭后只保留位置偏移与时间随机化。

随机化只影响输入位置、时序和路径，不改变识别结果与任务决策。如果出现漏点，请先改用“轻微”或关闭该功能。

### 快捷键

任务运行过程中可以使用 **CTRL+Q** 终止、**ALT+P** 暂停、**ALT+R** 恢复。快捷键可在设置界面修改。

Wayland 下全局快捷键可能受限（尤其是 gamescope 窗口），此时请使用界面上的开始/暂停/停止按钮。

### 主题包权重设置

运行一次 AALC 后会生成 **_“theme_pack_list.yaml”_**，用于设置主题包权重和识别文字：

- 运行一次 AALC
- 编辑项目目录下的 `theme_pack_list.yaml`
- 重新启动 AALC

文件格式参考：

![image](/assets/doc/image/theme_list.png)

### 图片资源同步

图片资源同步会精确镜像远端 `AALCImageResources` 仓库：

- Linux 上 `Auto` 源优先 GitHub，失败时回退 Gitee。
- 需要系统 `7z`。
- 如果远端清单比本地 app 仓库旧，同步可能删除本地较新的图片（例如图式构筑素材）。不需要时请在弹窗中取消，或在设置中关闭“图片资源自动同步”。

### 定时任务与自启动

- 每日任务使用 `systemd --user` 定时器。
- 开机自启使用 `~/.config/autostart`。
- Linux 上自动更新已禁用：源码用户使用 `git pull`，二进制包用户下载新 release 覆盖程序目录。

### 模拟器

Linux 仅保留通用 ADB 模拟器选项；MuMu/BlueStacks 集成仅适用于 Windows，本 fork 不提供。

---

## 注意事项

- 不要把 gamescope 窗口最小化，否则 KWin ScreenShot2 截图可能失败或变黑。
- 游戏程序会在脚本启动后被设置为窗口模式；中途切换全屏再退出属于正常行为。
- 脚本不需要管理员权限。
- 游戏语言、分辨率和画面设置会影响识别效果；请尽量保持一致。

---

## 声明

本软件开源、免费，仅供学习交流使用。

若您遇到商家使用本软件进行代练并收费，可能是设备与时间等费用，产生的问题及后果与本软件无关。

该项目除检查更新与公告展示功能外，纯离线运行；Linux 版禁用了程序自动更新。

软件图标素材来源网图，不属于 AGPL v3 协议开源的内容，如有侵权，请及时联系作者删除。

部分图像与音频素材来自 [边狱巴士中文WIKI](https://limbuscompany.huijiwiki.com/wiki/)
与 [月海伦娜](https://yuehailunna.lofter.com/) ，应要求进行声明。

用户在使用过程中需自行遵守相关平台的使用规则与服务条款。因使用本软件可能导致的游戏账号封禁、违规行为等一切后果，作者概不负责。用户需对自身行为负责，并承担使用本软件可能带来的所有风险。

---

## 图示样例

（图片仅供参考，还请以实例为准）

### 开始界面

![image](/assets/doc/image/README1_zh_CN.png)

### 镜牢队伍设置界面

![image](/assets/doc/image/README2_zh_CN.png)

---

## 致谢

### 单独致谢

AALC 的项目离不开以下开源项目的帮助

| 项目      | 链接                                                                                | -                                         |
|---------|-----------------------------------------------------------------------------------|-------------------------------------------|
| LALC    | [LixAssistantLimbusCompany](https://github.com/HSLix/LixAssistantLimbusCompany)   | 感谢大佬的开源，让我能通过一步步跟进重写大佬的项目，从而学习、开始自己的项目    |
| OCR文字识别 | [PaddleOCR-json](https://github.com/hiroi-sora/PaddleOCR-json)                    | 没有它就没有自动识别队伍、自动识别镜牢主题包的功能                 |
| 图形界面组件库 | [PyQt-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)             | 虽然只是用到了基础的部件，没怎么开发潜力，但是基础的部件已经让 GUI 的美观性 UP 了 |
| 三月七小助手  | [March7thAssistant](https://github.com/moesnow/March7thAssistant)                 | 从大佬这里学到了挺多                                |
| BAAS    | [blue_archive_auto_script](https://github.com/pur1fying/blue_archive_auto_script) | 从大佬这里学习了模拟器相关代码                           |

[ChineseFont.ttf](./assets/app/fonts/ChineseFont.ttf)文件裁剪自[更纱黑体](https://github.com/be5invis/Sarasa-Gothic)（Sarasa Gothic SC Bold），遵循 **SIL Open Font License 1.1** 许可证（见 [OFL.txt](./assets/app/fonts/OFL.txt)）。

### 统一致谢

直接或间接参与到本软件开发的所有人员，包括在网络上分享各种教程的大佬们，还有开源自己代码的巨佬们。

---

## 贡献者

感谢以下开发者对 AALC 作出的卓越贡献：

<a href="https://github.com/KIYI671/AhabAssistantLimbusCompany/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=KIYI671/AhabAssistantLimbusCompany" />
</a>

Linux 移植与适配：见本 fork 的提交记录。

## 未来计划

- [ ] 运行结束后统计获取的通行证等级和经验卡数量、纽数量
- [ ] 自适应窗口位置，可以不用左上角
- [ ] 将运行期间的统计生成为 Excel 文件或图表，提高可阅读性
- [ ] 完善代码函数注释文档
- [ ] 针对主题包配置提供 GUI
- [x] 提供 Linux 二进制发布包
- [ ] 持续修复 BUG
- [ ] ……

---

## 构建与开发

- [构建指南](assets/doc/zh/build_guide.md)（源码运行与 Linux 二进制打包）
- [开发指南](assets/doc/zh/develop_guide.md)
- [上游合并指南](UPSTREAM_MERGE.md)（给后续维护者/Agent）
- 多语言（i18n）：参考 [多语言支持](assets/doc/zh/translateGuide.md)
- Linux 打包：`uv run python scripts/build_linux.py --version <版本>`；推送 `V*-linux*` 标签会由 `.github/workflows/release-linux.yaml` 构建草稿 release

## 参与开发

- 本 fork：<https://github.com/hx507/AhabAssistantLimbusCompanyForLinux>
- 上游项目：<https://github.com/KIYI671/AhabAssistantLimbusCompany>
- 合并上游改动前请先阅读 [UPSTREAM_MERGE.md](UPSTREAM_MERGE.md)
- 发现问题请在本 fork 的 [Issue](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/issues) 反馈，欢迎提交 PR。

## 最后

如果你觉得该软件对你有帮助，请点个 Star 吧。希望这个 Linux 移植版能帮助大家减少 Limbus 游玩过程中反复枯燥的部分，更好地享受剧情、演出和机制。
