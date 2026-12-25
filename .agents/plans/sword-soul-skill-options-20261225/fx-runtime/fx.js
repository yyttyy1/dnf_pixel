/* Original, isolated 640x360 playback effects. No asset requests, timer or combat writes. */
(() => {
  'use strict';
  const PI = Math.PI, TAU = PI * 2;
  const ramps = {
    frost: ['#24427d','#3c91e2','#85dcff','#dbfaff'],
    mist:  ['#294477','#4f9fbf','#90ffe0','#e1fff0'],
    dusk:  ['#402862','#9258ca','#d1a0ff','#f4e5ff'],
    brass: ['#914035','#ed8341','#ffd069','#fff2c5'],
    ruby:  ['#612942','#de4964','#ff9890','#ffe4d5'],
    moon:  ['#455087','#8c9cf1','#becbff','#f6f7ff']
  };
  // Silhouette, light family, transient pitch (Hz), decay (ms). No musical sequence.
  const styles = {
    ghost_slash: ['sickle','dusk',355,204],    uppercut: ['lift','frost',735,115],
    block: ['ward','moon',1404,195],           thrust: ['needle','moon',965,79],
    silver_airdrop: ['ripple','frost',292,179],air_combo: ['wing','mist',913,112],
    kazan_field: ['sigil','ruby',273,212],     wave_grab: ['coil','moon',482,140],
    crash_strike: ['fault','brass',163,192],   triple_slash: ['relay','frost',623,112],
    ground_wave: ['surf','mist',396,175],      backstep_slash: ['hook','moon',748,123],
    cross_cut: ['plus','ruby',831,120],        li_gui: ['fan','moon',798,88],
    moon_slash: ['halo','moon',1049,148],      flow_stance: ['pool','mist',617,193],
    flow_stab: ['lance','mist',1092,116],      soul_grip: ['clasp','ruby',218,163],
    flow_leap: ['plume','mist',859,145],       breaker_rising: ['tower','brass',423,176],
    flow_rise: ['spring','mist',722,160],      draw_slash: ['horizon','frost',890,184],
    dragon_dash: ['wake','frost',512,137],     dragon_breaker: ['split','brass',301,195],
    phantom_sword_dance: ['shuttle','moon',982,88],meteor_fall: ['rain','frost',1183,146],
    air_break_draw: ['breaker','frost',391,268],extreme_break_slash: ['prism','moon',554,211],
    instant_slash: ['flash','mist',1498,134],  formless_cut: ['seal','dusk',774,170]
  };

  // A hitbox is an attack window, never evidence that any target was hit.
  function timeline(skill) {
    const events = new Map();
    for (const e of skill.events) {
      if (e.active === false) continue;
      const phase = skill.phases[e.segmentIndex - 1];
      const ms = Math.round(phase.startMs + e.at * phase.durationMs);
      const cue = events.get(ms) || {ms, refs: [], kinds: []};
      cue.kinds.push(e.type);
      if (e.ref) cue.refs.push(e.ref);
      events.set(ms, cue);
    }
    let index = 0;
    return [...events.values()].sort((a,b) => a.ms - b.ms).map(c => {
      const ref = c.refs.join('|');
      const isSwing = c.kinds.includes('hitbox');
      const kind = isSwing ? 'swing' : /windup|prepare/.test(ref) ? 'windup'
        : c.kinds.includes('lunge') ? 'step' : c.kinds.includes('projectile') ? 'wave' : 'detail';
      return {...c, ref, kind, n: isSwing ? index++ : 0};
    });
  }

  const resultRank = {PlayerHurt:1, Hit:2, Interrupted:3, Blocked:4, PerfectBlocked:5,
    BreakFailed:6, SkillFailed:7, SkillCancelled:8, PlayerInterrupted:9};
  function confirmed(results) {
    const ticks = new Map();
    for (const r of results || []) {
      if (!Object.hasOwn(resultRank, r.type) || !Number.isFinite(r.ms) || r.ms < 0) continue;
      const tick = Math.round(r.ms), old = ticks.get(tick);
      if (!old || resultRank[r.type] > resultRank[old.kind]) ticks.set(tick,{ms:tick,kind:r.type});
    }
    return [...ticks.values()].sort((a,b) => a.ms-b.ms);
  }

  // Pure pixel brush. Thin, discrete, tapered ribbons are stamped along a quadratic spine.
  function paint(g, f, style, cues, results, total) {
    const [shape, ramp] = style;
    const c = ramps[ramp], now = f.ms, x = f.x, y = f.y, ground = f.targetY ?? 259;
    const tx = f.targetX ?? 448, ty = ground - 58, hx = f.handX ?? x+24, hy = f.handY ?? y-56;
    const tipX = f.tipX ?? x+119, tipY = f.tipY ?? y-71;
    const white = '#ffffff';
    function dot(a,b,width,height,colour,alpha=1) {
      if (alpha <= 0 || width <= 0 || height <= 0) return;
      g.globalAlpha = Math.min(1,alpha);
      g.fillStyle = colour;
      g.fillRect(Math.round(a),Math.round(b),Math.ceil(width),Math.ceil(height));
    }
    function star(a,b,r,k,p=c) {
      const s = Math.max(1,Math.round(r/3));
      dot(a-2*s,b-2*s,4*s,4*s,p[1],k*.2);
      dot(a-r*1.5,b-1,r*3,2,p[2],k); dot(a-1,b-r,2,2*r,p[2],k);
      dot(a-s,b-s,2*s,2*s,white,k);
    }
    function ribbon(ax,ay,bx,by,bend,width,k,p=c,heat=1) {
      const dx=bx-ax, dy=by-ay, len=Math.hypot(dx,dy)||1;
      const nx=-dy/len, ny=dx/len, steps=Math.ceil(len + Math.abs(bend)*2);
      // Hard colour bands. Keep the dark rim on one side of the hot edge.
      function band(size, thickness, tint, opacity, start, end) {
        g.fillStyle=tint; g.globalAlpha=Math.min(1,opacity);
        for(let i=Math.floor(steps*start);i<=steps*end;i+=2) {
          const t=i/steps, w=4*t*(1-t), r=width*w*(.45+.55*t)*size;
          const a=ax+t*dx+nx*bend*w, b=ay+t*dy+ny*bend*w;
          const sx=Math.abs(nx)*r+thickness, sy=Math.abs(ny)*r+thickness;
          g.fillRect(Math.round(a-sx),Math.round(b-sy),Math.ceil(2*sx),Math.ceil(2*sy));
        }
      }
      band(1.12,1.5,p[0],k*.63,0,1);
      band(.82,1,p[1],k,.01,.98);
      band(.54,1,p[2],k,.065,.97);
      band(.24,1,heat>.5?white:p[3],k*heat,.19,.91);
    }
    function ring(a,b,r,h,k,p=c,angle=0,span=TAU) {
      const steps=Math.ceil(Math.max(r,h)*span/2);
      for(let i=0;i<=steps;i++) {
        const th=angle+span*i/steps;
        const xx=a+r*Math.cos(th), yy=b+h*Math.sin(th);
        dot(xx-1,yy,3,3,p[1],k*.65);
        dot(xx,yy-1,2,2,i%11<8?p[2]:p[3],k);
      }
    }
    function scatter(a,b,t,count,r,k,p=c,fan=PI*1.4) {
      for(let i=0;i<count;i++) {
        const theta=-PI/2+fan*((i*.618034+.27)%1-.5), v=r*(.48+.52*((i*17+3)%19)/18);
        const l=v*t*(2-t), dx=Math.cos(theta), dy=Math.sin(theta);
        const xx=a+dx*l, yy=b+dy*l+32*t*t, d=1+Math.round((1-t)*(i%5+2));
        dot(xx-2,yy-1,5,4,p[1],k*.24);
        for(let j=0;j<d;j++) dot(xx-dx*j*1.6,yy-dy*j*1.6,2,2,j?p[2]:white,k*(1-.65*j/d));
      }
    }
    function earth(a,r,t,k,heavy=false) {
      ring(a,ground-4,r,Math.max(3,.146*r),k);
      if(heavy) ring(a,ground-4,.71*r,.11*r,k*.68);
      scatter(a,ground-7,t,heavy?19:11,r+22,k,c,PI);
      for (const sign of [-1,1]) {
        const end=a+sign*r;
        ribbon(a+sign*8,ground-4,end,ground-9,sign*4,3,k);
        if(heavy) ribbon(end-sign*25,ground-6,end+sign*18,ground-38,sign*9,4,k);
      }
    }

    g.save();
    try {
      g.beginPath(); g.rect(0,0,640,308); g.clip();
      const strike = cues.find(a=>a.kind==='swing');
      // Cap a long draw's hold at a quiet hand shimmer until the final intake.
      if (strike && now<strike.ms && strike.ms-now<165) {
        const u=1-(strike.ms-now)/165;
        star(hx,hy,2+9*u*u,u*.85);
        if (shape==='breaker' || shape==='horizon') {
          for(let i=0;i<6;i++) {
            const a=TAU*i/6, d=(shape==='breaker'?83:46)*(1-u)+12;
            dot(hx+d*Math.cos(a),hy+.6*d*Math.sin(a),4,2,c[2],u);
          }
        }
      }
      for (const cue of cues) {
        const age=now-cue.ms;
        if (age<0) break;
        const {ref,kind,n}=cue;
        if (kind==='windup') {
          if (shape==='pool') {
            const t=age/total;
            ring(x,ground-3,41+24*t,10+6*t,Math.sin(PI*t));
            for(let i=0;i<3;i++) {
              const a=t*3+i*TAU/3;
              star(x+53*Math.cos(a),ground-15+10*Math.sin(a)-40*t,5,Math.sin(PI*t));
            }
          } else if(age<120) star(hx,hy,5,1-age/120);
          if (!cue.kinds.includes('lunge')) continue;
        }
        if (cue.kinds.includes('lunge')) {
          const t=age/135, d=ref.startsWith('back')?-1:1;
          if(t<1) for (let j=0;j<3;j++) {
            const b=y-12-j*16;
            ribbon(x-d*(42+j*18+t*36),b,x-d*10,b-4,2,1,1-t);
          }
          continue;
        }
        if (kind==='detail') {
          if(ref==='steel_ready') {
            const t=age/(total-cue.ms), k=Math.min(1,(1-t)*4);
            ring(x+36,y-55,38,58,k,c,-1.26,2.52);
            star(x+74,y-55,9,k);
          } else if(ref==='field_boundary') {
            const t=age/(total-cue.ms), k=Math.min(1,(1-t)*3), r=65+57*(1-(1-t)**3);
            ring(x,ground-5,r,r*.19,k); ring(x,ground-5,r*.84,r*.16,k*.72);
            for(let i=0;i<6;i++) star(x+r*Math.cos(i*PI/3),ground-6+r*.19*Math.sin(i*PI/3),6,k);
          } else if (age<165) {
            const t=age/165, k=1-t;
            if(ref==='dusk_crescent') ribbon(x+55,y-134,x+146,y-24,-46,10,k);
            if(ref==='cross_joint') star(x+96,y-62,14,k);
            if(ref==='silver_arc') ring(x+55,y-62,76,68,k,c,-1.8,3.1);
            if(ref==='grip_release' && results.some(r=>r.kind==='Hit'&&r.ms<=cue.ms))
              scatter(x+92,y-56,t,20,96,k);
            if(ref==='echo') ribbon(x-178,y-36,x+154,y-78,4,3,k*.6);
            if(ref==='rain_marks') for(const a of [tx-75,tx,tx+75]) ring(a,ground,30,6,k);
            if(ref==='cross_mark') for(const d of [-1,1]) ribbon(tx-d*45,ty-50,tx+d*45,ty+50,0,2,k);
            if(ref==='converge') for(let i=0;i<7;i++) {
              const a=i*TAU/7, r=104*(1-t)+12;
              ribbon(tx+r*Math.cos(a),ty+r*Math.sin(a),tx+(r+23)*Math.cos(a),ty+(r+23)*Math.sin(a),2,2,1-k);
            }
          }
          continue;
        }
        const life=Math.min(total-cue.ms,shape==='breaker'?300:shape==='surf'?232:shape==='shuttle'&&n<5?140:207);
        if (age>=life) continue;
        const t=age/life, out=1-(1-t)**3, k=Math.min(1,(1-t)*1.25);
        const a=x+48, b=y-62, z=x+100, s=n%2?-1:1;
        const cut=(x0,y0,x1,y1,bend,width,fade=1)=>ribbon(x0,y0,x1,y1,bend,width*(1-.6*t),fade*k,c,1-t);
        switch(shape) {
          case 'sickle': cut(x-15,b-55,z+69,b+39,-49,11); break;
          case 'lift': cut(a,b+48,z+9,b-79,42,7); break;
          case 'needle': case 'lance': {
            const r=shape==='lance'?220:157;
            cut(a,b+6*s,a+r,b+6*s-9,0,5);
            cut(a+33,b+6*s-6,a+r-24,b+6*s-10,-3,2);
            if(shape==='lance') ring(a+r*out,b-4,10,28,k);
            break;
          }
          case 'ripple': earth(x,42+95*out,t,k); cut(x-5,ground-119,x+3,ground,0,5); break;
          case 'wing': cut(x-17,b-51*s,z+44,b+37*s,-49*s,6); break;
          case 'coil': cut(a,b+18,z+32,b-10,-26,5);
            if(results.some(r=>r.kind==='Hit'&&r.ms>=cue.ms)) ring(z,b,48,39,k,c,t*5,4.5);
            break;
          case 'fault': earth(z-45,54+111*out,t,k,true); break;
          case 'relay': cut(x-64,b-30*s,z+42,b+27*s,-31*s,5+n); break;
          case 'surf': {
            const l=x+58+304*t;
            cut(l-72,ground-3,l+20,ground-44,16,9);
            cut(l-24,ground-64,l+24,ground-5,-18,6);
            scatter(l-31,ground-9,t,7,47,k); break;
          }
          case 'hook': cut(z+51,b-47,a,b+48,-36,5); break;
          case 'plus': if(!n) cut(x+18,b,z+97,b,0,5); else cut(z,b-75,z,b+54,0,6); break;
          case 'fan': cut(x+2,b-54*s,z+64,b+38*s,-46*s,n===2?10:5); break;
          case 'halo': if(!n) cut(a,b+14,z+58,b+14,20,4); else cut(a,b+44,a+12,b-91,94,7); break;
          case 'clasp': for(const sign of [-1,1]) cut(a,b+sign*37,z+18,b+sign*6,-6*sign,4); break;
          case 'plume': for(let j=0;j<3;j++) cut(x-52,b-18*j,z+48-j*14,b+73-j*27,-39,6-j,1-j*.2); break;
          case 'tower': cut(x-26,y-9,z+18,y-147,57,10); earth(z-66,88*out,t,k*.8); break;
          case 'spring': cut(x-19,y+14,z-20,y-143,65,7); ring(x,ground-7,42+37*out,14,k); break;
          case 'horizon': case 'breaker': {
            const big=shape==='breaker', end=x+(big?354:259);
            cut(x-76,b+2,end,b-5,16,big?10:6);
            cut(x-35,b+4,end-42,b+1,-17,3,.7);
            star(end,b-5,15*(1-t),k);
            if(big) {
              const front=x+98+272*t;
              cut(front-36,b-95,front-30,b+77,-50,9);
              cut(front-84,b-83,front-61,b+62,-56,4,.72);
              scatter(front,b,t,18,86,k);
            }
            break;
          }
          case 'wake': for(let j=0;j<3;j++) cut(x-146,b+j*15*s,z+63,b-26*s,31*s,7-j*2,1-j*.23); break;
          case 'split':
            if(n===0) cut(x-60,b+18,z+58,b-30,12,7);
            if(n===1) cut(x+30,y-4,x+49,y-173,98,9);
            if(n===2) {
              earth(z-38,42+93*out,t,k);
              for(const sign of [-1,1]) {
                const edge=z-38+sign*(57+36*out);
                cut(edge,ground-111+52*t,z-38,ground-3,-sign*27,8);
                cut(edge+sign*21,ground-78+48*t,z-32,ground-7,-sign*21,3,.71);
              }
            }
            break;
          case 'shuttle':
            if(n<5) cut(x-16,b+(64-9*n)*s,z+104,b-(41+5*n)*s,24*s,4+n*.7);
            else for(let j=0;j<3;j++) cut(x-11,b-68+j*18,z+161,b+17+j*12,-30,9-j*2);
            break;
          case 'rain': {
            const u=tx+(n-1)*75;
            if(n<3){ cut(u+55,38,u,ground-6,-5,6); ring(u,ground-4,21+47*out,9,k); }
            else {
              earth(tx,94+77*out,t,k,true);
              for(let j=-2;j<=2;j++) {
                const a=tx+j*52, v=ground-146+Math.abs(j)*43+74*t;
                cut(a+21,v,a,ground-5,0,j?3:7,.91);
                star(a,ground-5,j?6:10,k);
              }
            }
            break;
          }
          case 'prism': for(let j=0;j<4;j++) {
            const m=j*PI/4+.3, h=105-8*j;
            cut(tx-h*Math.cos(m),ty-h*Math.sin(m),tx+h*Math.cos(m),ty+h*Math.sin(m),8,6-j);
          } break;
          case 'flash': cut(Math.max(5,x-198),b+33,z+118,b-38,0,6); cut(x-147,b+33,z+133,b-42,-7,2); break;
          case 'seal': if(n<2) cut(tx-76*s,ty-79,tx+76*s,ty+68,-9*s,6);
            else {ring(tx,ty,68*out,68*out,k); cut(tx,ty-118,tx,ty+70,2,9);} break;
        }
        if(!['fault','ripple','surf','seal','prism','rain'].includes(shape)) {
          if(age<57) star(tipX,tipY,10*(1-age/57),k);
          scatter(tipX,tipY,t,7,48,k);
        }
      }
      for (const r of results) {
        const t=(now-r.ms)/152, k=1-t;
        if(t<0||t>=1) continue;
        const guard=r.kind==='Blocked'||r.kind==='PerfectBlocked', fail=r.kind==='BreakFailed';
        if(guard || fail) {
          const p=fail?ramps.ruby:r.kind==='PerfectBlocked'?ramps.brass:ramps.moon;
          for(const d of [-1,1]) ribbon(tx-23+d*10,ty-33,tx-23+(fail?-d:d)*10,ty+33,0,3,k,p);
          if(r.kind==='PerfectBlocked') ring(tx-23,ty,22+t*33,22+t*33,k,p);
        } else {
          const hurt=r.kind==='PlayerHurt', power=r.kind==='Interrupted';
          const u=hurt?x:tx,v=hurt?y-52:ty,p=hurt?ramps.ruby:power?ramps.brass:c;
          star(u,v,(power?23:13)*k,k,p); scatter(u,v,t,power?21:12,power?102:53,k,p,TAU);
        }
      }
    } finally { g.restore(); }
  }

  // Build band-limited noise swishes, damped metal and short thuds. One source per cue.
  function soundBuffer(ac, style, cue) {
    let [, , hz, span]=style;
    const kind=cue.kind, ready=kind==='windup', step=kind==='step';
    const hard=kind==='Hit'||kind==='Interrupted', dull=kind==='BreakFailed'||kind==='PlayerHurt';
    const metal=kind==='PerfectBlocked'||kind==='Blocked'||cue.ref==='steel_ready';
    const rate=ac.sampleRate;
    if(ready || step) span=step?61:104;
    if(dull||hard) {hz=dull?114:kind==='Hit'?198:305; span=dull?116:149;}
    if(metal) {hz=kind==='PerfectBlocked'?1782:1108;span=kind==='Blocked'?109:206;}
    hz*=1+(cue.n||0)*.028;
    const buf=ac.createBuffer(1,Math.ceil(rate*span/1000),rate), pcm=buf.getChannelData(0);
    let seed=Math.round(hz*123+span*197),low=0, mid=0, phase=0;
    for(let i=0;i<pcm.length;i++) {
      seed=(Math.imul(seed,1664525)+1013904223)>>>0;
      const u=i/(pcm.length-1), sec=i/rate, hiss=seed/2147483648-1;
      low+=(hiss-low)*.065; mid+=(hiss-mid)*Math.min(.81,(.18+hz/2490)*(1-u*.66));
      const env=Math.min(1,sec*(ready?105:950))*(1-u)**2;
      phase+=TAU*hz/rate*(metal?1:ready?.43+u:1.7-u*1.36);
      const ring=(Math.sin(phase)+.47*Math.sin(phase*2.386)+.24*Math.sin(phase*4.12))/1.71;
      const mix=metal?.75*ring+.25*(mid-low):dull||hard?.62*Math.sin(phase)+.78*mid:
        step?low*1.7:(mid-low)*1.55+low*.44+ring*(ready?.28:.21);
      pcm[i]=env*(ready||step?.082:.19)*Math.tanh(mix*1.6);
    }
    return buf;
  }

  function create({id,skill}) {
    const style=styles[id.slice(3)];
    if(!id.startsWith('ss_') || !Array.isArray(style) || !skill?.phases || skill.id!==id)
      return {draw(){},unlock(){return false;},destroy(){}};
    const cues=timeline(skill), total=skill.totalMs, buffers=new Map(), voices=new Map();
    let ac=null,dead=false,cycle=null,previous=-1,lastHurt=-Infinity;
    function stop(key) {
      const v=voices.get(key);
      if(v) {
        v.onended=null;
        try {v.stop(); v.disconnect();} catch { /* already stopped */ }
        voices.delete(key);
      }
    }
    function hush() {for(const key of voices.keys())stop(key);}
    function close() {
      hush(); buffers.clear();
      try {ac?.close()?.catch(()=>{});} catch { /* unavailable output */ }
      ac=null;
    }
    function unlock() {
      if(dead || window.navigator?.userActivation?.isActive===false) return false;
      try {
        ac ??= new (window.AudioContext || window.webkitAudioContext)();
        const live=ac;
        if(ac.state==='suspended') ac.resume()?.catch(()=>{ if(live===ac)close(); });
        return true;
      } catch { close(); return false; }
    }
    function play(cue,lane) {
      const key=cue.kind+':'+(cue.n||0);
      try {
        if(!buffers.has(key)) buffers.set(key,soundBuffer(ac,style,cue));
        stop(lane);
        const voice=ac.createBufferSource();
        voice.buffer=buffers.get(key); voice.connect(ac.destination);
        voices.set(lane,voice);
        voice.onended=()=>{voice.disconnect(); if(voices.get(lane)===voice)voices.delete(lane);};
        voice.start();
      } catch {close();}
    }
    function draw(ctx,frame) {
      if(dead) return;
      const {ms,playing,sound,muted,seek}=frame, lap=frame.cycle??frame.loop??0;
      const fresh=lap!==cycle, reverse=!fresh&&ms<previous;
      const from=fresh?-1:Math.max(previous,frame.prevMs??previous);
      if(fresh||reverse||seek) { hush(); lastHurt=-Infinity; }
      cycle=lap; previous=ms;
      const results=confirmed(frame.results).filter(r=>r.ms<=ms);
      if(ms<0||ms>=total||frame.cancelled||frame.failed||results.some(r=>resultRank[r.kind]>=7)) {
        hush(); return;
      }
      if(frame.effects!==false) paint(ctx,frame,style,cues,results,total);
      if(!playing||!sound||muted||seek||reverse||!ac) {hush();return;}
      if(ms<=from) return;
      const crossed=r=>r.ms>from&&r.ms<=ms;
      // No catch-up burst after a suspended tab. Explicit results supersede same-tick swishes.
      const result=results.filter(crossed).at(-1);
      if(result) {
        if(result.kind==='PlayerHurt'&&result.ms-lastHurt<85)return;
        if(result.kind==='PlayerHurt')lastHurt=result.ms;
        stop('action'); play(result,'result'); return;
      }
      const cue=cues.filter(crossed).filter(c=>c.kind!=='detail'||['steel_ready','field_boundary'].includes(c.ref)).at(-1);
      if(cue) play(cue,'action');
    }
    return {draw,unlock,destroy(){dead=true;close();}};
  }
  window.SwordFX=Object.freeze({create});
})();
