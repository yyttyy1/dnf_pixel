import {db,peak,samples} from './synth.mjs';

// All timings are listening examples, not gameplay timings. Third column: remaining warning window in ms.
export const examples=[
  ['Clash','交锋辨识','空挥 → 命中 → 受击 → 普通格挡 → 精准格挡 → 敌盾 → 破招成功 → 失败',[
    [0,'Swing'],[420,'Swing'],[516,'Hit'],[940,'Hurt'],[1420,'PlayerBlock'],[1870,'Perfect'],
    [2470,'EnemyShieldBlock'],[2970,'BreakSuccess'],[3610,'BreakFailed']]],
  ['Crowd','连击中的双警','两次密集碰撞，分别插入快闪／水环与双墙／弧斩。第三声较迟落地的预警被拦下。',[
    [0,'Swing'],[85,'Hit'],[170,'Swing'],[255,'Hit'],[330,'Swing'],[346,'PlayerBlock'],[352,'Hit'],
    [364,'Hurt'],[385,'BreakFailed'],[396,'Swing'],[404,'WarningRing',1350],[437,'WarningFlash',370],
    [452,'WarningRing',1460],[490,'Hit'],[550,'Swing'],[640,'Hit'],[840,'Perfect'],
    [1300,'Swing'],[1400,'Hit'],[1485,'Swing'],[1515,'WarningWall',1200],[1526,'BreakSuccess'],
    [1535,'WarningArc',1050],[1568,'Hit'],[1590,'PlayerBlock'],[1660,'Swing'],[1750,'Hit'],[2080,'Perfect']]],
  ['Trial','试炼信号','换阵 → 开窗 → 得印 → 倒流换阵与开窗相隔一步 → 脉冲预警 → 精挡 → 破招',[
    [0,'TrialStage'],[1500,'TrialOpen',0],[1690,'TrialMark'],[2100,'TrialStage'],[2100+1000/120,'TrialOpen',0],
    [3100,'TrialPulseWarning',500],[3600,'Perfect'],[4150,'BreakSuccess']]],
  ['Town','工坊与城镇','确认 → 取消 → 失败 → 制作 → 升阶 → 修桥 → 修钟 → 交付 → 休息',[
    [0,'UiConfirm'],[338,'UiCancel'],[770,'UiError'],[1310,'CraftSuccess'],[1990,'Ascended'],
    [2740,'RepairBridge'],[3290,'RepairClock'],[3980,'DeliverySuccess'],[4560,'Rest']]]
];

export function mix([id,name,rule,events],bank) {
  const voices=[], dropped=[];
  for(const [t,k,delay] of events) {
    const {signal,priority}=bank.get(k), start=samples(t), warning=priority==='A';
    const group=voices.filter(v=>v.end>start&&(v.priority==='A')===warning);
    const deadline=warning?samples(t+delay):null;
    if(group.length>=(warning?2:4)) {
      const old=group.sort((a,b)=>warning ? b.deadline-a.deadline : b.priority.localeCompare(a.priority)||a.start-b.start)[0];
      if(warning?deadline>=old.deadline:priority>old.priority) {
        dropped.push({t,k}); continue;
      }
      old.end=start;
      old.stolen=true;
    }
    voices.push({k,priority,start,end:start+signal.length,deadline});
  }
  const n=Math.max(...voices.map(v=>v.end)), alerts=new Float64Array(n), bed=new Float64Array(n);
  for(const v of voices) {
    const src=bank.get(v.k).signal, dst=v.priority==='A'?alerts:bed;
    for(let i=v.start;i<v.end;i++) dst[i]+=src[i-v.start]*(v.stolen ? Math.min(1,(v.end-1-i)/samples(4)):1);
  }
  const signal=new Float64Array(n);
  let gain=1, a2=0, b2=0, held=0;
  const windows=voices.filter(v=>v.priority==='A');
  for(let i=0;i<n;i++) {
    if(windows.some(v=>v.start<=i&&i<v.end)) held=samples(35);
    gain=held>0?Math.max(.38,gain-.62/samples(5)):Math.min(1,gain+.62/samples(105));
    if(windows.some(v=>v.start<=i&&i<v.end)) {
      a2+=alerts[i]**2; b2+=(bed[i]*gain)**2;
    }
    held--;
    signal[i]=.8*(alerts[i]+bed[i]*gain);
  }
  if(peak(signal)>.9) throw Error('Overflow '+id);
  const advantageDb=b2>0?+db(Math.sqrt(a2/b2)).toFixed(2):null;
  return {id,name,rule,signal,voices,dropped,advantageDb};
}
