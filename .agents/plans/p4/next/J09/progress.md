# J09 · 四处传闻和镇景 · 开发包已交

只读 J07 `built-input.sha256` 的摘要为 `61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f`。未改 J07、根工程和原表，未操作玩家档、启动 Unity/Player 或提交。项目 D:/dnf，master。token 用量或压缩阈值不可读取，无法精确判断 90%。

**J16 接入**：在仓库根按 J10 → J09 → J15 顺序操作私有副本。先运行 `python -B .agents/plans/p4/next/J10/apply.py <副本>`，再运行 `python -B .agents/plans/p4/next/J09/apply.py <副本> --with-j10`，然后按 J15 包说明接入。J09 脚本会应用相对工程路径 `hooks.patch` 并复制 `Assets/`、`WithJ10/Assets/`，不用手工重复覆盖；独立使用可去掉开关，轨铜按钮回退为工坊页。脚本限定 `.agents/tmp/` 内非 J07 私有副本。后续改同一 HUD/选路区域的包留意上下文。回退请回到前一步副本并相应移除 J15 对 `Rumors` 的调用；无存档格式变化。

- 裂墙可在简报后首次出战或回访。救援只认原 `WallStunned / gate_wall_charge`，旧灯层保留。后三章南门选择只引路；居民、街区图和指南与脚底交互共用坐标。到原址可离开、答错、重试。正确才走 `ChapterRoute.Enter → OnInteraction → RegionalClaims`；写锁沿用 Pending 原请求。已完成只回看，不重领。
- `C2-03` 交付后，北街工坊西侧班次牌补铜牌亮夜班灯；严砧和班表接 J10 轨铜图。`C2-04` 另显首车铜料。西河桥南渡口 `C3-03` 仅展示无灯船号，`C3-04` 交付才有缆绳和互动，完成后亮夜航灯、可回看两岸。`C4-03` 后南街果摊西侧井面补星；璃灯可指引重看亮口。`C4-04` 交付点亮山门，独立于四件传闻。
- `Campaign.Rumors` 按当前 GameProfile 和 ChapterGraph 投影，向 J15 提供 `Count / EndingTitle / MissingHint / Chapter(1..4)`，`TrackRumor(int)` 在街上调用。是否展示尾页仍由 `game.Ended` 判定。现有镇志末页不另写入。

**证据**：`python -X utf8 -B .agents/plans/p4/next/J09/Checks/check.py --with-j10`（Python + Pillow、.NET 8、Unity 2022.3.62f3 本地引用 DLL）。最终 `D:/dnf/.agents/tmp/p4-j09/verify-2tuikpt0/`，J10 后实装 J09；联编 0 错误，3 个原有 CS0169。`Checks/assembled.sha256` 记录 41 项，含 10 个补丁目标、J10 3 源码、Probe 和输出 DLL。两个 Assets 树 26 个新文件与该次副本逐字节一致。

1. PASS 九层原图 PNG/RGBA 128×96、透明与不透明、单层少于 256 色。`Art/preview.png` 为静态叠合检查，`Art/landmarks.py` 可重建。
2. PASS 两张通行图上四个原址均由出生点寻路后逐步通过 TownWalkV02.Nearby；无交付时二、四章不可调查，三章舟册交付和闸心仅击败时均只读。
3. PASS 首次开放、取消/错答后重试、原址重复访问无重复账；全跳过直接到结局的合成档可补齐四件，渡口锁文件后原请求重试；《留门》《灯下交班》《满座》与 StoryBook 一致，换独立档再重载仍一致。首章校验进入旧塔及合成碰墙信号给 ChapterClaims，不是战斗实测。

**待验**：J16 全包同版联编和构建、正式导表；后期统一试玩评估走位、手感、遮挡、音画、整页返场及真实换角。未做引擎视觉验收；仅叠图检查与区域规则验证，Pixelcore 的整景检查未完，见 `.agents/tmp/p4-j09/shots/LOG.md`。
