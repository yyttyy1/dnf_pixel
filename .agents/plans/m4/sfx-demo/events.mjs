// The 24 keys are SfxKind names from play-audio-join, mapped only AFTER a result is admitted.
export const join = {
  Swing:'Swing', Hit:'Hit', Warning:'Warning', TrialPulseWarning:'TrialPulseWarning', TrialOpen:'TrialOpen',
  Perfect:'Perfect', BreakSuccess:'BreakSuccess', BreakFailed:'BreakFailed', PlayerBlock:'PlayerBlock',
  EnemyShieldBlock:'EnemyShieldBlock', Hurt:'Hurt', RoomClear:'RoomClear', Defeat:'Defeat', UiConfirm:'UiConfirm',
  UiCancel:'UiCancel', UiError:'UiError', RepairSuccess:'RepairSuccess', RepairFailed:'UiError',
  DeliverySuccess:'DeliverySuccess', DeliveryFailed:'UiError', CraftSuccess:'CraftSuccess', CraftFailed:'UiError',
  TrialVictory:'TrialVictory', TrialFailure:'TrialFailure'
};
// Keep default routes when Detail is absent or unknown. Repair/Craft detail strings below are proposed.
export const detail = {
  Warning:{
    watcher_charge:'Warning', thrower_stone:'WarningShot', gate_charge:'Warning', gate_slam:'WarningHeavy',
    gate_wall_charge:'Warning', mine_cart:'Warning', mine_ore:'WarningShot', mine_hammer:'WarningHeavy',
    rift_ebb:'WarningRing', rift_flood:'WarningRing', rift_hammer:'WarningHeavy', rift_flash:'WarningFlash',
    rift_reflux:'WarningRing', court_glint:'WarningShot', court_script:'WarningWall', court_arc:'WarningArc',
    court_drain:'WarningRing', court_seal:'WarningWall'
  },
  RepairSuccess:{bridge:'RepairBridge',clock:'RepairClock'},
  CraftSuccess:{craft:'CraftSuccess',ascend:'Ascended'}
};
export const trial = {Cue:'TrialStage',Open:'TrialOpen','Beat:1':'TrialMark','Fold:1':'TrialMark',
  'Beat:2+Cue':'TrialStage','Fold:2+Cue':'TrialStage',Evade:'Evade',Block:'PlayerBlock',PerfectBlock:'Perfect',
  Hurt:'Hurt','Interrupt+Cue':'BreakSuccess','Failed:Expired':'TrialFailure','Failed:Defeated':'TrialFailure',
  'Victory:ENDGAME_TRIAL:confirmed':'TrialVictory','Drain:warningEdge':'TrialPulseWarning'};

export const cues=[];
let group='交锋';
function cue(id,name,priority,ms,source,rule,render) {
  cues.push({id,name,group,priority,ms,source,rule,render});
}
cue('Swing','挥空 · 刃风','D',162,'Swing / ActionStarted(basic)','只认实际起手；首击与衔接各一声，挥空不补命中。',({air,sweep})=>{
  air(0,157,485,3270,1.1,1.7,53,1.55); air(32,115,4380,810,.88,1,21,2.34); sweep(17,115,295,145,.43,41,2.2,0,.6);
});
cue('Hit','命中 · 刃咬','C',172,'Hit','同一步同招合一，保留不同步多段；主动破招已响则吞同击命中。',({knock,air,sweep,debris})=>{
  knock(0,420,.86,58,'stone'); air(2,92,4870,880,.83,.8,.54,5); sweep(2,165,274,85,1,1,4.8,7,.41); debris(8,59,7,.5,3120);
});
cue('Hurt','受击 · 闷挫','C',237,'PlayerHurt / 试炼 Hurt','真实承伤一次；合并同击被断与扣蓝，致死让败北收尾。',({sweep,air,knock})=>{
  air(0,178,860,168,.97,.81,.8,4.2); sweep(3,222,182,71,1,3,4,4,.9); knock(15,153,.85,113,'stone'); air(40,154,495,188,.4,2,12,3);
});
cue('PlayerBlock','普通格挡 · 扣铁','C',172,'Blocked(player) / 试炼 Block','普通格挡；同次精挡优先。',({knock,ring,air})=>{
  knock(0,443,.89,64,'steel'); ring(1,168,950,.63); air(0,79,3460,1640,.7,1.3,.7,4);
});
cue('Perfect','精准格挡 · 银迸','B',323,'PerfectBlocked / 试炼 PerfectBlock','只认精挡结果；开守、获得资格、反击键均不重响。',({knock,ring,air,sweep})=>{
  knock(0,600,.72,58,'steel'); ring(1,313,1583,.82,'glass'); air(0,85,6410,3100,.73,1,.4,4); sweep(8,145,1010,2460,.26,6,4,4.3);
});
cue('EnemyShieldBlock','敌盾 · 浊振','C',193,'Blocked(mine.guard / mine.link)','只认敌盾拦截；同时有实际命中可另保留一声。',({ring,knock,air})=>{
  knock(0,198,1,123,'wood'); ring(3,181,308,.8,'stone'); air(8,109,1930,443,.48,1.6,3,3.4);
});
cue('BreakSuccess','破招成功 · 崩裂','B',346,'Interrupted(player → 敌) / 试炼 Interrupt','同招多敌合一；压同击命中，倒流打断与折线切入合一。',({knock,sweep,air,debris,ring})=>{
  knock(0,307,1,146,'stone'); sweep(1,268,302,65,1.16,2.5,4,8,.7); air(5,128,2890,420,.9,.77,1,4); debris(12,226,22,.94,3480); ring(24,306,1130,.4,'glass');
});
cue('BreakFailed','破招失败 · 卡刃','B',228,'BreakFailed(armored)','只认失败事件；挥空、冷却、玩家被断、试炼均不推断。',({knock,air,sweep})=>{
  knock(0,493,.91,48,'steel'); air(1,157,2260,572,.85,3,.7,2.8); sweep(9,204,453,138,.77,3,3.4,2,1.31); knock(66,295,.74,67,'stone');
});
cue('Evade','闪避 · 侧风','C',146,'试炼 Evade','仅实际脉冲闪避，不叠通用命中。',({air})=>{
  air(0,140,3180,290,.97,1.25,14,2.35); air(12,125,1064,270,.65,3.2,8,3);
});

group='预警';
function warn(id,name,ms,rule,render) {
  const ids=Object.keys(detail.Warning).filter(k=>detail.Warning[k]===id);
  cue(id,name,'A',ms,`EnemyWarning · ${ids.join(' / ')}`,rule,render);
}
warn('Warning','冲锋 · 拉紧',194,'实际起警一次；未知攻击也用本声，出招不复播。',({sweep,air})=>{
  sweep(0,190,730,1720,1,5,1.45,1.23,.16); air(0,151,1120,2810,.45,3,3.5,2.7);
});
warn('WarningShot','投射 · 飞啸',164,'反击练习成功开局补一次投石首警，150 步不重播。',({sweep,air})=>{
  sweep(0,156,1430,2400,.8,3,1.8,3.8,.14); air(0,145,3200,890,.43,3,1.9,2.9); sweep(0,87,720,1230,.51,4,3,4);
});
warn('WarningHeavy','重砸 · 蓄压',220,'重砸起警，不从落地冲击反推。',({sweep,air})=>{
  sweep(0,213,620,975,1,4,1.4,1.6,.3); sweep(0,140,1210,1840,.61,2.8,2,1.6); air(0,193,540,218,.45,1.68,3,2.3);
});
warn('WarningFlash','青闪 · 急掠',116,'370 ms 快闪窗口；预警不代表可破。',({sweep,air})=>{
  sweep(0,105,1070,2890,1,2,1.6,2.33,.11); air(0,88,4310,2130,.37,2.2,1,2); sweep(21,84,2080,3210,.54,4,2,2);
});
warn('WarningRing','水环 · 回卷',262,'按敌人实际起警；干岸不屏蔽警告。',({sweep,air})=>{
  sweep(0,248,1360,604,.79,6,1.52,1,.16); air(0,252,2860,672,.38,3.4,6,1.8); sweep(68,188,680,1540,.59,33,1.6,1.33);
});
warn('WarningWall','双墙 · 折鸣',211,'两种墙按真实施法者去重，倒影不复播。',({sweep,air})=>{
  for(const off of [0,82]) { sweep(off,122,880,1530,.91,3.5,2.3,3,.27); air(off,88,3750,1380,.32,1.3,2,3); }
});
warn('WarningArc','弧斩 · 回钩',198,'与双墙可并发，不按画面样式补声。',({sweep,air})=>{
  sweep(0,184,2130,910,.94,4,1.43,1,.18); air(0,164,3760,1280,.4,3.1,3,2); sweep(61,117,960,1710,.32,10,2.5);
});
cue('TrialPulseWarning','倒流 · 脉冲将至','A',249,'Drain · NextPulseIn 进入 500 ms','仅有效倒流脉冲首次入窗；按局、阶段、落点步去重，提前打断即撤销。',({sweep,air})=>{
  for(const off of [0,109]) {sweep(off,128,1610,712,.86,3,1.72,2,.21); air(off,130,2490,1810,.42,3,2.5,2.6);}
});
cue('TrialOpen','试炼 · 窗口开启','A',188,'Open:<机制>','实际开窗一次；与倒流阶段相隔一步时阶段音缩尾。',({sweep,air})=>{
  sweep(0,185,838,2130,.9,3.5,1.84,7.35,.12); sweep(5,159,1130,2042,.39,6,2,5); air(1,156,3105,5980,.28,1.6,2,3.5);
});

group='试炼与结算';
cue('TrialStage','试炼 · 换阵','B',207,'Cue:<机制>','跟随实际机制游标；第二印与下一 Cue 合一，倒流打断优先。',({air,ring,knock})=>{
  knock(0,316,.83,108); air(0,204,686,1930,.69,2.77,4,2.8); ring(6,163,762,.44,'glass');
});
cue('TrialMark','试炼 · 首印','B',163,'Beat:1 / Fold:1','只认实际得印，折线首印与换位合一。',({ring,knock,air})=>{
  knock(0,811,.65,58,'stone'); ring(0,159,1378,.71,'glass'); air(0,50,3750,2900,.52,2,.68,4);
});
cue('TrialVictory','试炼 · 终印落定','B',619,'Victory:ENDGAME_TRIAL + 结局确认','首次保存成功、结局旗标新增后才发；已通关再战按真实胜利一次。',({air,knock,ring,debris})=>{
  knock(0,219,.68,215,'stone'); air(0,363,760,3940,.68,2,64,2.5); ring(28,581,1154,.58,'glass'); debris(32,416,26,.37,3940);
});
cue('TrialFailure','试炼 · 印裂','B',511,'Failed:Expired / Failed:Defeated','真实超时或击倒每局一次；压致死脉冲。',({sweep,knock,debris,air})=>{
  knock(0,286,.7,97,'stone'); sweep(3,476,368,74,.84,6,3.4,2,.66); debris(5,306,19,.68,1830); air(2,490,1130,160,.44,2,7,2.7);
});
cue('RoomClear','清房 · 归鞘','B',513,'ClearRoom · 结算确认','按局确认提交或合法回访；末敌死亡、RoomCleared 原始事件均不直放。',({air,knock,ring})=>{
  air(0,168,2910,708,.92,2.7,19,2.36); knock(87,501,.85,83,'steel'); ring(88,417,1003,.45,'glass');
});
cue('Defeat','败北 · 沉坠','B',534,'Defeated','只认实际战败；放弃、事务失败、练习未达成均不播。',({air,sweep,knock})=>{
  sweep(0,506,210,59,1,5,3.65,2,.54); air(2,489,815,127,.69,1.4,4,3.3); knock(41,128,.73,193,'stone');
});
cue('PracticePass','练习 · 达成','B',161,'Done ↑ + Passed','第 300 步首次完成；不发奖励和清房声。',({knock,ring})=>{
  knock(0,737,.73,69); ring(3,155,1146,.52,'glass');
});
cue('PracticeMiss','练习 · 再试','B',127,'Done ↑ + !Passed','未达成仅一次；提前离场不发声。',({knock,air})=>{
  knock(0,324,.89,94); air(9,106,852,481,.39,1.27,5,3);
});
cue('Phase','首领 · 切阶段','B',284,'EnteredPhase','同一敌人同一阶段一次，不代替预警。',({sweep,air,ring})=>{
  sweep(0,270,213,431,.75,8,2.5,3,.58); air(0,249,231,788,.73,2.7,14,2.6); ring(2,205,379,.36,'stone');
});
cue('Bell','机关 · 战斗敲钟','B',459,'Interrupted(world.bell)','只认合法窗口内的有效敲钟，不认修钟或重复按键。',({knock,ring})=>{
  knock(0,469,.47,62,'steel'); ring(1,455,733,.86,'steel'); ring(1,423,739,.48,'steel');
});
cue('WallStun','机关 · 撞墙','C',242,'WallStunned(gate_wall_charge)','只认实际撞墙，首次救援已确认时由救援覆盖。',({knock,debris,air})=>{
  knock(0,117,.93,218,'stone'); air(2,143,1073,232,.86,.9,1.2,3.33); debris(4,225,18,.71,1270);
});

group='界面';
cue('UiConfirm','确认 · 轻扣','D',78,'UiConfirm','实际打开或切入一次；事务结果替代此声。',({knock,ring})=>{
  knock(0,899,.73,51); ring(1,73,1452,.35,'wood');
});
cue('UiCancel','取消 · 回拨','D',102,'UiCancel','只认主动取消；自动关闭不响。',({air,knock})=>{
  air(0,82,1546,497,.48,1.6,1.5,2.9); knock(14,482,.84,83);
});
cue('UiError','失败 · 拒止','B',188,'UiError / RepairFailed / DeliveryFailed / CraftFailed','主动失败每次至多一声；不占成功请求号，不叠确认。',({knock,sweep})=>{
  for(const at of [0,71]) {knock(at,278,.61,63,'stone'); sweep(at,112,374,241,.83,1.6,3,2,.62);}
});
cue('UiPreview','设置 · 试听','D',157,'UiPreview','只认主动试听；滑动和载入不播，退出清尾。',({ring,air})=>{
  ring(0,153,808,.68,'glass'); air(0,75,2600,839,.54,1.6,.8,3.8);
});
cue('Saved','保存 · 封签','B',142,'SaveNow / 设置保存回执','成功才响；改键 Changed 和界面显示不等于保存成功。',({knock,air})=>{
  air(0,79,3720,991,.58,1.42,2,3); knock(32,532,.84,108,'stone');
});

group='城镇与工坊';
cue('RepairSuccess','修复 · 机构归位','B',239,'RepairSuccess · 默认','只认修复提交成功；地标未知时回退此声。',({knock,air,ring})=>{
  air(0,119,1321,372,.76,1.35,2.7,3); knock(53,314,.83,90,'stone'); ring(59,176,928,.39);
});
cue('RepairBridge','修桥 · 木楔落榫','B',307,'RepairSuccess · bridge','仅修桥 Ok；取消、缺料或查看无成功声。',({knock,air,debris})=>{
  knock(0,415,.57,103); air(15,171,1620,387,.6,2.8,9,2.7); knock(123,209,1,179); debris(128,130,6,.39,1080);
});
cue('RepairClock','修钟 · 齿轮咬合','B',417,'RepairSuccess · clock','仅修钟 Ok；与战斗敲钟互斥。',({knock,ring,debris})=>{
  debris(0,113,9,.72,2410); knock(1,643,.62,78,'steel'); knock(87,478,.81,79,'steel'); ring(95,316,1223,.54,'steel');
});
cue('DeliverySuccess','交付 · 盖印','B',251,'DeliverySuccess / Delivery','已确认提交按请求一次，批量回填合并；查看和翻页无声。',({air,knock,ring})=>{
  air(0,145,3460,940,.83,.71,17,2.2); knock(86,258,.88,141); ring(90,157,685,.28,'wood');
});
cue('CraftSuccess','制作 · 砧火','B',361,'CraftSuccess / Crafted','Craft 返回 Ok 且 Code=Ok；按请求号一次。',({knock,ring,air,debris})=>{
  knock(0,268,.91,116,'steel'); ring(1,338,827,.68); air(8,307,5156,1512,.49,1.4,19,2.9); debris(1,230,17,.44,4230);
});
cue('Ascended','升阶 · 淬火','B',475,'CraftSuccess · ascend / Ascended','Ascend 真成功且核对实例；预览、取消或旧目标不播。',({air,ring,debris,knock})=>{
  knock(0,408,.84,93,'steel'); air(2,397,1830,5340,.91,.82,48,2.85); ring(19,451,1348,.51,'glass'); debris(49,376,24,.62,5130);
});
cue('Rest','旅店 · 掸尘','B',342,'RestAtInn · Ok','仅实际休息提交成功。',({air,knock})=>{
  air(0,331,970,250,.67,1.35,26,2.49); air(12,254,3347,827,.4,.87,29,3.6); knock(27,192,.48,135);
});
cue('Rescue','救援 · 点灯','B',437,'Rescue · c1_h01_lamplighter ↑','首次救援提交新增旗标才播；已救重读无声。',({air,ring,debris})=>{
  air(0,252,1747,412,.81,1.34,5,2.75); ring(17,411,1024,.48,'glass'); debris(0,280,14,.51,4230);
});
cue('Loadout','整备 · 搭扣','B',174,'装备 / 卸下 / 切预设 / SetSkill','服务成功且结果变化；选槽、比较、重复选择不播。',({knock,air,ring})=>{
  air(0,119,1930,467,.67,2,6,2.53); knock(36,423,.79,79,'steel'); ring(39,133,892,.39);
});
cue('Resolved','调查 · 落笔','B',216,'Choose / Resolve · 确认提交','选路或调查真实完成，Enter 本身不播。',({air,knock})=>{
  air(0,98,2140,3490,.64,1.24,5,3); air(63,138,3370,1160,.88,1.14,7,2.9); knock(142,659,.51,71);
});
