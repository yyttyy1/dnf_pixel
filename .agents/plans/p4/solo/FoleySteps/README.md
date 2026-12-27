# 暮铃镇脚步试听

从工程根目录执行以下两条命令。只需 Node.js（本次 v24.16.0），零依赖，无录音、外部素材或联网步骤。固定种子重建 `.agents/tmp/p4-foleysteps/` 下同名 WAV。

```powershell
node .agents/plans/p4/solo/FoleySteps/render.mjs
node .agents/plans/p4/solo/FoleySteps/check.mjs
```

`foley.mjs` 合成弹性振动、频带噪声和短反射；`steps.mjs` 安排脚跟、前掌、鞋底摩擦、衣料、甲扣与不同地面的响应。`render.mjs` 用同一条路线编排三套试听，`check.mjs` 单独读取成品检查 PCM、长度、落脚时点、峰值与接缝。

| 目录 | 听感设计 |
|---|---|
| `a` 轻皮靴 | 利落点地、清脆收脚，鞋底偏硬，摩擦短。 |
| `b` 软底旅靴 | 脚跟到前掌的滚压更慢，衣料轻擦和出脚的细响更明显。 |
| `c` 轻甲战靴 | 厚实落地，金属扣延迟轻响，部分脚步带一次较弱的回弹。 |

| 每版试听 | 地面与步态 | 长度 |
|---|---|---|
| `walk.wav` | 镇石路步行 | 8 步 × 600 ms = 4.80 s |
| `run.wav` | 镇石路跑步 | 24 步 × 210 ms = 5.04 s |
| `wood.wav` | 木板栈桥跑步 | 24 步 × 210 ms = 5.04 s |
| `dirt.wav` | 土路步行 | 8 步 × 600 ms = 4.80 s |

单步路径为 `variations/{a,b,c}/{stone,wood,dirt}_{walk,run}_{L,R}_{01..04}.wav`，如 `variations/b/wood_walk_R_03.wav`。每套有三路面、两步态、两只脚、每脚四种独立合成变体，共 48 个。步行单次约 452 ms，跑步约 194 ms。循环试听按脚换样，轻微改变时间、力度和音高，不改变整轮长度。

剑士走路依据同级 `WalkArt/DECISIONS.md`、`WalkArt/walk.py` 与 `.agents/tmp/p4-walkbuild/run-walk01/Project/Assets/Campaign/Runtime/Adventure/TownMotion.cs`。右向时以近脚为 R、远脚为 L；`w00/w12` 每 12 格 × 50 ms、`r00/r07` 每 7 格 × 30 ms 交替触地。推荐在**进入**触地帧时按当前地面取一个单步，左右各自洗牌、避免连取同一个。按动作跨帧事件触发，停步、撞墙和转身不续播循环。其他职业使用自身落脚帧。

本次离线检查：156 个 44.1 kHz 单声道 16 位 PCM WAV 通过，12 个循环峰值 −6.0 dBFS，144 个单步 −6.94 至 −5.05 dBFS。首尾各四个采样点为零。同场景三版 RMS 最大相差 1.64 dB。`monitor` 仅供频段加权对比，不是 LUFS。未接入游戏，真人听感待选。
