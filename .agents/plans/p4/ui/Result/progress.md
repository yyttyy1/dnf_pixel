# 战后结算 · 2026-12-27

`Result.patch` 在 Journal 后、Hub 接线前替换 `ResultMenu()` 的布局，调用 `Runtime/BattleResultHud.cs`。沿用原战斗与确认流程，展示结算凭据、待保存、失败、再战、回响和终局；重试及回镇由已有接口处理。

`sword-revtwq0e` 的 Campaign 离线编译通过。实包待验保存失败重试、门外退出、首胜与重入不重复发奖。接入、证据和整包回退见 [Hub](../Hub/progress.md)。
