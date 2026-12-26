# Longshot Duo 安装向导

在 [Releases](https://github.com/xiaoxiong119/Ocarina-of-Time-Multiplayer-Mod/releases) 下载 EXE，核对 SHA-256。预览版未签名。两位玩家分别在 Windows x64 准备 Git、完整 Python 3.12 x64（含 Tk、pip、py 启动器）、Vulkan 1.3、60 GiB 空间，以及[主说明](../README.md)所列游戏和工具。只使用自己的可信目录和工具。

双击，选择本地短路径作为父目录，再依次选择自己的 .nup、Builder 的 tools、llvm-mingw、CPM。可使用已有 Longshot 仓库或联网获取。向导在 LongshotDuo-P2 中校验、打补丁、安装依赖和构建。之后双击同一 EXE 选同一父目录，输入 1 建房或 2 加入，双方填写主机内网 IPv4，按提示共享房间码。

失败时保留日志在本地。构建中断若已有 game 目录，请换新父目录重试。移除前先备份 profiles，按主说明回退，切勿分享安装目录。

## 复测

用 Windows PowerShell 执行 .\installer\build.ps1 -OutputDir C:\ExistingOutput。用 EXE 的 --extract 参数指定不存在的目录。使用 Python 3.12 执行 python -I installer/smoke.py 解压目录\Mod 已有上游仓库路径。测试在临时目录实际安装依赖并打补丁，模拟文件选择、游戏构建和主客机启动。
