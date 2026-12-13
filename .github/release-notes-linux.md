Linux 二进制包，已打包 Python、Qt 与 OCR 依赖。解压后运行 `AALC` 即可。

### 下载

- `AALC_{{VERSION}}_linux_x86_64.tar.gz`（推荐）
- `AALC_{{VERSION}}_linux_x86_64.tar.zst`（体积更小，需要 `zstd`）
- `SHA256SUMS.txt`（可选校验）

### 运行

```bash
tar -xzf AALC_{{VERSION}}_linux_x86_64.tar.gz
cd AALC
./AALC
```

### 新增功能

- **输入随机化（实验性）**：可随机化点击位置、操作间隔、鼠标移动和拖拽路径，提供轻微/中等/谨慎三档，默认关闭。
- **任务结束后的动作**：任务结束后可退出游戏、退出模拟器或退出 AALC。
- **分辨率自适应**：自动读取游戏客户区大小，支持显示器原生分辨率和缩放后的 gamescope 窗口。

### 修复

- 修复任务结束后退出游戏时误伤 AALC 自身、导致游戏仍在运行的问题。
- 改进停止/暂停信号传递，减少手动停止后任务继续执行的情况。
- 修复教程返回按钮识别与坐标处理。

### 说明

- 后台截图依赖 KDE Plasma 的 KWin ScreenShot2；其他桌面环境可使用前台模式。
- Linux 版暂不支持程序内自动更新，升级时下载新版本并保留 `config.yaml`。
- 安装步骤、gamescope 启动参数与常见问题见 [README](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/blob/main/README.md)。
