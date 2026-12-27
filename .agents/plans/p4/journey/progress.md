# 40 · 完整游戏路线与验收矩阵

2026-12-26 上海，`D:/dnf`。交付[策划 4.0 路线](../../../../docs/策划4.0-完整游戏路线.md)、[72 组空白验收清单](routes.csv)、[生成与核对脚本](routes.mjs)。职责限方案与证据复核，没有运行时脚本或资源要拷贝。主会话可直接在交接里链接路线；工程构建和实机验收仍由主会话汇总。

首章普通/修桥/修钟，后三章 A/B 各一，三套构筑 chase/build_a、guard/build_b、flow/build_c，合计 3×8×3=72 组。均为无隐藏主线，第一轮不算试炼、重试和补打。普通线有 16 个战斗节点，桥/钟有 14 个；后两条通过 `claim:route_survey` 补四行首章台账，不能计为击杀。合计 1,056 个预期战斗胜场。单路线预期 36 个必需奖励、90 级，胜利确认后重启可再战。隐藏回访、操作手感、真人和双机另验。

仓库根执行，脚本只读。第一行把空模板送往标准输出；第二行读取 routeqa 导出的标量 CSV，末参可替换为该组独立跑次的 `matrix/results.csv`。

```powershell
node .agents/plans/p4/journey/routes.mjs Assets/Data/Campaign.json Assets/Campaign/Runtime/Adventure/CampaignTables.cs
node .agents/plans/p4/journey/routes.mjs Assets/Data/Campaign.json Assets/Campaign/Runtime/Adventure/CampaignTables.cs .agents/plans/p4/routeqa/results.csv
```

实际验证：冻结版 B 和根目录四章配置均通过静态假设检查，含 16 间、12 怪、首领与四种保底材料、首章补差、六处岔路节点和 90 级终局入口。CSV 72 个唯一组合均为 `PENDING`，该文件是可复用的空表，切勿把它当成运行结果。脚本核对 routeqa 时拒绝重复、遗漏、构筑预设错配、战斗数或奖励笔数异常、缺失种子与时长、非 PASS。仅核对证据内部一致性，不核验对应构建指纹或亲自运行游戏。每轮重跑请保留构建标识、规则代码版本、配置哈希和实际种子。

本组仅写指定文档和 `.agents/plans/p4/journey/`，不修改共享记录、场景和玩家档。token 用量或压缩阈值不可读取，无法精确判断 90%；由主会话统一交接。
