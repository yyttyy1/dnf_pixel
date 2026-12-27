# J30 单机 Windows Player · 2026-12-26 上海

工作目录 `D:/dnf`，`T=.agents/tmp/p4-solo-player/solo-748qzss5/`。输入 `.agents/tmp/p4-j30/Project` 五目录 2,235 项及私有副本逐项匹配 `candidate.sha256`（SHA-256 `ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c`）。未写正式工程、源候选和真实游戏档。

首个断点：`T/build.log` 第一次原依赖清单离线构建在 `com.unity.feature.2d` 解析失败，未进入游戏。第二次只在副本按锁表展开 2D 依赖、采用 J07 本机同版缓存，改独立产品名 `OfflineQA-solo-748qzss5` 隔离原生设置。在本地 Windows Unity `2022.3.62f3` 以隐藏 `-batchmode -nographics -executeMethod BuildCampaign.Build` 启动；`T/offline.log` 第 96 行本地解析 0.52 秒，第 15204 行 `Build Finished, Result: Success.`，第 15218 行 `M4 player ready`，第 15468 行正常退出，47 项音频导入检查通过。产物 `T/Project/Builds/Campaign/` 没有游戏存档。

测试运行在另一份新拷贝。用本次 Unity Player 自己生成的 `1900b0aP.dag/DnfPixel.Campaign.rsp` 和同版编译器加装临时驱动，模拟 `UnityKeyboardAdapter` 的按下、按住，记录 IMGUI 次数和名册按钮返回；无图形模式没有 IMGUI 时记录等价回调和文本注入。游戏逻辑、伤害、移动、存储与场景保持原实现。在可执行文件旁独立 `CampaignProfile/` 存档。不代填设备、真人、图像、声音、联机或发布验收。

## 剑士补测 · 已封存

旧 [evidence.txt](evidence.txt) 两次首战保存成功后出现 `SpriteRenderer.get_sprite → CombatSliceView.Dispose → M4Game.OnDestroy` 空引用。给 J30 的唯一产品改动是 [close/CombatSliceView.Dispose.patch](close/CombatSliceView.Dispose.patch)：EnemyView 保有动态遮罩与轮廓精灵，替换和释放均直接按资源操作，退出时不再访问已销毁的渲染器；重复 Dispose 立即返回。私有副本 `git apply`、`git apply -R` 与重贴均按字节验证。若已接入此差分，勿重复应用。原 J30 清单 2,235 项回查通过，未改根工程、候选、原构建、原记录或旧合成档。

`C=.agents/tmp/p4-solo-player/close/`。同一离线 Windows Player 复制至每次新的 trial 子目录，原 EXE 和产品名不变；用原 Roslyn 参数重编译 `DnfPixel.Campaign.dll`，替换单文件补丁与临时按键驱动。`-batchmode -nographics -noaudio`，IMGUI 为 0 时用真实名册回调及注入姓名；三四章驱动设置 `Time.captureFramerate=30`，游戏仍按原 `unscaledDeltaTime` 驱动。Null 设备的 Shader 不支持日志不作渲染验收。组合结果由 [close/report.py](close/report.py) 复核，见 [close/evidence.txt](close/evidence.txt)，以下成功进程退出码均为 0、完整日志无异常。

| 私有 trial | 实测 |
| --- | --- |
| `trial-vt9f4c4k` | 新建剑士 → 首战 → F5 → 暂停菜单确认保存退出 → 重开 Lv2 / 1 场。 |
| `trial-6xruzbwb` | 首战预警生成后强制先毁两渲染器，跨帧确认两精灵两纹理仍在；同帧调用 Dispose 两次、跨帧第三次后四资源全销毁，再正常 OnDestroy。 |
| `trial-abakcoyb` | 另一路复制 `T/driver-z13pnfa8/profile-readc3` Lv20 / 8 场，重开 → 东泄口 → 四战与交付 → 重开 Lv35 / 12 场。 |
| `trial-fag6sw_d` | 从上一步读档快照走晨星台、四战与交付，重开 Lv50 / 16 场。 |
| `trial-7wexe6zk` | 同一 Lv50 角色经南门标路、南街阵、候钟埠、双钟院，起拍至留痕六段，精挡和破势打断倒流，抹平者 HP=0 → Z 首胜确认 → 南门尾页 → 保存退出 → 重开已通关。终局前后 payload 仅追加一次 `ending:ENDGAME_TRIAL`。 |

五组重开前后均为 5 文件逐字节一致。旧一、二章不是用修订 DLL 全重跑；首次第四章因按键驱动距离错误空挥超时、首次终局寻路帧限不足、第二次未格挡倒流后战败，均保留在摘要末尾，不计为成功。仅修驱动按键或等候上限后复跑，无改档。其他分支、未注入 DLL 的正式构建、真人、图像、声音和网络未验。

在工程根用 `python -B -X utf8 .agents/plans/p4/solo/Player/close/play.py` 后接 `new fresh reopen`、`new dispose` 或 `c3 readc3 chapter3 readc4 chapter4 readfinal finale ended` 可复跑（依赖保留本机离线构建和旧合成档）。删除新副本即可撤销驱动；勿将驱动及其 DLL 合入。token 用量或压缩阈值不可读取，无法精确判断 90%。
