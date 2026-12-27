import {orchestra} from './bloom.mjs';
const chosen=process.argv.slice(2);
const G='G2 G3 B3 D4',C='C2 G3 C4 E4',D='D2 A3 D4 F#4',Em='E2 G3 B3 E4',Am='A2 A3 C4 E4',Bm='B2 F#3 B3 D4',F='F2 A3 C4 F4',E='E2 G#3 B3 E4',B='B2 F#3 B3 D#4',Dm='D2 A3 D4 F4',A='A2 A3 C#4 E4',Bb='Bb2 F3 Bb3 D4';
const chart=(...ch)=>ch.join('|');

// 尾声返乡 · 你留了灯 / the first street returns at dusk in three.
track('home',84,16,3,.03,({arrange,line})=>{
  line('air',`A4 - F#5 E5 D5 - | B4 - D5 - A4 - | G4 A4 B4 - D5 E5 | C#5 - - - . . |
    A4 - F#5 E5 D5 A5 | G5 - F#5 D5 B4 - | E5 D5 B4 - A4 G4 | A4 - - . F#4 A4 |
    B4 - D5 E5 G5 - | F#5 D5 A4 B4 - . | G4 - E5 D5 B4 G4 | A4 - E5 - C#5 A4 |
    D5 - B4 G4 A4 B4 | A4 - F#4 A4 D5 E5 | F#5 E5 D5 - C#5 - | D5 - - - . .`,.191);
  arrange(chart(D,Bm,G,A,D,G,Em,A,G,D,Em,A,G,D,A,D),({i,bass,pick,stack})=>{
    bass(0,2.11,0,.72);stack('veil',0,2.7,.054);
    [0,1,2,3,2,1].forEach((j,t)=>pick(i>=8&&t%2?'wood':'lute',t*.5,j,.78,.096,-.3));
    if(i%4===3||i===0)[3,5,4].forEach((j,t)=>pick('bell',t,j,.95,.11,.38));
  });
});

// 百工灯会 · 铜匠开摊 / loose shuffle, dancing pentatonic turns and off-beat chords.
track('festival',128,12,4,.119,({arrange,line,hit})=>{
  line('reed',`G4 A4 C5 . E5 D5 C5 A4 | C5 E5 G5 . A5 G5 E5 D5 | A4 C5 D5 . F5 E5 D5 C5 | B4 . G4 A4 G4 . D5 E5 |
    G5 E5 C5 - A4 C5 E5 G5 | A5 G5 E5 D5 C5 - . A4 | G4 E5 D5 C5 D5 A4 B4 D5 | C5 - . G4 E4 G4 A4 C5`,.197);
  line('wood','A5 G5 E5 C5 D5 E5 G5 . | F5 D5 A4 C5 D5 - A4 F4 | G4 B4 D5 G5 E5 D5 B4 G4 | C5 G4 E4 C4 . E4 G4 .',.288,.06,32);
  arrange(chart(C,Am,Dm,G,C,F,G,C,Am,Dm,G,C),({i,b,bass,stack,pick,kit})=>{
    [0,1,2,3].forEach(j=>{bass(j,.45,j%2?7:0,.86);stack('lute',j+.5,.32,.067);});
    [0,1.5,2.5,3].forEach((t,j)=>pick(i>=8?'bell':'wood',t,i>=8?j+2:j,.39,.116));
    kit(i%4===3?'ktscttso':'kcsckhsc');hit('h',b+2.5,.71);
  });
});

// 雾渡夜航 · 水面星尘 / nearly still, a single oar comes round every other bar.
track('mist',78,10,4,.083,({arrange,line})=>{
  line('air',`A4 - - C5 D5 - F5 E5 | D5 - A4 - - . D4 F4 | G4 - D5 C5 - A4 G4 . | F4 - E4 - D4 - . . |
    A4 - - C5 D5 F5 A5 - | G5 - E5 C5 - . A4 C5 | D5 - A4 F4 D4 - F4 A4 | C5 - E5 - G5 - E5 C5 |
    A4 - Bb4 D5 F5 - D5 A4 | E4 - - C#4 D4 E4 - .`,.191);
  arrange(chart(Dm,Bb,C,Dm,F,C,Dm,Am,Bb,A),({i,bass,pick,stack,kit})=>{
    stack('veil',0,3.89,.071);bass(.02,2.6,0,.72);
    [.5,1.5,3].forEach((t,j)=>pick(i<4?'wood':'lute',t,[1,2,3][j],.91,.119,-.4));
    if(i%2){pick('bell',2,4,1,.091,.51);kit('.....o..');}
    else kit('k....h..');
  });
});

// 回响 · 井边风 / one bar leaves a trace on the opposite wall.
track('echo',75,12,3,0,({arrange,line})=>{
  const call='E5 B4 G4 - A4 B4 | . . . . . . | D5 E5 B4 - A4 G4 | . . . . . . | F#4 A4 B4 - E5 D5 | . . . . . .';
  line('bell',call,.202,-.36);line('wood',call,.163,.48,3);
  line('air','G4 - B4 D5 - E5 | F#5 - - E5 D5 B4 | E5 - G5 - E5 D5 | B4 - D5 B4 G4 F#4 | A4 B4 C5 - A4 F#4 | E4 - - - . .',.195,.04,18);
  arrange(chart(Em,Em,C,C,D,D,Em,Bm,C,G,Am,Em),({i,bass,pick,stack,kit})=>{
    bass(0,2.31,0,.68);stack('veil',0,2.76,.058);
    [0,1,2.5].forEach((t,j)=>pick('lute',t,j,.89,.086));
    if(i>=6){pick('bell',2,3,1,.102,.45);kit('...h.c');}
  });
});

// 抹平者 · 缺失的一刻 / town's sixth goes minor, then stalls on a five-beat wheel.
track('finale',126,12,5,0,({arrange,line,hit,play})=>{
  line('reed',`A3 - F4 - E4 - D4 - - . | Bb3 - D4 - E4 F4 E4 - D4 . | A3 - F4 - E4 D4 C4 - D4 E4 | C#4 - E4 F4 E4 - - - . . |
    D4 A4 F4 - D4 A4 F4 - E4 D4 | C4 G4 E4 - C4 G4 E4 - G4 C5 | Bb4 - A4 F4 D4 F4 Bb4 D5 - F5 | E5 C#5 A4 E4 A4 C#5 E5 - . A4`,.225);
  line('pip','A4 - F5 E5 D5 A5 - G5 F5 E5 | D5 - G5 F5 Eb5 Bb4 - G4 Bb4 D5 | A4 C#5 E5 F5 E5 A5 - G5 E5 C#5 | D5 - - A4 F4 - D4 - . .',.22,.06,40);
  arrange(chart(Dm,Bb,Dm,A,Dm,C,Bb,A,Dm,'Eb2 G3 Bb3 Eb4',A,Dm),({i,b,bass,pick,stack,kit})=>{
    [0,1.5,3,4].forEach((t,j)=>{bass(t,j===0?1.29:.63,j===1?7:0);stack('bow',t,.53,.058)});
    stack('veil',0,4.75,.048);
    if(i>=4)[.5,1,2,2.5,3.5,4.5].forEach((t,j)=>pick('wood',t,j%3,.4,.14));
    if(i%2===0)play('bell',b,'A5',1.65,.14,-.38);
    pick('bell',3,3,1.6,.128,.33);
    kit(i<4?'k..t..s.th':'khskhhsktc');if(i===7||i===10)hit('s',b+4.5);
  });
});

// 章节首领 · 先手 / clipping sixteenths on the counterattack.
track('boss',149,16,4,.015,({arrange,line,hit})=>{
  line('pip',`A4 . E5 A4 C5 - B4 A4 | F4 A4 C5 F5 - . E5 D5 | G4 . D5 G4 B4 - A4 G4 | E4 G#4 B4 E5 - B4 C5 B4 |
    A4 . E5 A4 C5 D5 E5 G5 | F5 - C5 A4 . C5 E5 F5 | A5 F5 D5 A4 - F4 A4 D5 | B4 - G#4 E4 . B4 C5 D5 |
    E5 - G5 - C5 - E5 G5 | D5 - G5 - B4 - D5 B4 | C5 A4 C5 E5 A5 - G5 E5 | F5 - D5 A4 - . C5 D5 |
    E5 A4/B4 C5 D5 E5 . A5 G5 | F5 C5/D5 E5 F5 D5 . C5 A4 | B4 E4/F#4 G#4 B4 E5 - D5 B4 | A4 - E5 - . E4 G#4 B4`,.232,0,0,.79);
  arrange(chart(Am,F,G,E,Am,F,Dm,E,C,G,Am,Dm,Am,F,E,Am),({i,b,bass,pick,stack,kit})=>{
    [0,.75,1,1.75,2,2.75,3.5].forEach((t,j)=>bass(t,j%2?.19:.49,j%2?12:0,j%2?.72:1));
    [0,1.5,2.5].forEach((t,j)=>stack('bow',t,j?.31:.55,.075));
    [.5,1,2,3,3.5].forEach((t,j)=>pick(i>=8&&j===2?'bell':'wood',t,[2,1,3,2,1][j],.32,.133));
    kit(i%4===3?'khsktstt':'khshkkso');[.5,1.5,2.5,3.5].forEach(t=>hit('h',b+t,.69));
  });
});

// 双钟院 · 恰逢整点 / paired antiphonal bells, answered by a high pipe.
track('field4',118,16,4,.007,({arrange,line})=>{
  line('reed',`D5 - - A4 F#4 - B4 . | C#5 - E5 - . A4 - . | F#5 - - E5 D5 - B4 . | A4 - G4 - . B4 C#5 . |
    D5 - - A4 F#4 A4 B4 D5 | E5 - B4 - G4 - B4 . | C#5 - F#5 G5 F#5 - E5 C#5 | D5 - - - . . . .`,.2);
  line('pip',`G5 D5 B4 G4 - B4 D5 G5 | F#5 - E5 D5 - C#5 B4 . | E5 B4 G4 E4 - G4 B4 E5 | A4 - E5 - C#5 - . . |
    D5 F#5 - A5 - F#5 E5 D5 | G5 E5 - B4 - A4 G4 E4 | F#4 B4 C#5 D5 F#5 - E5 C#5 | B4 - - - . F#4 A4 B4`,.208,.07,32);
  arrange(chart(Bm,A,D,G,Bm,Em,A,Bm,G,D,Em,A,D,Em,Bm,Bm),({i,bass,pick,stack,kit})=>{
    bass(0,1.47);bass(2,1.4,7,.84);stack('bow',.1,1.12,.054);stack('veil',1.5,2.27,.055);
    [0,2.5].forEach((t,j)=>pick('bell',t,3+(i+j)%3,1.5,.132,j?.55:-.55));
    [.5,1.5,2,3.5].forEach((t,j)=>pick('wood',t,j,.42,.123));
    kit(i>=8?'khs.hksc':'k.htk.h.');
  });
});

// 潮汐裂隙 · 蓝鳍 / six eighths rolling under a two-beat melody.
track('field3',101,16,3,0,({arrange,line,hit})=>{
  line('air',`D5 - A4 C5 - D5 | E5 - - G5 F5 E5 | D5 - A4 - F4 A4 | C5 - - . A4 C5 |
    D5 - A4 C5 - E5 | G5 - - A5 G5 E5 | F5 - E5 D5 A4 F4 | E4 - - . . A4 |
    D5 A5 - F5 - E5 | G5 - E5 C5 G4 C5 | D5 F5 - C5 - D5 | E5 - - C5 - A4 |
    Bb4 D5 - F5 - A5 | G5 E5 - C5 - E5 | D5 - A4 - F4 D4 | E4 - A4 - C#5 E5`,.23);
  arrange(chart(Dm,C,Dm,Am,Dm,C,Bb,A,Bb,C,Dm,Am,Bb,C,Dm,A),({i,b,bass,pick,stack,kit})=>{
    bass(0,1.27);bass(1.5,1,7,.77);
    stack('veil',0,2.55,.058);
    [0,1,2,3,2,1].forEach((j,k)=>pick(i<8?'lute':'wood',k/2,j,.6,.11,k<3?-.36:.36));
    if(i%4===3)[3,4,5].forEach((j,k)=>pick('bell',1.5+k*.5,j,.82,.119,-.26));
    kit(i<8?'k.h.ch':'k.hsho');if(i>=8)hit('t',b+2,.68);
  });
});

// 矿井 · 三镐两锤 / tap in groups of 3 + 3 + 2, leave holes for far-off replies.
track('field2',104,12,4,.039,({arrange,line,hit})=>{
  line('reed',`E4 . B4 D5 - B4 G4 . | . A4 C5 . E5 - D5 C5 | B4 - . A4 G4 . D4 E4 | F#4 - - . . . D#4 F#4 |
    G4 B4 . E5 - D5 B4 G4 | A4 - E4 . B4 C5 E5 . | G5 - F#5 E5 D5 . C5 B4 | A4 - . D5 B4 - . . |
    C5 - G4 A4 - B4 E5 . | D5 . A4 F#4 - . A4 B4 | G4 B4 . E5 . B4 G4 A4 | F#4 - . D#4 B3 - . .`,.19);
  arrange(chart(Em,Am,Em,B,Em,Am,C,D,C,D,Em,B),({i,b,bass,pick,stack,kit})=>{
    bass(0,1.18);bass(1.5,.67,7);bass(3,.61,12);
    if(i>=4)stack('veil',.62,2.73,.059);
    [0,1.5,3].forEach((t,j)=>pick('wood',t,i%2?2-j:j,.54,.21));
    if(i%2){pick('bell',2.5,4,.76,.12,.49);pick('bell',3.5,3,1,.13,-.5);}
    kit(i%4===3?'k..tc.tt':'k.ht.ckh');hit('c',b+.5,.53);
  });
});

// 山道 · 风捎来小旗 / open octave strides with a syncopated downhill turn.
track('field1',132,16,4,.025,({arrange,line})=>{
  line('pip',`B4 D5 - B4 G4 - D5 E5 | G5 - E5 D5 - . B4 A4 | G4 B4 - D5 E5 - B4 D5 | A4 - A4 B4 A4 - . D4 |
    B4 D5 - B4 G4 D5 - E5 | G5 A5 G5 E5 - D5 B4 A4 | G4 A4 C5 - B4 - A4 G4 | A4 - - . D5 . D5 C5 |
    B4 - G5 F#5 E5 - D5 E5 | F#5 - D5 A4 - B4 D5 B4 | C5 - E5 G5 - E5 D5 C5 | B4 - G4 - A4 B4 D5 . |
    E5 G5 - E5 D5 B4 - G4 | A4 C5 - D5 F#5 A5 - F#5 | G5 - D5 E5 - B4 G4 B4 | A4 - D5 - . A4 G4 A4`);
  arrange(chart(G,C,Em,D,G,C,Am,D,Em,Bm,C,G,Am,D,G,D),({i,bass,pick,stack,kit})=>{
    bass(0,.7);bass(1,.35,7,.77);bass(1.5,.4,12);bass(2.5,.44);bass(3,.56,7,.83);
    stack(i>=8?'bow':'lute',.5,.39,.055);stack('lute',2,.65,.07);
    [0,1,2,3,1,2,1,3].forEach((j,k)=>pick(i%4===3&&k>4?'bell':'wood',k/2,j,.37,.097));
    kit(i%4===3?'khshttts':'khshkkso');
  });
});
function track(id,bpm,bars,beats,swing,compose){
  if(chosen.length&&!chosen.includes(id))return;
  const band=orchestra(id,bpm,bars,beats,swing);compose(band);band.bounce();
}

// 暮铃镇 · 垂花街 / A small skipping sixth; the upper windows answer at the cadence.
track('town',112,16,4,.066,({arrange,line,hit,play})=>{
  line('pip',`A4 - F#5 E5 D5 - . A4 | B4 D5 E5 - - . G4 A4 | B4 - A4 F#4 A4 D5 - . | C#5 - - . A4 B4 C#5 E5 |
    A4 - F#5 E5 D5 A5 - F#5 | E5 - D5 B4 A4 - . G4 | F#4 A4 B4 - D5 - C#5 B4 | A4 - - - . E4 F#4 A4`);
  line('air',`B4 - D5 E5 G5 - - E5 | F#5 D5 B4 - A4 - F#4 A4 | G4 B4 D5 - E5 G5 - D5 | C#5 - E5 A5 - - . A4 |
    B4 - D5 F#5 E5 - D5 B4 | A4 F#4 A4 D5 - A4 B4 D5 | E5 - G5 F#5 E5 - C#5 A4 | D5 - - - . E4 F#4 E4`,.228,.085,32);
  arrange(`D2 F#3 A3 D4 E4 | E2 G3 B3 D4 E4 | F#2 A3 B3 D4 F#4 | A2 G3 A3 C#4 E4 |
    D2 F#3 A3 D4 F#4 | G2 G3 B3 D4 E4 | E2 G3 B3 D4 F#4 | A2 G3 A3 C#4 E4 |
    G2 G3 B3 D4 F#4 | F#2 F#3 A3 B3 D4 | E2 G3 B3 D4 E4 | A2 G3 A3 C#4 E4 |
    G2 G3 B3 D4 E4 | F#2 A3 B3 D4 F#4 | A2 G3 A3 C#4 E4 | D2 F#3 A3 B3 D4`,({i,b,bass,pick,stack,kit})=>{
    bass(0,.91);bass(1.5,.34,12,.77);bass(2,.84,[2,5,9,13].includes(i)?0:7);
    if(i%4===3)bass(3.5,.29,12,.68);
    stack('lute',1,.34,.056);if(i!==15)stack('lute',3,.43,.055);
    if(i>=8)stack('veil',0,3.63,.038,-.14);
    const pluck=i%2?[0,2,1,3,2]:[1,3,2,1,3];
    [.5,1.5,2,2.5,3.5].forEach((t,j)=>pick('wood',t,pluck[j],.41,.113));
    kit(i%4===3?'k.c..htc':'k.c.khch');
    hit('h',b+.5,.64);hit('h',b+1.5,.77);
  });
  for(const [b,p] of [[0,'A5'],[1,'F#5'],[3,'D5'],[10.5,'A5'],[11,'F#5'],[19,'A5'],[22,'D5'],[22.5,'B4'],[28,'A5'],[29,'E5'],[32,'B5'],[34,'G5'],[38,'D5'],[43,'B5'],[47,'A5'],[56,'E5'],[57,'G5'],[60,'D5'],[61,'A5'],[62,'F#5']])play('bell',b,p,1.24,.102,.42);
});

// 候钟埠 · 渡船不等人 / lopsided dockside waltz, wood in dialogue with the reed.
track('quay',92,16,3,.014,({arrange,line,hit})=>{
  line('reed',`G4 C5 - E5 D5 C5 | B4 - G4 - . . | A4 C5 - G5 E5 D5 | C5 - - - . . |
    D5 F5 - E5 D5 A4 | G4 - C5 - E5 G5 | F5 - E5 D5 - B4 | G4 - - . E4 G4`,.184);
  line('wood',`A4 E5 C5 B4 A4 C5 | G4 D5 B4 A4 G4 B4 | F4 C5 A4 G4 F4 A4 | E4 B4 G4 . D5 E5 |
    F5 D5 A4 C5 - A4 | B4 G4 D5 - E5 D5 | C5 - E5 G5 E5 C5 | B4 D5 - C5 B4 .`,.265,.16,24);
  line('air','E5 - - - . . | D5 - - - . . | C5 - - B4 - A4 | G4 - - . . . | A4 - C5 - D5 - | G4 - - B4 - - | E4 - G4 - A4 - | D4 - - . . .',.145,-.12,24);
  arrange(`C2 G3 C4 E4 | B2 G3 B3 D4 | A2 E3 G3 C4 | G2 G3 A3 C4 | F2 F3 A3 D4 | E2 G3 C4 E4 | D2 F3 A3 C4 | G2 F3 B3 D4 |
    A2 G3 C4 E4 | G2 G3 B3 D4 | F2 F3 A3 C4 | E2 E3 G3 B3 | D2 F3 A3 C4 | G2 G3 B3 D4 | C2 G3 C4 E4 | G2 F3 B3 D4`,({i,b,bass,pick,stack,kit})=>{
    bass(0,1.36);if(i%2)bass(2,.48,0,.65);
    stack('lute',1,.5,.078);stack('lute',2,.39,.062);
    if(i<8)for(let j=0;j<3;j++)pick('wood',.5+j,(j+i)%3,.48,.122);
    if(i%2)for(let j=0;j<2;j++)pick('bell',2+.5*j,5-j,.85,.12,.47);
    kit(i%2?'k.ch.h':'k..h.c');hit('o',b+1.5,.46);
  });
});
