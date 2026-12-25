# 暮铃镇 · M4 共用短音试听 01

双击 [index.html](index.html)，无需安装依赖或开服务器。保持 `wav/`、`mix/` 与页面相邻。点「连击中的双警」听预警，再点「交锋辨识」比较格挡和破招。卡片可按中文名、事件或攻击 ID 搜索。一次只播一张；Esc、失焦、音量归零都停止播放。桌面页面的音量只影响试听，不写游戏设置。

## 取用范围与来源

- **仅导入 `wav/` 下 44 个单音**。皆为本包从零合成的非音乐短音：`synth.mjs` 按 ID 固定噪声种子，组合扫频、动态带通噪声、非谐模态共振、木石敲击与碎屑，去直流、渐入渐出后量化为 48 kHz / 16 bit / 单声道 PCM。`events.mjs` 为每个音色的独立配方。无外部样本、录音、曲谱、旧八音采样或候选技能专音。
- [bank.json](bank.json) 提供文件、时长、优先级、SHA-256、触发条件及别名。`shape` 为界面用的按条归一化波形，仅能比较形状。`examples`、`mix/*.wav` 是合成监听样例，不进游戏。文档、脚本和页面也无需导入。
- 事件依据：[事件表](../play-sfx/events.md)、[汇合候选](../play-audio-join/README.md) 及只读 `Candidate/Program.cs`、四章 `CombatConfig.json`。只读取信号定义，未修改工程、设置、旧包或玩家数据。

## 接线顺序

1. 已通过业务校验、合并与去重的 `(kind, detail)`，先取 `detail[kind][detail]`，未命中则取 `join[kind]`，未知 kind 静默；按 `cues[].id` 查 `file`。例如 `Warning + rift_flash → WarningFlash`。`RepairSuccess` 的 `bridge/clock` 与 `CraftSuccess` 的 `craft/ascend` 是建议的细分值；缺少来源时只能用默认声。三种事务失败都复用 `UiError`，每次失败只发一次。
2. `trial` 是机制归并后的别名，不能直接用原始文本触发。胜利先验结局提交或合法再战，换阵与第二印、打断按表合并；脉冲只在预告边沿放行。`cues[].source/rule` 包含扩展观察点，未暴露实际结果时不接。`joinPriorityDToB` 仅记录原夹具漏分的七项，实际取 `cues[].priority`。
3. [叠播样例](mixes.mjs) 用 A 专属两路，满时保留最先落地者。B/C/D 共四路，抢占最低优先级最早尾声，低级不抢高级。样例里 A 发声时其他音效 5 ms 内降到 0.38，A 结束保持 35 ms 后 105 ms 恢复，全组预留 0.8 输出系数。上述为试听混音，不烘焙进单音。实际 `sfxGain` 只乘一次，只有放行的 A 才通知音乐让位；音乐规则见[场景表](../play-bgm/scenes.md)。

## 复现

从项目根目录运行，Node 24、Python 3.13 标准库，无联网依赖。首行会在本包内重建 WAV、清单和页面，仅校验时跳过。

```powershell
node .agents/plans/m4/sfx-demo/render.mjs
python .agents/plans/m4/sfx-demo/verify.py
python .agents/plans/m4/sfx-demo/verify.py --sources
node .agents/plans/m4/sfx-demo/browser.mjs
```

`--sources` 需要本机的 `.agents/tmp/m4-play-audio-join/` 和 `.agents/tmp/m4-play-build-next/`。末行可选，可在命令末尾加 Chromium 可执行路径替换默认 Edge；独立测试配置、两张截图和 `browser.json` 仅写 `.agents/tmp/m4-sfx-demo/`。
