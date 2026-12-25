# M4 隔离试玩 · 工坊缺料与升阶确认

2026-12-25 19:34 上海，`D:/dnf`，`master` @ `ffbfc53`。交给汇合组使用，未改上游、正式工程、配置、数值或玩家档，未启动 Unity、联网或提交。

## 接入

`runpy.run_path(str(m4 / 'play-craft/apply.py'))['install'](adventure)`，传入新的私有 Adventure 副本目录，支持 `.cs.in` 或 `.cs`。沿用 `play-routes` 路径和链接守卫，拒绝重复安装。只在 `CampaignHud` 原 `else Workshop();` 前插入 `else if (tab == 2) CraftGuide();`，保留该锚点并追加 `CraftGuide.part`。装备 `tab == 1`、手记与其他入口留给对应组。仅 `tab == 2` 时 `page = -2` 标记工坊会话，原 Esc 和返回都置零；重新打开、服务替换档案会作废旧确认。`CraftProbe.cs` 仅测试用，不复制进玩家工程。

制作 / 升阶页默认聚焦第一种缺料；点材料看房号、房名和剩余来源。材料读服务库存，重复成品按 `MaterialBudget` 显示预留；图纸按 `HasBlueprint`、成长表或首通凭据提示。保底只读 `firstClears.grants`，随机只读绑定 `optionalPool` 下非保底物品，不猜概率、抽中结果或重复掉落。`clear:` 决定首通已领；只有勘察经验且可补打的节点保留物资。现表最大两种材料、四条来源，若扩充材料种类须重排按钮。

同名装备按背包全局 `#1` 起标号，与装备组一致。选择、核对时显示当前占用和共用预设；确认才把实例 `instanceId` 传给 `Ascend`，制作同样确认才调用 `Craft`。失败保留同号重试，取消不消费。工坊不发奖、不改规则。

## 复验

根目录 `python -B .agents/plans/m4/play-craft/verify.py`。依赖本机 17:36 私有汇合副本 `m4-join-review/inputs.json`（SHA-256 前 12 位 `3b3620b46fa2`）及对应脚本和配置 `59cd4d94707f`。仅复制清单校验通过的运行源码与 JSON，写入全新 `.agents/tmp/m4-play-craft/run-*/`。本次 `run-huoka94u` 退出 0：

- 两种安装结果逐字节一致；重复、旧包与源目录守卫通过。再叠 `play-routes`、`play-practice`，Unity Roslyn + .NET Standard 2.1 离线编译通过。
- 实际工坊 partial + 模拟绘制和按钮 + 真实服务与合成临时档：14 制作、2 升阶逐项检查来源；新档铁矿剩余保底 12、灰木 10；守门残片保底 2 与随机另计；勘察补打、首通机会用尽、材料预留、一次制作、满包拒绝新增、取消与 Esc 通过。
- 满包 5 件同名目标：跨页选 #8（A/C 共用），中途换预设作废旧确认，重新选后 0→1→2 阶、强化 +2 不变，只有该件升阶。制作和升阶各锁 `.writer` 模拟保存失败，核对内存及主档、备份不变，解锁同号重试仅提交一次，重载一致。
- 探针检查面板内矩形边界、重叠、估算字宽；不代表 Unity 真实字体、鼠标手感、整合装备与手记或玩家构建验收。未做真人试玩。

token 用量或压缩阈值不可读取，无法精确判断 90%；由主会话统一交接。
