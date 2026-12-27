# 01 · 双人局域网传输（2026-12-26）

接入 [Runtime/LanPeer.cs](Runtime/LanPeer.cs) 即可，同程序集 `DnfPixel.Adventure`，无 Unity 依赖。大厅持有 `LanPeer`，开房 `Host(port)` 或 `Join(address, port)`，每帧 `Tick()`，检查 `Listening / Connecting / Connected / Error`，`Send(text)`、`TryReceive(out text)` 按序通信；离开 `Close()`，销毁 `Dispose()`。`LocalAddresses()` 返回本机候选局域网 IPv4；默认端口 `27961`。`Host(0,"127.0.0.1")` 可用于临时回环端口，读取 `Port`。默认不监听，无自动发现、无角色存档写入。

仅私有、链路本地、回环 IPv4 双人直连。房主接受一人后关闭监听。TCP 帧：2 字节大端长度，非空严格 UTF-8 ≤ 16384 字节；0 为心跳。收发队列各限 256 帧、256 KiB；失联 12 秒、建连 6 秒超时，空闲 2 秒心跳。断开后双方重新建房/加入；无重连、加密或公网匹配。应用协议、身份和战斗由大厅与战斗组决定。

复跑 `pwsh -NoProfile -File .agents/plans/p4/lan/run.ps1`。PowerShell .NET 及 Unity 2022.3.62f3 自带 Mono 实跑 [LanTests.cs](LanTests.cs) **均通过**：真实本机回环、双向中文及满长帧、拆/粘包、异常帧与队列上限、取消连接、拒绝与退出、同端口重开、13 秒保活与静默断线。本机地址列表函数 Mono 可调用。未在其他电脑或 Unity Player 实测，未验双机完整首领战，未变更系统网络配置。

token 用量或压缩阈值不可读取，无法精确判断 90%。
