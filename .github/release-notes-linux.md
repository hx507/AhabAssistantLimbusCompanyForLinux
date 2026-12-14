Linux 二进制包，已打包 Python、Qt 与 OCR 依赖。解压后运行 `AALC` 即可。

### 下载

- `AALC_{{VERSION}}_linux_x86_64.tar.zst`
- `SHA256SUMS.txt`（可选校验）

### 运行

```bash
tar --zstd -xf AALC_{{VERSION}}_linux_x86_64.tar.zst
cd AALC
./AALC
```

### 修复

- 图式构筑：修复战后奖励界面把已选中的“残片”页签误判为未选中，反复点击直到超时的问题
- 图式构筑：修复替换 E.G.O. 时无法识别“残片”标签的问题
- 图式构筑：状态提示不再让后台模式看起来必须保持前台

### 上游同步

同步上游 `V1.6.3-beta.27`（`f280850`）：

- 镜牢进战转场改为快速轮询，只检查进战判定所需资产，并修复进战等待反复识别旧截图的问题
- 修复每周奖励领取时单次领取失效的问题
- 图式构筑适配新版战后奖励界面，统一通过全局截图/输入设置运行，并清除窗口悬停遮挡
- 优化罪人判定事件处理性能
- 修复托盘提前初始化、启动窗口位置和更新弹窗位置，避免窗口或托盘入口丢失

### 说明

- 包含 `V1.6.3-linux.1` 的全部功能。
- 后台截图依赖 KDE Plasma 的 KWin ScreenShot2；其他桌面环境可使用前台模式。
- Linux 版暂不支持程序内自动更新，升级时下载新版本并保留 `config.yaml`。
- 安装步骤、gamescope 启动参数与常见问题见 [README](https://github.com/hx507/AhabAssistantLimbusCompanyForLinux/blob/main/README.md)。
