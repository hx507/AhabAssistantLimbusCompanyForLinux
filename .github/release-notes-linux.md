## Linux 二进制发布包

这是 AALC Linux fork 的 **{{VERSION}}** 二进制包（x86_64），由当前 `main` 构建。首次发布提供可直接运行的 PyInstaller 包，不再需要安装 Python 依赖。

### 下载与运行

```bash
tar --zstd -xf AALC_{{VERSION}}_linux_x86_64.tar.zst
cd AALC
./AALC
```

校验（可选）：

```bash
sha256sum -c SHA256SUMS.txt
```

### 系统要求

- Linux x86_64，glibc 2.35+（Ubuntu 22.04 基线）
- Steam + Proton，且 Steam 已登录
- `gamescope`；KDE Plasma（推荐 Wayland，截图依赖 KWin ScreenShot2）
- 系统 `7z`（图片资源同步）
- 解压需要 `zstd`（`tar --zstd`）
- 可选：`notify-send`（桌面通知）

### 本次亮点

- 新增实验性输入随机化：点击偏移、操作节奏、鼠标移动与拖拽路径，默认关闭
- 修复任务结束后“退出游戏”误伤 AALC 自身、游戏仍在运行的问题
- 不写死游戏分辨率，自动适配显示器原生分辨率与缩放后的 gamescope 窗口
- 完善停止/暂停传播与任务收尾流程
- 主题包关键词支持 Spring Cultivation 复刻（上游 PR #1082）

### 已知限制

- 二进制包不包含 Steam/游戏，也不处理 Steam 登录、Steam Guard 或 2FA；请先登录 Steam 并保持“记住我”
- Linux 版禁用程序自动更新；新版本请重新下载 release，源码用户使用 `git pull`
- 截图依赖 KDE Plasma 的 KWin ScreenShot2；其他桌面环境可能需要前台模式或 Xephyr
- 模拟器仅保留通用 ADB 模式，MuMu/BlueStacks 集成仅 Windows

完整说明见仓库 [README](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/blob/main/README.md)。
