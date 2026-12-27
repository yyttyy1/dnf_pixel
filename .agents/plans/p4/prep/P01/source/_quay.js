// P01 · 候钟埠「响玉」. Draw only the floating inlay; the copper and signage belong to the map.
import { TAU, fit } from '../../core/index.js';

const palette = ['#133750','#16647a','#168e94','#35d5bc','#90ffda','#f6fff2','#ae571e','#ffa73b','#ffe086','#fffdd6'];
const round = Math.round, clamp = x => Math.max(0,Math.min(1,x));
const pulse = x => (1-Math.cos(TAU*x))*.5;
const wrap = x => x-Math.floor(x);
const ease = x => clamp(x)**2*(3-2*clamp(x));
const fade = (t,a,b) => ease((t-a)/(b-a));

export function spec(state,desc,loop,duration,fps) {
  return {name:`Quay · ${state}`,desc,tags:['dnf','town','quay'],size:[80,80],origin:[40,60],
          duration,loop,fps,bg:'dark',options:{palette,seed:1}};
}

// Paired pendants. #0 = dark glass rim; #6-9 = copper-gold and chime highlights.
const bud = ['..0..','.040.','04530','.020.','..0..'];
const bell = [
  '....6....',
  '...696...',
  '....6....',
  '..00000..',
  '..04320..',
  '.0453320.',
  '.0433220.',
  '043222110',
  '698888876',
  '.6666666.',
  '...696...',
  '....6....',
];
function jewel(p,C,x,y,rows,a) {
  const l=round(x)-(rows[0].length>>1), u=round(y)-(rows.length>>1);
  for(let j=0;j<rows.length;j++) for(let i=0;i<rows[j].length;i++) {
    if(rows[j][i]!=='.')p.blend(l+i,u+j,C[+rows[j][i]],a);
  }
}
function glint(p,C,x,y,a,warm=false,r=1) {
  x=round(x); y=round(y);
  const c=warm?7:3;
  p.glow(x,y,3+r,C[c],a*.29);
  for(let k=1;k<=r;k++) for(const s of [-1,1]) {
    p.blend(x,y+k*s,C[c+1],a*.92);
    if(k<r || r===1)p.blend(x+k*s,y,C[c],a*.88);
  }
  p.blend(x,y,C[c+2],a);
}

// One hand-stepped quadrant of the same 61 x 25 inset on both maps. The tracer moves, the groove does not.
const groove = [0,0,1,1,2,3,4,6,8,10,13,16,22];
const track = [];
for(let y=0;y<=12;y++){
  const xEnd=y===12 ? 0 : 31-groove[y+1];
  for(let x=30-groove[y];x>=Math.min(xEnd,30-groove[y]);x--) {
    if(x<4 || y<2 || (x===21 && y===8)) continue;
    for(const s of [-1,1]) for(const d of [-1,1])
      track.push([x*s,y*d,Math.atan2(y*d/12,x*s/30)/TAU]);
  }
}
function tide(p,C,phase,gain,a){
  for(const [x,y,f] of track){
    const d=wrap((phase-f)*2), head=1-clamp(d/.48), bright=head**2;
    const dx=Math.abs(x)>27 ? Math.sign(x) : 0,dy=Math.abs(x)>27 ? 0 : Math.sign(y);
    p.blend(x+dx,y+dy,C[0],a*.94);
    p.blend(x-dx,y-dy,C[1],a*(.86+bright*.12));
  }
  for(const [x,y,f] of track){
    const d=wrap((phase-f)*2), head=1-clamp(d/.48);
    p.blend(x,y,C[3],a);
    p.blend(x,y,C[5],a*(.84*head+.16*gain));
    if(d<.09) p.glow(x,y,4,C[4],.1*a);
  }
  for(const s of [-1,1]){
    jewel(p,C,0,12*s,bud,a);
    jewel(p,C,29*s,0,bud,a);
    for(const d of [-1,1]) {
      p.blend(20*s,8*d,C[6],a);p.blend(22*s,8*d,C[6],a);
      p.blend(21*s,9*d,C[6],a);p.blend(21*s,7*d,C[6],a);
      p.blend(21*s,8*d,C[9],a);
    }
  }
}

// A segmented second wave; keep the open centre clear for the engraved direction mark.
function surf(p,C,rx,ry,cy,a,phase,warm=false){
  if(a<.005)return;
  let xx=0, yy=0;
  for(let k=0;k<224;k++){
    const th=TAU*k/224,x=round(Math.cos(th)*rx),y=round(Math.sin(th)*ry+cy);
    if(x===xx&&y===yy)continue;
    xx=x;yy=y;
    const w=wrap(k/56+phase);
    if(w>.75)continue;
    const b=a*(.85+.15*pulse(w/.75));
    p.blend(x,y+1,C[warm?6:0],b);
    p.blend(x,y,C[(warm?7:3)+(w<.25?2:1)],b);
  }
}

export function standing(p,t,o,ready) {
  const C=fit(o.palette,10), ph=wrap(t/(ready?1.6:2.4));
  tide(p,C,ph,ready?1:0,1);
  if(ready)surf(p,C,23,8,0,.9,1-ph,true);
  for(const s of [-1,1]) {
    const j=ph+(s===1?.5:0), h=pulse(j);
    const y=-12-round(2*h)-(ready?6:0);
    const x=25*s;
    for(let z=0;z>y;z--)p.blend(x,z,C[3],.42*(1-z/y));
    p.glow(x,y,6,C[3],.15);
    jewel(p,C,x,y,ready?bell:bud,1);
    if(ready)glint(p,C,x,y+7,.6+.4*h,true);
    else glint(p,C,x,y+4,.4+.5*h,true);
    const u=wrap(j+.12);
    glint(p,C,s*(16+2*u),-7-16*u,pulse(u),true,2);
  }
}

export function passage(p,t,o){
  const u=t/.6;
  if(u>=1-1e-6)return;
  const C=fit(o.palette,10), rise=fade(u,.16,.92), a=1-fade(u,.55,1);
  tide(p,C,u*.61,1,a);
  surf(p,C,23-5*fade(u,0,.40),8-2*fade(u,0,.42),0,a,u,true);
  const lift=fade(u,.12,.95);
  surf(p,C,22-4*lift,8-5*lift,-42*lift,fade(u,.04,.4)*a*.76,u);
  for(const s of [-1,1]) {
    const y=-18+round(4*pulse(clamp(u/.35)))-round(29*rise);
    const x=s*25;
    // Two chimes draw out opposite seams of a doorway. No white full-frame flash.
    for(let k=0;k<5;k++) {
      const wave=pulse(.56*k+u), b=fade(u,.04,.38)*a;
      const col=x+s*(k-2)*3, h=-y*(.45+wave*.55);
      for(let z=0;z<h;z++) {
        const v=Math.sqrt(1-z/h)*b;
        p.blend(col,-z,C[1],v*.82);
        p.blend(col+s,-z,C[4],v*.73);
      }
      if(k!==2)glint(p,C,col,-h,b*pulse(wave),k%2===0,2);
    }
    p.glow(x,y,7,C[3],a*.35);
    jewel(p,C,x,y,bell,a);
    glint(p,C,x,y+7,a,true,2);
  }
}

export function afterglow(p,t,o){
  const u=t/.6;
  if(u>=1-1e-6)return;
  const C=fit(o.palette,10), land=fade(u,0,.56), ripple=fade(u,.06,.93), a=1-fade(u,.39,1);
  surf(p,C,16+5*ripple,5+3*ripple,-12+12*land,a,.2+u*.5);
  surf(p,C,10+6*land,3+2*land,0,fade(u,.15,.38)*a,1-u*.5,true);
  for(const s of [-1,1]) {
    const x=round((14+5*land)*s), y=round(-27+24*land);
    jewel(p,C,x,y,bud,(1-fade(u,.47,.77)));
    for(let k=0;k<3;k++){
      const w=clamp(u*1.25-.13*k),xx=round(s*(14+3*k));
      glint(p,C,xx,-4-6*k+9*w,Math.sin(w*Math.PI)*a,k!==1,2);
    }
  }
}
