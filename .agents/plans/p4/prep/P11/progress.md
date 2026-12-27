# P11 · 女召唤师 C3 星钥手令 / 2026-12-26 上海

**离线素材已定稿，可交 J52 复核。** [打开本地预览](index.html) · [18 段原寸](preview-1x.png) · [4 倍细节](preview-4x.png) · [动作表](index.json) · [中断表](interrupts.json) · [检查结果](checks.json)。仅预制分层，未接战役、未启动 Unity 或 Player，未验真人手感。根工程 `D:/dnf`，`master@0ae590c`，工作区已有其他变更，未提交。独占本目录及 `.agents/tmp/p4-prep-p11/`。

## 供 J52 读取

- 18 段各自绘制左右两向，共 **36 序列、256 个姿势键**。256×192 真透明 RGBA，32 PPU，左上原点，按 J21 `SummonArt.Ground` 与 J38 取 `ground=[128,179.5]`，画布 `pivot=[128,192]`。Point、Clamp、无 mipmap。脚点只由战斗根节点移动，`dx=0`，不要套用剑士战斗脚点或再镜像。
- `index.json` 沿用 J48 的 `body → weapons[visualId].image → hands`；1,337 张去重分层图在 [layers](layers/)。`key=id=summoner/battle/{action}-{outcome}-{right|left}/{两位帧号}`，`clips[clip].frames` 给出有序帧键。右手为主握，左手发令，`gripOff=null`。面左时持杖臂在后，手掌仍盖柄。预览页可暂停、逐帧、慢放、改朝向、换装备、换肤或标记锚点。
- [parts.json](parts.json) + [parts.png](parts.png) 保留 1,748 个原生拆件。按 `frames[].stack` 数字顺序读取 `pieces`，把 `rect=[x,y,w,h]` 无缩放贴到原画布 `xy`。`Head / Expression / UpperBody / LowerBody / Weapon` 五槽分通道。`focus` 是练习短杖，替换时直接在该位置改绘所选完整武器层，`none` 跳过，不能和三层快捷合成同时绘制。
- [palette.json](palette.json) 用 J55 的六套肤色和线性扫描段 `[offset,count,…]`，`offset=256*y+x`。合并 `masks.summoner['P11/'+图层路径]`，换色作用于原尺寸 `body/hands`，在叠杖前进行。逐帧排除表情层的腮红、眉眼、嘴；不对拆件裁切坐标直接套整画布蒙版。
- `joints.nearHand=gripMain`，`joints.farHand=gesture`；`effect.byWeapon[id]` 取本杖 `weapons[id].tip=bow` 冠心，`teeth` 为齿端。空手三项皆空，发令改取 `gesture`，禁杖光。`effect.guard` 为正面展示点，`effect.ground` 为阵脚，实际受击来自 J21。按接受时刻的角色、朝向、武器与动作采样转为世界坐标；生成后阵、弹、伙伴由各自系统管，不随收手倒退。无伙伴、常驻精灵、影子、攻击特效或 UI 烘入。未使用旧试炼 `mageart`。

## 动作时钟与中断

120 Hz；每帧覆盖 `[tick,tick+durationTicks)`，`ms/durationMs` 是时间换算，不能取整反推逻辑。按 J21 `SummonSignal` 的 `Kind + Outcome` 查 `clips[].cue`，**接受指令当拍即帧 00**。`SummonPact.Age` 提供相对时钟；`s.Cast` 不含具体命令身份，不能单靠它选图。握杖在后，发令手分别前指、上挑、下压；蓄势收拢，续约开掌后回收。默认键名仅供辨识。

| 分支 | 实际回执及取样 |
| --- | --- |
| X 手击 | `summon.command.basic / cast` 40 拍；有伤害才有同拍 `summon.hit.basic / success`。空挥也有动作。 |
| X 合击 | `summon.command.rally / cast` 60 拍，伙伴 `Burst=50`，该边界另立帧。各宠 `summon.hit.* / rally` 独立，`summon.combo.success` 只反馈一次，不能重播主人动作。 |
| A 火狐、S 铃鸮、D 矿甲犰 | `summon.command.ember / summon, renew, pursuit`；`mist / cast_and_summon, renew, intercept`；`stone / summon, renew, bash` 各 60 拍。铃鸮第一次立契同时截令；伙伴若命中，当拍回执，普通 `Attack=62` 独立。无目标时已受理指令仍可出姿势，不补命中。 |
| 确认前 4 段 | X 满共鸣且有宠，或该宠在契约末 360 拍，才可能开启 `*-hold`。首拍 `holdAge=1`，第 1–35 拍采样 `age-1`，第 36 拍持续按住才确认，直接换已受理动作。早松按 J21 实际短按结果，蓝量、冷却、目标不足或契约过期时不伪造受理。**J21 的 holdAge 目前是私有数组**，接入前需由上游暴露只读状态；无此信号时跳过预备段，只播真实受理。 |
| Z 护阵与两种格挡 | `summon.command.ward / cast` 独立 108 拍，按 `108-Ward` 采样，非 `Cast`。年龄 0–17 且迎面才精拦。只按首次 `summon.guard.success / success 或 perfect` 启动 24 或 30 拍强调姿势（美术时长），至多播到护阵结束，余段回护阵实龄。后续普通挡击不重开精拦。交互消费按下沿时不播。 |

任何帧可中断，细则见 [interrupts.json](interrupts.json)。同拍多条已受理命令保留全部事件，身体建议取最后的 `CommandSequence`，格挡按实际回执顺序及原 `WardSequence` 对号。受击、倒地、瞬移或离地切 P12，不补播已被盖掉的指令；护阵剩余时间按原状态继续。暂停固定时钟，撤销的蓄势丢弃。失焦、退场、切人、死亡、清房、重试或换 `RunId` 清本包缓存。重复绘制、换装、跳帧不发事件。地面移动施法时须由 J52 实测脚滑、遮挡和相位；后四招由 J25/J52 另核。

## 重建与证据

原创像素源为 [score.py](source/score.py) 的关节节奏、[rig.py](source/rig.py) 的自由手与头脸、发束、衣摆和深度控制。只读复用工程 C3、J38 原生画笔与头部模型、J48 四杖和 J55 蒙版规则，依据 J46、J21；[inputs.json](inputs.json) 路径相对 `.agents/`。预览用微软雅黑。根目录依次执行（实测 Python / Pillow 13、Node 24、Edge）：

```powershell
python -B .agents/plans/p4/prep/P11/source/build.py
python -B .agents/plans/p4/prep/P11/source/check.py
python -B .agents/plans/p4/prep/P11/source/review.py
node .agents/plans/p4/prep/P11/source/browser.mjs
```

重读导出物，36 序列覆盖 1,884 拍，1,280 种装备合成；拆件重组与快捷层逐像素一致，空手无残留，五种结果可区分。掌盖柄、冠心可见、指尖与脸不相交；练习 / 巡林 / 暮铁 / 断门最少可见 197 / 251 / 278 / 311 px。448 份蒙版逐像素比对，五级实用色全覆盖。静态核对 J21 源码常量与分支，未执行 C# 战斗。浏览器离线实测 18×2×5=180 种切换不重启时间，另核六肤色、锚点、逐帧、¼ 速与恢复播放，无页面异常或加载失败；截图 `.agents/tmp/p4-prep-p11/review.png`。未验证战役运行时或人工体验。

token 用量或压缩阈值不可读取，无法精确判断 90%。此包按独占约定用本页交接，不另写共享记录。
