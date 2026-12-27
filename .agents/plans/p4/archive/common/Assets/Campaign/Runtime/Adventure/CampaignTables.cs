using DnfPixel.World; using M4.SoloTrial; using M4.ClaimPrototype;
namespace DnfPixel.Adventure { internal static class CampaignTables {
internal static readonly RewardRow[] Ledger = {
new RewardRow { RewardId = "c1_c01_clear", Trigger = "clear:C1-01", Kind = "encounter", XP = 60, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_q01_patrol_report", Trigger = "claim:patrol_report", Kind = "story", XP = 90, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_c02_clear", Trigger = "clear:C1-02", Kind = "encounter", XP = 120, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_q02_slope_survey", Trigger = "claim:slope_survey", Kind = "story", XP = 150, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_c03_clear", Trigger = "clear:C1-03", Kind = "encounter", XP = 190, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_q03_tower_route", Trigger = "claim:tower_route", Kind = "story", XP = 230, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_q04_tower_briefing", Trigger = "claim:tower_briefing", Kind = "story", XP = 340, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_c04_boss", Trigger = "clear:C1-04", Kind = "encounter", XP = 280, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_q05_chapter_close", Trigger = "claim:chapter_close", Kind = "story", XP = 420, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c1_h01_lamplighter", Trigger = "resolve:C1-H1", Kind = "hidden", XP = 80, Required = 0, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_c01_clear", Trigger = "clear:C2-01", Kind = "encounter", XP = 1524, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_q01_signal", Trigger = "claim:mine_signal", Kind = "story", XP = 1056, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_c02_clear", Trigger = "clear:C2-02", Kind = "encounter", XP = 1630, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_q02_dispatch", Trigger = "claim:mine_dispatch", Kind = "story", XP = 1162, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_q03_switch", Trigger = "claim:mine_switch", Kind = "story", XP = 1783, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_c03_clear", Trigger = "clear:C2-03", Kind = "encounter", XP = 2240, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_q04_bell", Trigger = "claim:mine_bell", Kind = "story", XP = 2255, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_c04_boss", Trigger = "clear:C2-04", Kind = "encounter", XP = 3100, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_q05_close", Trigger = "claim:mine_close", Kind = "story", XP = 413, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c2_h01_shift", Trigger = "resolve:C2-H1", Kind = "hidden", XP = 1450, Required = 0, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_c01_clear", Trigger = "clear:C3-01", Kind = "encounter", XP = 2580, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_q01_tide", Trigger = "claim:rift_tide", Kind = "story", XP = 1200, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_c02_clear", Trigger = "clear:C3-02", Kind = "encounter", XP = 3010, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_q02_sluice", Trigger = "claim:rift_sluice", Kind = "story", XP = 1901, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_q03_gate", Trigger = "claim:rift_gate", Kind = "story", XP = 3512, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_c03_clear", Trigger = "clear:C3-03", Kind = "encounter", XP = 4100, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_q04_record", Trigger = "claim:rift_record", Kind = "story", XP = 3523, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_c04_boss", Trigger = "clear:C3-04", Kind = "encounter", XP = 5900, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_q05_close", Trigger = "claim:rift_close", Kind = "story", XP = 1467, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c3_h01_ferry", Trigger = "resolve:C3-H1", Kind = "hidden", XP = 2590, Required = 0, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_c01_clear", Trigger = "clear:C4-01", Kind = "encounter", XP = 3100, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_q01_dial", Trigger = "claim:court_dial", Kind = "story", XP = 2581, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_c02_clear", Trigger = "clear:C4-02", Kind = "encounter", XP = 3500, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_q02_prism", Trigger = "claim:court_prism", Kind = "story", XP = 3800, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_q03_beam", Trigger = "claim:court_beam", Kind = "story", XP = 5171, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_c03_clear", Trigger = "clear:C4-03", Kind = "encounter", XP = 4500, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_q04_map", Trigger = "claim:court_map", Kind = "story", XP = 924, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_c04_boss", Trigger = "clear:C4-04", Kind = "encounter", XP = 7080, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_q05_close", Trigger = "claim:court_close", Kind = "story", XP = 1541, Required = 1, RepeatPolicy = "once" },
new RewardRow { RewardId = "c4_h01_star", Trigger = "resolve:C4-H1", Kind = "hidden", XP = 3000, Required = 0, RepeatPolicy = "once" },
};
internal static readonly RouteRow[] Routes = {
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 1, Trigger = "clear:C1-01", RewardId = "c1_c01_clear", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 2, Trigger = "claim:patrol_report", RewardId = "c1_q01_patrol_report", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 3, Trigger = "clear:C1-02", RewardId = "c1_c02_clear", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 4, Trigger = "claim:slope_survey", RewardId = "c1_q02_slope_survey", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 5, Trigger = "clear:C1-03", RewardId = "c1_c03_clear", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 6, Trigger = "claim:tower_route", RewardId = "c1_q03_tower_route", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 7, Trigger = "claim:tower_briefing", RewardId = "c1_q04_tower_briefing", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 8, Trigger = "clear:C1-04", RewardId = "c1_c04_boss", GrantMode = "direct" },
new RouteRow { Route = "standard", WorldRouteId = "mountain_trial", Step = 9, Trigger = "claim:chapter_close", RewardId = "c1_q05_chapter_close", GrantMode = "direct" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 1, Trigger = "clear:C1-01", RewardId = "c1_c01_clear", GrantMode = "direct" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 2, Trigger = "claim:patrol_report", RewardId = "c1_q01_patrol_report", GrantMode = "direct" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 3, Trigger = "claim:route_survey", RewardId = "c1_c02_clear", GrantMode = "backfill" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 4, Trigger = "claim:route_survey", RewardId = "c1_q02_slope_survey", GrantMode = "backfill" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 5, Trigger = "claim:route_survey", RewardId = "c1_c03_clear", GrantMode = "backfill" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 6, Trigger = "claim:route_survey", RewardId = "c1_q03_tower_route", GrantMode = "backfill" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 7, Trigger = "claim:tower_briefing", RewardId = "c1_q04_tower_briefing", GrantMode = "direct" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 8, Trigger = "clear:C1-04", RewardId = "c1_c04_boss", GrantMode = "direct" },
new RouteRow { Route = "bridge", WorldRouteId = "sentry_route", Step = 9, Trigger = "claim:chapter_close", RewardId = "c1_q05_chapter_close", GrantMode = "direct" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 1, Trigger = "clear:C1-01", RewardId = "c1_c01_clear", GrantMode = "direct" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 2, Trigger = "claim:patrol_report", RewardId = "c1_q01_patrol_report", GrantMode = "direct" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 3, Trigger = "claim:route_survey", RewardId = "c1_c02_clear", GrantMode = "backfill" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 4, Trigger = "claim:route_survey", RewardId = "c1_q02_slope_survey", GrantMode = "backfill" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 5, Trigger = "claim:route_survey", RewardId = "c1_c03_clear", GrantMode = "backfill" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 6, Trigger = "claim:route_survey", RewardId = "c1_q03_tower_route", GrantMode = "backfill" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 7, Trigger = "claim:tower_briefing", RewardId = "c1_q04_tower_briefing", GrantMode = "direct" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 8, Trigger = "clear:C1-04", RewardId = "c1_c04_boss", GrantMode = "direct" },
new RouteRow { Route = "clock", WorldRouteId = "bell_gate", Step = 9, Trigger = "claim:chapter_close", RewardId = "c1_q05_chapter_close", GrantMode = "direct" },
};
internal static readonly RegionLink[] Regions = {
new RegionLink { Chapter = "C2", AreaId = "echo_mine", EntryId = "C2-01", EntryLevel = 10, ExitLevel = 20 },
new RegionLink { Chapter = "C3", AreaId = "rift_vale", EntryId = "C3-01", EntryLevel = 20, ExitLevel = 35 },
new RegionLink { Chapter = "C4", AreaId = "moon_court", EntryId = "C4-01", EntryLevel = 35, ExitLevel = 50 },
};
internal static readonly NodeLink[] Nodes = {
new NodeLink { NodeId = "C2-01", AreaId = "echo_mine", EncounterKind = "teaching", Next = "C2-02", Side = "", RewardIds = "c2_c01_clear|c2_q01_signal", Name = "空车轨道", VisibleReturn = "矿灯架升起行车旗", RequiredLevel = 10 },
new NodeLink { NodeId = "C2-02", AreaId = "echo_mine", EncounterKind = "combination", Next = "C2-A|C2-B", Side = "", RewardIds = "c2_c02_clear|c2_q02_dispatch", Name = "提斗台", VisibleReturn = "调度牌改挂空车签并点亮两条道岔", RequiredLevel = 12 },
new NodeLink { NodeId = "C2-A", AreaId = "echo_mine", EncounterKind = "branch", Next = "C2-03", Side = "", RewardIds = "c2_q03_switch", Name = "高坡风井", VisibleReturn = "上层导风叶转动；精英战从上沿入场", RequiredLevel = 14 },
new NodeLink { NodeId = "C2-B", AreaId = "echo_mine", EncounterKind = "branch", Next = "C2-03", Side = "", RewardIds = "c2_q03_switch", Name = "低轨泵房", VisibleReturn = "下轨泵轮转动；精英战从下沿入场", RequiredLevel = 14 },
new NodeLink { NodeId = "C2-03", AreaId = "echo_mine", EncounterKind = "elite", Next = "C2-04", Side = "C2-H1", RewardIds = "c2_c03_clear|c2_q04_bell", Name = "提升井", VisibleReturn = "井口复鸣；班次牌缺一格且第七盏灯未亮", RequiredLevel = 15 },
new NodeLink { NodeId = "C2-H1", AreaId = "echo_mine", EncounterKind = "hidden", Next = "", Side = "", RewardIds = "c2_h01_shift", Name = "第七班", VisibleReturn = "夜班灯复明并在镇上工坊补齐班表", RequiredLevel = 15 },
new NodeLink { NodeId = "C2-04", AreaId = "echo_mine", EncounterKind = "boss", Next = "C3-01", Side = "", RewardIds = "c2_c04_boss|c2_q05_close", Name = "铜轨中枢", VisibleReturn = "矿车重开；暮铃镇工坊出现首车铜料", RequiredLevel = 18 },
new NodeLink { NodeId = "C3-01", AreaId = "rift_vale", EncounterKind = "teaching", Next = "C3-02", Side = "", RewardIds = "c3_c01_clear|c3_q01_tide", Name = "潮尺滩", VisibleReturn = "退潮水印露出渡堤路标", RequiredLevel = 20 },
new NodeLink { NodeId = "C3-02", AreaId = "rift_vale", EncounterKind = "combination", Next = "C3-A|C3-B", Side = "", RewardIds = "c3_c02_clear|c3_q02_sluice", Name = "回流堤", VisibleReturn = "闸柄归位点出现双闸水位刻线", RequiredLevel = 22 },
new NodeLink { NodeId = "C3-A", AreaId = "rift_vale", EncounterKind = "branch", Next = "C3-03", Side = "", RewardIds = "c3_q03_gate", Name = "东泄口", VisibleReturn = "东渠见底；精英战上岸留出安全带", RequiredLevel = 25 },
new NodeLink { NodeId = "C3-B", AreaId = "rift_vale", EncounterKind = "branch", Next = "C3-03", Side = "", RewardIds = "c3_q03_gate", Name = "西泄口", VisibleReturn = "西渠露石；精英战下岸留出安全带", RequiredLevel = 25 },
new NodeLink { NodeId = "C3-03", AreaId = "rift_vale", EncounterKind = "elite", Next = "C3-04", Side = "", RewardIds = "c3_c03_clear|c3_q04_record", Name = "潮眼", VisibleReturn = "潮盘归位；舟册多出一条无灯船号", RequiredLevel = 27 },
new NodeLink { NodeId = "C3-H1", AreaId = "rift_vale", EncounterKind = "hidden", Next = "", Side = "", RewardIds = "c3_h01_ferry", Name = "迟归渡口", VisibleReturn = "镇口渡船站多一盏夜航灯", RequiredLevel = 27 },
new NodeLink { NodeId = "C3-04", AreaId = "rift_vale", EncounterKind = "boss", Next = "C4-01", Side = "C3-H1", RewardIds = "c3_c04_boss|c3_q05_close", Name = "逆潮闸心", VisibleReturn = "水路重开；镇口刻盘指向深庭月相并露出缆绳", RequiredLevel = 31 },
new NodeLink { NodeId = "C4-01", AreaId = "moon_court", EncounterKind = "teaching", Next = "C4-02", Side = "", RewardIds = "c4_c01_clear|c4_q01_dial", Name = "月晷外廊", VisibleReturn = "月晷投影指向庭心", RequiredLevel = 35 },
new NodeLink { NodeId = "C4-02", AreaId = "moon_court", EncounterKind = "combination", Next = "C4-A|C4-B", Side = "", RewardIds = "c4_c02_clear|c4_q02_prism", Name = "复写天井", VisibleReturn = "天井两侧镜台同时泛白", RequiredLevel = 38 },
new NodeLink { NodeId = "C4-A", AreaId = "moon_court", EncounterKind = "branch", Next = "C4-03", Side = "", RewardIds = "c4_q03_beam", Name = "晨星台", VisibleReturn = "晨星光束横贯上廊；精英战上方缺口先开", RequiredLevel = 41 },
new NodeLink { NodeId = "C4-B", AreaId = "moon_court", EncounterKind = "branch", Next = "C4-03", Side = "", RewardIds = "c4_q03_beam", Name = "暮星台", VisibleReturn = "暮星倒影穿过水廊；精英战下方缺口先开", RequiredLevel = 41 },
new NodeLink { NodeId = "C4-03", AreaId = "moon_court", EncounterKind = "elite", Next = "C4-04", Side = "C4-H1", RewardIds = "c4_c03_clear|c4_q04_map", Name = "连镜回廊", VisibleReturn = "深庭门显三道刻痕；星图留一处暗点", RequiredLevel = 44 },
new NodeLink { NodeId = "C4-H1", AreaId = "moon_court", EncounterKind = "hidden", Next = "", Side = "", RewardIds = "c4_h01_star", Name = "无名星位", VisibleReturn = "暮铃镇井面映出完整星图", RequiredLevel = 44 },
new NodeLink { NodeId = "C4-04", AreaId = "moon_court", EncounterKind = "boss", Next = "ENDGAME_TRIAL", Side = "", RewardIds = "c4_c04_boss|c4_q05_close", Name = "晷心深庭", VisibleReturn = "暮铃镇山门照亮通往抹平者单人试炼的路", RequiredLevel = 46 },
};
internal static readonly TrialRules[] Rules = {
new TrialRules { Node = "ENDGAME_TRIAL", RequiredLevel = 50, Clear = "C4-04", ClearReward = "c4_c04_boss", CloseReward = "c4_q05_close", MaxHp = 100.0f, MaxMp = 100.0f, AttackScale = 1.0f, Defense = 0.0f, BossHp = 100.0f, SpawnX = 530, CenterY = 500, TargetRadius = 24, PulseDamage = 34.0f },
};
internal static readonly Cue[] Cues = {
new Cue { Kind = Mechanic.Beat, Name = "起拍", OpenTick = 180, LastTick = 360, PulseEvery = 0, TargetX = 620, FarX = 620, DepthOffset = 0 },
new Cue { Kind = Mechanic.Beat, Name = "错拍", OpenTick = 102, LastTick = 264, PulseEvery = 0, TargetX = 620, FarX = 620, DepthOffset = 0 },
new Cue { Kind = Mechanic.Drain, Name = "倒流", OpenTick = 1, LastTick = 840, PulseEvery = 180, TargetX = 620, FarX = 620, DepthOffset = 0 },
new Cue { Kind = Mechanic.Fold, Name = "折线", OpenTick = 90, LastTick = 510, PulseEvery = 0, TargetX = 620, FarX = 755, DepthOffset = -56 },
new Cue { Kind = Mechanic.Fold, Name = "返照", OpenTick = 90, LastTick = 510, PulseEvery = 0, TargetX = 755, FarX = 620, DepthOffset = 56 },
new Cue { Kind = Mechanic.Core, Name = "留痕", OpenTick = 60, LastTick = 960, PulseEvery = 0, TargetX = 620, FarX = 620, DepthOffset = 0 },
};
internal static string Hint(string node) { switch (node) {
case "C1-01": return "识别冲锋线与恢复窗口";
case "C1-02": return "识别两个落点并选择先后";
case "C1-03": return "同时处理冲锋线与落点";
case "C1-04": return "半血后对齐金铃，锁红再上下闪开。撞铃可追击，撞侧墙才救人。";
case "C1-H1": return "把场景线索与首领行为连接";
case "C2-01": return "识别正面防守和转身空档";
case "C2-02": return "从侧道绕开前排接近后排";
case "C2-A": return "借山口风向开上道岔";
case "C2-B": return "沿轨道送风开下道岔";
case "C2-03": return "错开双盾并尽早切掉后排";
case "C2-H1": return "从空班号反查工牌";
case "C2-04": return "引锤砸铜栓断链。热轨泄压时换轨避险，或留在热轨起跳、迎面精挡反震。";
case "C3-01": return "辨别可打断的汲能蓄势";
case "C3-02": return "将格挡窗口与蓝量支出分开";
case "C3-A": return "观察潮头间隙";
case "C3-B": return "按回流方向调闸";
case "C3-03": return "两次打断之间管理MP和冷却";
case "C3-H1": return "比对船号与露出的缆绳";
case "C3-04": return "先躲飞扑，再让潮印盖住司闸，锁红后离圈。干岸挡不住飞扑。";
case "C4-01": return "观察真假输出窗口";
case "C4-02": return "处理召唤与通道封锁";
case "C4-A": return "从外向内聚光";
case "C4-B": return "沿倒影逆序聚光";
case "C4-03": return "将清场与回能安排在不同窗口";
case "C4-H1": return "对照暗点追查遗星";
case "C4-04": return "回刻前离开旧脚印，穿过亮口站稳青盘，等核心打开再追击。";
default: return ""; } } } }
