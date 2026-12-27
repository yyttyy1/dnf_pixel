// P06 / 深庭 · original, one right-facing sheet. All lengths in battle pixels.
// pixelfx is used as a rasterizer. Each clip has a local pivot in the manifest.
import { hex, WHITE } from '../../core/index.js';

const ramp = s => s.split(' ').map(hex);
const moon = ramp('36204c 5151aa 6ca5ef 92e7ff e3fbff');
const ink  = ramp('452044 962f52 da464f ff9962 fff3ba');
const sun  = ramp('54234a 943354 ed713d ffb941 fff5b1');
const seal = ramp('36204c 6052a9 9675de ccbcff fff6ff');
const sand = ramp('402159 873e9e d34ea8 ff9cca ffe5ef');
const jade = ramp('102d45 17667b 27b398 6bf7cc e0ffea');
const {cos, sin, PI, floor, max, min, abs} = Math;
const sat = x=>max(0,min(1,x));
const out = u=>1-(1-u)**3;
const signs = [-1,1];
const pins = { // column 0..7 of EnemyPose.Warning, coordinates relative to feet
  glint:[[40,-48],[40,-47],[39,-46],[37,-45],[33,-44],[31,-45],[30,-45],[30,-45]],
  script:[[43,-17],[51,-29],[55,-45],[61,-62],[46,-16],[50,-30],[53,-43],[58,-57]],
  arc:[[102,-52],[103,-75],[101,-108],[93,-131],[81,-156],[69,-171],[57,-177],[48,-180]],
  drain:[[47,-105],[51,-112],[55,-119],[58,-126],[61,-132],[64,-140],[66,-147],[68,-155]],
  seal:[[-42,-73],[-49,-76],[-54,-79],[-61,-82],[-66,-84],[-71,-87],[-75,-89],[-78,-92]]
};
// The right-hand seal spindle moves in the opposite direction.
const twin = [[45,-75],[48,-77],[50,-79],[52,-81],[55,-84],[58,-87],[60,-89],[62,-92]];
function gem(p,x,y,w,h,c,hot=false) {
  x=Math.round(x); y=Math.round(y); w=max(1,Math.round(w)); h=max(1,Math.round(h));
  p.glow(x,y,h+6,c[2],hot?.54:.3);
  p.poly([[x,y-h-1],[x+w+1,y],[x,y+h+1],[x-w-1,y]],c[0]);
  p.tri(x,y-h,x+w,y,x,y+h,c[2]);
  p.tri(x,y-h,x-w,y,x,y+h,c[3]);
  p.line(x-w,y,x,y-h,hot?WHITE:c[4]);
  if(h>3) p.line(x,y-h+1,x,y+1,hot?WHITE:c[4]);
}
function flash(p,x,y,r,c) {
  p.glow(x,y,r*1.48,c[3],.55);
  p.line(x-r,y,x+r,y,c[3]); p.line(x,y-r,x,y+r,c[3]);
  p.poly([[x-r*.65,y],[x-1,y-1],[x,y-r*.87],[x+1,y-1],[x+r*.65,y],[x+1,y+1],[x,y+r*.87],[x-1,y+1]],WHITE);
}
// Thin strokes occupy only a few cells in a large bounding box. Intersect each
// edge with the rows it actually crosses instead of shading the whole box.
function strip(p,left,right,c){
  const path=left.concat(right.slice().reverse()), rows=[];
  let prev=path[path.length-1];
  for(const curr of path){
    let [x,y]=prev,[xx,yy]=curr;
    prev=curr;
    if(y>yy){[x,xx]=[xx,x];[y,yy]=[yy,y];}
    if(yy===y)continue;
    for(let j=Math.ceil(y-.5);j+.5<yy;j++){
      const row=rows[j+H]??=[];
      row.push(Math.ceil(x+(xx-x)*(j+.5-y)/(yy-y)-.5));
    }
  }
  for(let j=0;j<rows.length;j++){
    const r=rows[j];if(!r)continue;
    if(r.length>2) r.sort((a,b)=>a-b);
    for(let a=0;a<r.length;a+=2){
      const x=min(r[a],r[a+1]);
      for(let i=x;i<max(r[a],r[a+1]);i++)p.px(i,j-H,c);
    }
  }
}
// A cut-paper ribbon: tapered, two facets and a hard highlight. Time reduces
// geometry, not dithered alpha. The light buffer provides the only soft edge.
function stroke(p,c,path,width,heat=1,n=36){
  const upper=[],middle=[],lower=[];
  for(let i=0;i<=n;i++){
    const u=i/n,[x,y]=path(u),[bx,by]=path(sat(u+.001));
    const d=max(.00001,Math.hypot(bx-x,by-y)),r=width*sin(PI*u)**.74;
    const dx=(by-y)/d*r,dy=(x-bx)/d*r;
    upper.push([x+dx,y+dy]);middle.push([x,y]);lower.push([x-dx,y-dy]);
    if(i%3===0)p.glow(x,y,r*2+4,c[2],.22*heat);
  }
  strip(p,upper,lower,c[1]);
  strip(p,upper,middle,c[2]);
  p.polyline(upper,c[heat>.4?3:2]);
  p.polyline(middle.slice(4,n-3),c[heat>.6?4:3]);
  if(heat>.85)p.polyline(middle.slice(10,n-7),WHITE);
}
function dust(p,x,y,a,r,c){
  const dx=cos(a)*r,dy=sin(a)*r;
  p.line(x-dx,y-dy,x+dx,y+dy,c[2]);
  p.line(x,y,x+dx,y+dy,c[4]);
  p.glow(x,y,r+3,c[3],.38);
}

function windup(p,name,k,n,ms){
  const col=min(7,floor((k+.5)*125*8/ms)), [x,y]=pins[name][col], u=(k+1)/n;
  if(name==='glint'){
    const r=16+u*8;
    stroke(p,moon,v=>[x+1+r*cos(-1.34+v*2.13),y+r*1.32*sin(-1.34+v*2.13)],1.1+2*u,u);
    for(let i=0;i<3;i++){
      const a=1.28-((u+i/3)%1)*2.55;
      gem(p,x+7+(r+7)*cos(a),y+(r+6)*sin(a),1+i%2,2+i,moon,k===n-1);
    }
    if(k>=n-2)flash(p,x+28,y-14,6+4*(k===n-1),moon);
  } else if(name==='script'){
    // The pen is lifted twice. Leave two separate vermilion strokes behind the tip.
    const t=(col%4+1)/4;
    for(const shift of [0,10]){
      stroke(p,ink,v=>[42+shift+24*t*v+4*sin(v*PI),-16-44*v*t+shift*.25],shift?1.4:2.7,t);
    }
    gem(p,x+10,y-2,2,4,ink,t===1);
    if(t===1)flash(p,x+8,y-4,10,ink);
  } else if(name==='arc'){
    for(let j=0;j<2;j++){
      const tip=Math.atan2(-y-69,x-23), start=tip-(.22+u*.74);
      const r=Math.hypot(x-23,y+69);
      stroke(p,sun,v=>[23+(r+6+j*7)*cos(start+v*(tip-start)), -69+( -r+2-j*4)*sin(start+v*(tip-start))], j?1.1:2+u,u);
    }
    for(let i=0;i<3;i++)dust(p,x+12+i*6,y+6+2*i,2.15+u,2+i*.65,sun);
    flash(p,x+5,y+3,4+u*4,sun);
  } else if(name==='drain'){
    for(let i=0;i<7;i++){
      const v=(u+i/7)%1, r=25+20*(1-v);
      const a=.62+v*4.15+i*.13;
      gem(p,x+r*sin(a),y+26-v*49,1+(i%3===0),2+i%4,sand,k===n-1);
    }
    for(const d of signs) stroke(p,sand,v=>[x+d*(17+7*sin(v*PI)),y-19+38*v],1.1+u,u);
  } else {
    for(const [i,[a,b]] of [pins.seal[col],twin[col]].entries()){
      const d=i===0?-1:1;
      const tip=i===0?max(a-13,-79):min(a+17,63);
      stroke(p,seal,v=>[tip+d*(1+sin(v*PI)*4),b-54+60*v],1.5+1.4*u,u);
      gem(p,tip,b+6+11*u,3,6+u*2,seal,k===n-1);
      for(let j=1;j<=3;j++) dust(p,tip+d*(4+j),b+7-13*j+3*((j+k)%3),1.57,2+j,seal);
      if(k>=n-3)flash(p,tip,b-43,8,seal);
    }
  }
}

function strike(p,name,k){
  const u=k/8,q=out(u),h=1-u,hot=k<2;
  switch(name){
    case 'glint':{ // twin reflections spring from the locked footprint
      for(const d of signs){
        const x=d*(8+45*q),y=-18-18*q;
        stroke(p,moon,v=>[x+d*(17*sin(PI*v)-8*v),y+31-61*v+u*9*v],5*h,h);
        for(let j=0;j<4;j++){
          const a=1.9+j*.41;
          gem(p,d*(13+j*10+23*q),-6-11*q-abs(cos(a))*56*sin(PI*u*.8),h*3,h*(6-j),moon,hot);
        }
        if(k<4)flash(p,x+d*11,y+9,14*h,moon);
      }
      break;
    }
    case 'script':{ // paired ink flicks, never a second opening in the wall
      for(let j=0;j<2;j++){
        stroke(p,ink,v=>[31+q*19+11*j+v*(39-11*q),-11-j*5-55*v*v+12*q],h*(5-2*j),h);
        for(let i=0;i<3;i++){
          const x=35+6*i+j*11+(38+11*i)*q;
          const y=-10-38*sin(1.9*u+i*.42)-j*21+12*u*u;
          dust(p,x,y,-.53+.6*u,7*h,ink);
        }
      }
      if(k<4)flash(p,39+23*q,-15,11*h,ink);
      break;
    }
    case 'cut':{ // red lacquer breaks laterally; no floor stamp
      for(let i=0;i<8;i++){
        const a=-1.42+i*.36;
        const x=39+(34+i*2)*cos(a)*q,y=-54+(25+i)*sin(a)*q+28*u*u;
        gem(p,x,y,2.8*h,6*h,ink,hot);
        dust(p,x+5,y-3,a+.8*u,6*h,ink);
      }
      if(k<3)flash(p,48,-56,14*h,ink);
      break;
    }
    case 'arc':{ // amber gnomon, long afterimage at the front of the swing
      for(let j=0;j<3;j++){
        const a=-1.32+1.32*q+j*.08, b=.78+.43*q;
        stroke(p,sun,v=>[35+(102+10*j)*cos(a+(b-a)*v),-84+(93-6*j)*sin(a+(b-a)*v)],h*[1.4,6.4,1.6][j],h);
      }
      for(let i=0;i<7;i++){
        const a=-1.04+.28*i+.55*q;
        dust(p,35+(114+18*q)*cos(a),-84+76*sin(a),a+1.56,(4+i%3*3)*h,sun);
      }
      if(k<4)flash(p,142-12*q,-70+38*q,14*h,sun);
      break;
    }
    case 'drain':{ // violet sand collapses UP on the recorded target
      for(const d of signs){
        stroke(p,sand,v=>[d*(11+(58-30*u)*(1-v)**1.5+14*sin(PI*v*1.5)), -6-93*v-26*u],h*4,h);
        for(let i=0;i<6;i++){
          const v=(i*.17+u*.75)%1;
          gem(p,d*(14+51*(1-v)+8*cos(i*2)), -3-112*v,2*h,6*h,sand,hot);
        }
      }
      if(k<4)flash(p,0,-99-26*u,12*h,sand);
      break;
    }
    case 'echo':{ // universal recoil, never indicate the result: J13 owns verdicts
      for(const d of signs){
        const a=1.05-1.6*q;
        for(let j=0;j<5;j++){
          const w=a-.23*j,r=72-27*q+3*(j%2);
          const x=d*r*cos(w),y=-10+d*.47*r*sin(w);
          dust(p,x,y,w,3+h*(6-j),sun);
          if(j===0)gem(p,x,y,2*h,h*4,sun,hot);
        }
      }
      break;
    }
    case 'core':{ // only on genuine CourtCoreOpen. Split the casing, leave face clear.
      for(const d of signs){
        const a=46+31*q;
        stroke(p,jade,v=>[d*(a+4*sin(PI*v)-12*v),-56-104*v+8*u],5*h,h);
        for(let i=0;i<4;i++){
          const x=d*(a+2+i%2*2),y=-62-27*i-24*q;
          gem(p,x,y,3*h,8*h,jade,hot);
          if(i===2&&k<4)flash(p,x,y,9*h,jade);
        }
      }
      break;
    }
    case 'seal':{ // two plunging spindles; attached to keeper, not to gap centre
      for(const a of [-53,56]){
        const d=Math.sign(a);
        stroke(p,seal,v=>[a+d*(2+sin(PI*v)*8+9*q),-24-93*v*h+10*q],h*4,h);
        for(let i=0;i<4;i++){
          const x=a+d*(1+i*3+6*q),y=-23-12*i-18*sin(PI*u)+12*u*u;
          gem(p,x,y,2*h,h*(7-i),seal,hot);
          dust(p,x+d*6,y-5,1.57,5*h,seal);
        }
        if(k<4)flash(p,a+d*(7+16*q),-24+10*q,12*h,seal);
      }
      break;
    }
  }
}

// Keep the navigation/catalogue and rendering driven by the same cut timing.
const W=176,H=192, specs=[
  ['glint',830,56,157],['script',1200,46,152],['arc',1050,23,191],
  ['drain',1350,47,191],['seal',1050,96,160],
  ['glint',0,88,138],['script',0,32,157],['cut',0,32,157],['arc',0,3,182],
  ['drain',0,88,156],['seal',0,88,153],['echo',0,88,154],['core',0,88,186]
];
let length=0;
export const clips=specs.map(([name,ms,pivotX,pivotY])=>{
  const start=length,count=ms?Math.ceil(ms/125):8;
  length+=count;
  const event=ms?'EnemyWarning':name==='core'?'CourtCoreOpen':name==='cut'?'Interrupted':'EnemyAttack';
  const detail=name==='core'?'':'court_'+(name==='cut'?'script':name);
  const anchor=!ms&&['glint','drain','echo'].includes(name)?'point':'source';
  return {id:'court_'+name+(ms?'_windup':''),event,detail,start,count,fps:ms?8:20,anchor,pivotX,pivotY};
});
export const meta={name:'Deep court',desc:'Mirror, scribe and keeper: pen, brass, lacquer and clockwork.',
  tags:['dnf','court'],size:[W,H],origin:[0,0],duration:length/20,loop:false,fps:20,bg:'dark',options:{seed:13}};
export function draw(p,t){
  const i=Math.round(t*20),ix=clips.findIndex(c=>i<c.start+c.count);
  if(ix<0)return;
  const c=clips[ix], [name,ms]=specs[ix];
  // Lift floor accents inside the artwork, keeping the anchor at the sampled
  // event point and all alpha above the bottom skill bar at Front=582.
  const lift=!ms&&name==='echo'?24:!ms&&name==='glint'?10:0;
  p.place(p.tx+c.pivotX,p.ty+c.pivotY-lift);
  if(ms)windup(p,name,i-c.start,c.count,ms);
  else strike(p,name,i-c.start);
}
