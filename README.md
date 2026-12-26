# Longshot Duo · 双人合作源码 MOD

**0.1.0-preview.2 · 2026-12-26 · Windows x64 · 两台电脑**

该改编涉及主机程序和重编译流程，无法从游戏内 Mods 菜单直接载入。两位玩家各自在本机使用自己的合法游戏副本构建。建议先用全新合作档。玩法、限制和测试范围见 [改动](CHANGELOG.md) 与 [实机和模拟记录](EVIDENCE.md)。

## 1　准备独立目录

在每台电脑上准备 Git、Python 3.12 x64（上游锁定 3.12.15）、支持 Vulkan 1.3 的显卡和约 60 GB 以上可用空间。游戏版本须为程序 0400486024DEC000、更新 v131072、构建 e0f3ccfa。自行准备符合上游要求的 .nup 和 Windows 构建工具。包内没有游戏、运行库、密钥或启动器二进制。

下载后先用 PowerShell 的 Get-FileHash 对照可信渠道的 ZIP SHA-256。解压到本地短路径，进入包含 duo.py 的目录。以下命令在同一个 PowerShell 窗口执行。源码、私有构建和虚拟环境默认都放在包目录的上一级，勿选原游戏目录或同步盘。

~~~powershell
python -I duo.py verify
git clone --no-checkout https://git.magicbean.dev/MagicBeanDev/Longshot.git ..\Longshot
git -C ..\Longshot fetch origin 9a8960ab865aae765d8265963ffbe31e331872ee
python -I duo.py prepare ..\Longshot
~~~

已有包含上述提交的完整本地仓库时可直接将其路径传给 prepare，跳过 clone 和 fetch。若服务器不允许按提交获取，请从 [Longshot 合作分支](https://git.magicbean.dev/MagicBeanDev/Longshot/pulls/68) 获取含此提交的可信 Git 仓库。缺少该提交时请停止，勿套用到其他版本。prepare 只在新建的 ..\Duo-private\src 中检出和应用补丁，保留原仓库。自选目标可在每条 duo.py 命令的子命令前加 --home "..\MyDuo"。

## 2　各自重编

先阅读私有源码中的 docs/dev/setup.md 第 3、4 节。按该版本的 tools.lock 和文档自行准备 llvm-mingw 的 ucrt-x86_64 版、CPM 目录和受信任的 Windows Builder 工具。将下面三个目录和游戏文件替换成自己的实际路径。工具目录须直接包含 third_party 下的 sdl2/SDL2.dll、sdl2/SDL3.dll 和 renhdrum/renhdrum.dll。脚本只把这三份本地依赖复制进私有源码。CPM 目录可单独指定。

~~~powershell
python -m venv ..\Duo-venv
$py = "..\Duo-venv\Scripts\python.exe"
& $py -m pip install -r ..\Duo-private\src\requirements.txt
$env:LONGSHOT_MINGW = (Resolve-Path "..\llvm-mingw").Path
$env:RX_CPM = (Resolve-Path "..\Builder\tools\cpm").Path
& $py -I duo.py build "..\own-game.nup" "..\Builder\tools" --jobs 4
~~~

构建通过上游队列调用 nx2/make_game.py，默认 en-US。成功后检查私有 game 目录及 .built 标记。失败时仅在本机查看 make.log。如已产生部分 game 目录，请改用新目标从 prepare 重试。请勿把私有目录打包给同伴。

## 3　开房与加入

双方使用相同版本，只在可信专用局域网内运行。P1 从 ipconfig 确认自己正在使用的私网 IPv4，私下告诉 P2。两边输入**同一个 P1 地址**。P1 如遇防火墙提示，仅在专用网络允许来自 P2 的中继流量，默认 UDP 24680。可在两条命令后同时加 --port 和同一端口号。无需路由器转发或公网服务。

~~~powershell
# P1
python -I duo.py host (Read-Host "P1 IPv4")
# P2 在另一台电脑上执行
python -I duo.py join (Read-Host "P1 IPv4")
~~~

P1 开房后私下告知 P2 终端里的 18 位一次性房间码。P2 在隐藏输入提示中键入。双方保留终端，首次均开新档，之后手动读各自相近的进度。按 Insert 打开 Co-op，核对成员、指纹和共享规则后选择 Accept the room。确认同场能看到同伴再推进。每台只运行一次，避免把房间码或含码的终端截图公开。断线时请两人保存退出，重复本节并使用新码。

P1 负责主线和开锁，P2 等剧情结束再同步。两台电脑分别保留 profiles\P1 和 profiles\P2。启动脚本不会导入原版存档或自动把主机档复制给客机。建议双方每次出发前在游戏关闭时私下备份各自完整的 profiles 目录，按同一时间点回退。请勿把合作档覆盖到原版。

### 单向连接不通时

两人先退出游戏。P2 核对本机使用的私网 IPv4 并告诉 P1。在可信局域网内分别运行下面的命令。双方的端口号保持一致，P2 也绑定该端口。启动器只接受私网 IPv4，排除尾段 0 和 255，P1 与 P2 地址须不同。

~~~powershell
# P1
python -I duo.py host (Read-Host "P1 IPv4") --peer-ip (Read-Host "P2 IPv4") --port 24680
# P2
python -I duo.py join (Read-Host "P1 IPv4") --port 24680 --bind-port 24680
~~~

P1 每隔约 3 秒向指定的 P2 端口发一条不含房间码的邀请，最多 60 条。中继识别到 P2 加入后停止邀请，房主退出游戏时关闭中继。P2 仍要输入房间码。脚本不会修改防火墙或路由器设置。如果端口已被占用，请两端一起换用空闲的高位端口。

### 可选的隔离联机检查

仅用于双方同意的诊断。两人都在各自命令末尾加 --check-room。启动器从各自私有源码复制上游起始槽位，每次新建 check 下独立的 P1 或 P2 随机目录，跳过标题、自动接受房间规则，并启用本地控制管道、同步跟踪和测试标志。画面比例降至一半且静音。请在可信环境中运行，结束时正常退出并移除该参数再游玩。测试档不会写回正式合作档。检查目录保留在本机，退出后可按需清理。

自动检查工具还可在 P2 端指定 --room-stdin，使用私有输入管道传入一行房间码。请勿把房间码写进命令行、脚本或共享记录。平时使用默认的隐藏输入即可。

## 4　卸载、回退和复现

退出两端游戏及启动脚本。直接打开原版入口即可恢复原玩法。需要还原私有源码时运行下列命令，保留构建结果和档案。撤销后旧二进制仍含改动，切勿将它当成原版。若源码已被修改导致检查失败，请保留现场并改用全新副本。

~~~powershell
python -I duo.py revert
git -C ..\Duo-private\src status --short
~~~

完整移除前先在私有目录之外另存 profiles 并核实备份，再手动移除专用 Duo-private、Duo-venv 和解压目录。保留自己的输入文件及已有源码。若专门创建了防火墙规则，也请撤回对应规则。

在空目录下重新解压，运行 python -I repack.py，将在上一级按固定顺序、时间及权限写入同名 ZIP 和 .zip.sha256。遇到不同内容的同名文件时拒绝覆盖。SHA256SUMS 用于检查文件完整性，不能证明来源。源码包复现不表示各机器产生的游戏二进制相同。

上游作者、代码来源及许可见 [NOTICE.txt](NOTICE.txt) 和 [COPYING](COPYING)。仅分享审核过的源码包及校验值，保留署名和许可。构建产物、缓存、游戏、个人档案、私钥与日志均留在本机。
