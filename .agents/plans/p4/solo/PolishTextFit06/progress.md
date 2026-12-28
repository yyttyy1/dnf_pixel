# 多语言空间 · 独立控件与短文本

父本为 `.agents/tmp/polish-join06/preview-4_55ky50/Project`，仅向本组 `overlay/Assets/Campaign/Runtime` 提交 10 份源文件。共同测量入口见 `PolishTextCore06` 的 `TownFrames.MeasureText`、`TownFrames.FitText`。合流 `preview-11c7uwo8` 的 272 份 C# 编译通过，`compile.log` 为空。

- `Adventure/CampaignHud.cs` 中 `UiCaption` 按 GUIStyle 实际内边距和字宽适配短标签与独立按钮，回绘后恢复样式。按钮按实际字号计算纵向校正。图鉴、剑技场、大厅、对决和纸墨城镇页面接入。
- `Input/KeyBindingOverlay.cs` 将每个动作与当前键名分栏，不再按字符数补全角空格；保留统一的行热区、选择状态、改键和冲突处理。设置提示和状态利用原有空白。
- `Adventure/GateAtlas.cs` 的章节名条、首胜奖励和路线前缀可按实际文字宽度调整，金币、经验分区独立；单页时让出翻页区。`Features/Market/BattleResultHud.cs` 的短框、统计项和持有金额按实宽分配，标题装饰按实宽决定是否出现。长段落仍使用既有换行。
- `Microsoft YaHei` 优先，复用同一组系统字体回退。按键设置和 `Adventure/RiftCues.cs` 创建独立字体时使用此列表，主界面的共享字体在第一次创建样式时应用同一列表。保留 `M4Game.cs` 冻结入口。此机使用 Pillow 核对 `msyh.ttc`、`malgun.ttf` 和 `YuGothR.ttc`：雅黑有 `AaÉøßぬがホビ`，韩文 `한글전투` 需回退，`Malgun Gothic` 可提供这四个字形。这不代表其他电脑安装了同样字体。

界面预留译文空间，不含整套译文、语言切换器、用户设置或存档改动。玩家实拍验收由合流、样式和 QA 组负责。

第四层初稿实拍 `.agents/tmp/polish-buttonstyles06/preview-nbp4f1nd/0183-BINDINGS.png` 中，19 行动作列上下留白均为 11/10 像素，键名列为 12/9（17 行）、11/9（2 行）。底部两个按钮均为 13/13。已对 37 像素高的绑定行额外上移 1 像素，交合流重编，待新版复测。
