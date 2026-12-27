// All ratios and envelopes are part of this bank's original instrument designs.
export const hz = note => 440*2**((note-69)/12);

export function voices(s) {
  const {tone,air,rand}=s;
  // Resonators with independent strike delay, loss, pitch droop and spatial spread.
  function modes(t,v,p,f,len,spread,table,bend=.01,atk=1) {
    table.forEach(([ratio,g,tail],i)=>{
      const freq=f*ratio;
      tone(t+i*.32, len*Math.min(1,tail*6), v*g, p+spread*Math.sin(i*4.04),
        freq*(1+bend),freq,len*.12,tail*len,{attack:atk,phase:rand()*3});
    });
  }
  function steel(t,v,p,f,len) {
    modes(t,v,p,f,len,.26,[[1,1,.18],[1.006,.44,.23],[1.613,.44,.15],
      [2.367,.33,.13],[3.662,.24,.09],[5.46,.13,.05],[6.79,.07,.048]],.012,.55);
    air(t,25,v*1.9,p,8500,3000,.85,.32,4);
  }
  function wood(t,v,p,f,len) {
    modes(t,v,p,f,len,.07,[[1,1,.19],[1.48,.51,.13],[2.32,.47,.09],[4.181,.32,.076],
      [6.4,.16,.045]],.061,.48);
    air(t,18,v*.69,p,3820,1180,1.16,.33,4);
    air(t+3,len*.83,v*.32,p,f*2.3,f*1.55,3.2,2.8,len*.19,.15);
  }
  function skin(t,v,p,f,len) {
    tone(t,len,v,p,f*2.16,f,12,len*.23,{partials:[1,.26,.07],attack:1.9});
    modes(t+1,v*.59,p,f,len,.09,[[1.55,.8,.21],[2.16,.67,.125],[2.91,.33,.093]],.173,1.8);
    air(t,len*.63,v*.71,p,f*9,f*2.8,.84,.8,len*.082,.37);
  }
  function gong(t,v,p,f,len) {
    modes(t,v,p,f,len,.29,[[1,.92,.26],[1.01,.44,.25],[1.47,.38,.21],[1.495,.31,.2],
      [2.384,.45,.175],[3.446,.35,.13],[4.921,.26,.15],[6.721,.19,.08],[9.44,.11,.047]],-.077,8);
    air(t+5,len*.73,v*.37,p,5660,900,.86,18,len*.119,.35);
    tone(t,len*.69,v*.54,p,f*2.25,f*2.39,54,len*.144,{attack:3,rough:.67,ratio:1.32});
  }
  function chip(t,v,p,n,len,jump=0) {
    const f=hz(n);
    tone(t,len,v,p,hz(n+jump),f,16,len*.45,{step:7,attack:1.4,partials:[.87,.23,-.21,-.17,.08,.103,-.058]});
    tone(t+2,len*.81,v*.26,p,f*2.007,f*2,11,len*.28,{attack:2,partials:[1,0,.27]});
  }
  function debris(t,v,p,count,span,f,metal=false) {
    for(let i=0;i<count;i++) {
      const ti=t+rand()*span, pi=p+(rand()-.5)*1.39, g=v*(.31+rand()*.81);
      const k=f*(.68+rand()*.98);
      if(metal) steel(ti,g,pi,k,80+rand()*160);
      else wood(ti,g,pi,k,40+rand()*89);
    }
  }
  function plate(t,v,p,f,len) {
    modes(t,v,p,f,len,.31,[[1,.85,.185],[1.026,.44,.11],[1.94,.42,.21],[2.26,.38,.095],
      [3.71,.32,.13],[5.96,.25,.092],[9.53,.16,.071],[13.1,.13,.081]],.044,.77);
    tone(t,len*.83,v*.57,p,f*2.45,f*1.41,18,len*.133,{rough:3.15,ratio:2.917,attack:1.3});
    air(t,len*.39,v*.73,p,2820,625,1.62,1.7,len*.076,.52);
  }
  function boom(t,v,p,f,len) {
    tone(t,len,v,p,f*2.85,f,21,len*.32,{attack:4,partials:[1,.28,.13,.06]});
    tone(t+6,len*.86,v*.59,p,f*2.22,f*.83,30,len*.21,{rough:1.26,ratio:1.875,attack:8});
    air(t,len*.86,v*.41,p,214,91,.97,8,len*.16,.52);
  }
  function horn(t,v,p,n,len) {
    const f=hz(n);
    for(const k of [-1,1]) {
      tone(t+2+k*2,len,v*.66,p+.26*k,f*.934,f*(1+.0037*k),17,len*.43,
        {attack:28,hold:len*.13,vib:.004,period:176+14*k,phase:.31*k,partials:[1,.645,.37,.24,.174,.087,.074,.036]});
    }
    air(t,len*.62,v*.22,p,f*3.1,f*2.84,2.2,11,len*.18,.4);
  }
  return {tone,air,rand,steel,wood,skin,gong,chip,debris,plate,boom,horn};
}
