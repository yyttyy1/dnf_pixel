# J46 · 手持武器、换装与人物动作共用一份姿势

在装备页给当前剑士装上暮铁长剑，镇内下次绘制时，他原来的手势、步伐和衣袖都保持，只把旧剑换成蓝穗月镡的弧刃。把预设切到断门锋，手上立刻成为带赤晶的厚脊剑；进副本后从起跳、斩击到被击倒都用这把。试穿阔袖不会把剑换回衣橱原剑。女召唤师同理，四根短杖保持 C3 星钥剪影，另一手仍能向伙伴发令。

## 1 · 谁决定手中拿什么

**战役档是唯一装备来源。** `GameProfile.classId` 与 `activePresetId → CombatBuildFactory.ActivePreset(p).weapon → inventory 中 instanceId 相等的 ItemInstance → itemId → catalog.Item(itemId)`。经 `catalog.CheckEquipment(p, def, "weapon", out reason)` 的槽位、解锁、等级及 J20 职业校验后，按 `(classId, itemId)` 查 [visuals.csv](visuals.csv)，当前 `WeaponVisualId = itemId`。J20 的 `CharacterClassCatalog.ForClass` / G08 的 `SummonGrowth` 在创建职业专属物品目录时做同源映射，渲染不得把剑士错误佩戴的剑临时转换成召唤师法杖。旧档职业缺失由 J20 迁移为剑士。J16 本身只有四剑。

| 剑士 B1，沿用已认可 I1 v02 | 女召唤 C3，短杖以星钥表现 | 识别重点（原生尺寸、镇内 7/16 都要可辨） |
|---|---|---|
| 旧制短剑 `worn_sword` | 练习短杖 `worn_staff` | 磨损直刃、铜十字和红布双结；原形星钥与短齿 |
| 巡林人短刃 `watchman_blade` | 巡林短杖 `watchman_staff` | 叶翼护手和上挑锋；双叶齿与开口星冠 |
| 暮铁长剑 `tempered_blade` | 暮铁杖 `tempered_staff` | 蓝穗、月镡、细弧长刃；蓝晶月牙和长叉齿 |
| 断门锋 `gatebreaker_edge` | 断门杖 `gatebreaker_staff` | 厚脊斜锋与赤晶金环；门扉冠和双层金环 |

角色等级和 `requiredLevel` 只管能否穿戴，不按等级猜形制；同为普通品质、同需求等级的前两把也必须有不同轮廓。`rank` 是升阶，不当强化。战役里 `CombatBuildFactory.WeaponLevel(p,item)` 或当前档 `service.EnhancementLevel(item)` 读**角色共享炉阶**，未进战役的旧制才用 `item.enhancement`，两者不相加。即使强化操作选了背包中别的剑，当前佩剑的炉阶也可能更新；`EnhancementFailed` 仍有 `Ok=true`，以提交后的实际值为准。拟用武器内部装饰蒙版表现：+0 原样、+1 护手铆钉、+2 两道短饰线、+3 再添小徽记。若空间太小则只在卡片标精确数值。强化装饰不改轮廓、握点、技能范围或预警亮度。角色等级上限变化不影响这套映射。

**衣橱独立。** `world.Look` 与 W1 `.wardrobe` 的低位继续决定剑士衣袖；高位仅保留旧偏好，初次升级提示「已跟随装备，可在衣橱重新选择剑装」。默认跟随实装，既有四字节文件只读兼容、不随换装自动重写。快捷切换仅改袖；试衣镜使用自己的姿势和草案，不推进 `world.Motion`。确认袖子按原 sidecar 原子保存，失败镜外不变。后续可显式选择 `h11_wide` 覆盖，绑定当前角色代次与当前实例，仅在 `blade_b1` 且资源齐全时有效；推荐先仅会话内有效，切实例、卸下、换角时清除，重新进入不自动启用。更换至同一实例的预设可以保留。装备页并列显示「已装备：暮铁长剑」「外观：嵌金宽脊剑 · 恢复跟随」，皮肤不影响有效炉阶或数值。首批无完整皮肤帧时隐藏覆盖入口。

**空槽与错误分开。** 真卸下得到 `none`、无强化装饰，无剑无杖，镇内提供放松手型，战斗维持原规则允许的动作，后续补空手姿势；不能偷偷装备新手剑。缺实例/非法职业/未知物品交给存档校验，绝不改写装备。已提交装备缺图时，显示当前职业无武器身体并明确提示「武器外观资源缺失」；不能展示上一把、跨职业借图或给旧合图叠第二把。资源缺口阻断发布。皮肤缺图回真实武器。

## 2 · 刷新和战斗快照

[Projection.cs](Projection.cs) 是不依赖 Unity 的可编译参考接口。每个角色视图一份 `HandProjection`，初始化时注册八条只读美术映射。传入的 `seat` 用稳定席位 ID 加本次角色加载代次，重建同名角色也要变化。`Refresh` 返回 `true` 时以 `Current` 一次性重绑全部层；值类型快照不包含档案、背包实例、贴图或可变引用。

1. J16 `ProgressionService.CommitLocked` / `TryCommitAtomic` 在 `SaveCandidate(candidate)` 成功后才替换 `Profile`。以**已发布 Profile 的引用变化**作为信号，不在保存锁内调用 UI。所有路径（装备、卸下、`SwitchPreset`、G03 `ApplyOutfit`、工坊强化、重载、还原）均覆盖。`FixedOutfit.Fit(copy)` 或 `GearChange` 只预览副本。`ApplyOutfit` 是真实穿装事务，`WearWardrobe` 是外观确认。
2. `M4Game` 在读档及 `InitWardrobe()` 后初始化；`CampaignHud` 镇内每次实际角色绘制前（包括试衣镜、白石小径等旁路）调用 `Refresh(seat, game.Service, world.Look, explicitSkin)`。IMGUI 同一帧重复绘制不重新扫描背包，失败/取消无信号，无关事务即使换档也按最终值去重。装备按钮成功后可立即刷新卡片，不以按钮回调为唯一入口。
3. 出战和 `CreateBuild()` 从同一次已提交档取值，进入房间前强制检查并复制 `Current`；从章节、回响、终局和练习入口显式传给各自视图。不要在 `Awake` 预建视图时永久固定，也不要在每帧战斗中读取静态 `BattleHeroArt.Outfit`。当前战中禁换，重试及连续房间沿用同一快照；回镇解除、重新读当前档。离线试炼没有玩家档时显式指定试炼外观来源。联机按角色分别保存验证后的展示快照，不复制玩家存档，不让外观控制判定。
4. 逻辑键包含席位代次、职业、预设、实例、物品、有效强化、升阶、衣袖和覆盖；图像缓存键只要图集版本、骨型、帧键、部件、视觉 ID 与饰纹级别。同款不同实例更新绑定却能复用图像。换装前预载候选，加载结果带席位代次和序号，丢弃迟到结果；资源异常不能回滚真实装备或重入存档服务。切角、离图时释放无引用的切片和暂存预览。

## 3 · 五个可换槽，多个绘制通道

Sprite 插槽保留逐帧像素动作，不依赖 Spine 运行时。**角色动作给姿势，部件只提供该姿势所需的图层**。所有槽使用同一 `poseKey`、时间轴、脚点与朝向。禁止各自启动 Animator、补间骨骼旋转、单独缩放武器或按不透明矩形居中。

| 可换槽 | 依赖与边界 |
|---|---|
| `Head` | 头型、头发、头饰和脸底；按上身颈点连接，给出五官锚。前发可压手臂。 |
| `Expression` | 眉眼嘴；引用头部面部锚，眨眼可换表情索引，不移动头或手。 |
| `UpperBody` | 躯干、衣袖、手套、手指；给出颈、腰、主/副握、自由手和手指遮罩。衣袖换色不动手；改变握法须提交新姿势变体。 |
| `LowerBody` | 腰缝、裤裙、腿、鞋；支撑脚和跳跃根沿用动作稿。原武器遮挡的衣裤、鞋必须先补齐。 |
| `Weapon` | 柄、护手、刃/星钥；前后片、强化纹属于同一物件。握柄区以姿势为准，长度差异放在护手外侧。 |

按帧给出**有序绘制片段**，同一槽可出现多次。例如后光 → 后发、远肢与下身 → 后袖 → 武器 → 前袖、遮挡衣摆、压柄手指 → 前发/表情 → 前光。穿身动作可将武器拆为前后互斥片或给出深度遮罩，同一像素不重复加色。伙伴、影子、刀光、护阵、命中反馈和 UI 另绘，不能成为换装槽。Unity 战斗角色用一组内部排序的 SpriteRenderer，整组复用原 `round(Y)×3+2` 深度，避免直接加若干全局层号穿进邻人；脚下阴影按地面，跳高只加一次。镇内 IMGUI 在原居民前后两次绘制之间按同一目标矩形依序绘制。保持 Point、Clamp、32 PPU、无 mipmap、透明边距与 Alpha。

**J47 样例适配。** 读取 `J47/index.json` 的 `frames[].key`。默认 `body → sleeves[sleeveId].back → weapons[visualId].image → sleeves[sleeveId].front → hands`；`weaponBehind=true`（横斩 0–205 ms）改为 `weapon → body → sleeves.back → sleeves.front → hands`。以 `base/sleeve` 和四剑/`none` 自由组合。`body` 暂合并不变的头、表情和下身以验证换袖换剑；以后仍从五槽源稿独立导出。`i00` 原剑遮住的膝靴复用 I1 `parts/reveal.png`。H11 的增量替换只适合新轮廓完整覆盖旧轮廓；窄刃和空手必须从无武器底重组，不能用差分擦除被盖住的人体。

**J38/J48 适配。** 合读 `J48/index.json`（152 条）和 `bridge.json`（64 条）。按 `body → weapons[visualId].image → hands` 画，分别对应 J38 `BehindWeapon → Weapon → InFrontOfWeapon`，以 `focus` 划分。同帧的 `Spirit`、`FX` 由前景带入，只绘一次。握点取 `grip`，发令点 `gesture`。J38 `weaponTip` 是齿端（J46 索引 `tip`），`weaponBow` 是原星冠中心（J46 `bow`）；新武器杖首发光位置必须取 **J48 `weapons[visualId].tip`，即该武器的星冠中心**，不可接到齿端或固定沿用旧杖。空手不发杖首光，必要的动作提示绑定手势。

## 4 · 帧索引及像素坐标

[anchors.jsonl](anchors.jsonl) 每行一个姿势，`key, canvas, foot, gripMain, gripOff, guard, tip, pommel` 为公共字段。空值表示不使用或缺该语义；`tip` 为**基准稿**参考方向，不约束新武器长度。武器自身每姿提供 `mountMain, mountOff?, guard?, tip?, pommel?, handleMask, rect, trimOffset`；`gripOff=null` 表示单握，自由手不是第二握点。打包使用可索引数组或生成表，JSONL 是构建清单，运行时不逐帧解析文件。

统一左上原点、X 右 Y 下的原生像素。`foot` 是绘制脚点，独立于美术画布 `pivot=(128,192)`。镇内 `ground=(128,179.5)`，整组按 7/16 采样为 112×84，目标脚点 `(56,79)`；普通战斗按 `hero/build.py` 取 `(128,180)`，图集裁切还原 `left=128-px, top=180+py-h`，左下图集切片的 `px,py` 不是手。战斗待机按源稿 256×192 → 308×230 后裁去左 26、上 36；索引中 `resampled=true` 已折算。三渡 `(128,180)`，J14 是 336×186 画布 `(100,178)`，其左下 pivot 为 `(100,8)`。

预绘武器与身体同框时，主握吻合无需移动；独立裁切时先还原全框，`offset = gripMain - mountMain`，所有武器片和装饰统一加 `offset`。主握要求原生像素误差 0，副握每轴最多 1 px，不达标回修柄形和透视稿，不能拉动手腕。面向左的剑士围绕脚点**整组镜像一次**，像素中心 `x' = 2×foot.x − 1 − x`，例如镇内 `255−x`；连续空间相对脚点只变一次符号。C3 站街共用斜站，走、跑、衔接按左右独立键，不翻第二次。所有层先在同一网格合成，整体最后取整，避免手和武器分开舍入。

`X/249` 主握 `(160,130)`、副握 `(152,130)`、护手 `(165,130)`；换剑保持 8 px 投影握距，横挥平刃。到 `X/362` 两手、护手、剑尖和尾全部投影在 `(137,138)`，方向向量为零，使用透视缩短/遮挡专稿，不能归一化方向或补画一整把竖剑。`inspectOcclusion=true` 标注 H11 有原生疑点的有效帧。`X/200、205、356、362、368、373` 换剑允许一瞬无可见差异，用握点与邻帧审核。手势、刃面转向和肩腰必须由原动作帧表达。
