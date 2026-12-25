# I1 runtime preview

此目录是隔离适配预览，不是正式工程接入。

- 预览入口：[index.html](../../tmp/m4-i1-runtime-preview/index.html)
- 验证脚本：[verify_i1_runtime.py](verify_i1_runtime.py)
- 机器结果：[verification.json](../../tmp/m4-i1-runtime-preview/verification.json)
- 运行模型：[runtime-model.json](../../tmp/m4-i1-runtime-preview/runtime-model.json)
- 基线包：`.agents/backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip`

## 已验证

- 四把武器和两件上衣的 `Item.Id` 与当前阶段通过稿清单一致。
- 24×24 RGBA 图标均为二值透明，边界至少留 1 格，源稿 SHA-256 与 manifest 一致。
- 四把武器均有 256×192 `held/{Item.Id}.png` 单姿手持合成。
- M4 基线 ZIP 仍为 127 项并含 `Player/Campaign.exe`；只读记录 SHA-256。
- 预览页可切换四把武器和两件上衣，选择仅存于页面内的 `Item.Id` 状态。

## 限制

- 没有接入 Unity、正式配置或玩家档；未修改 M4 ZIP。
- 武器只验证静态单姿手持图，未扩到走跑、横斩或全动作帧。
- 上衣只验证 24×24 图标和选择状态，未接角色身体分层。
- 不能据此宣称完整动作实装或正式工程采用。
