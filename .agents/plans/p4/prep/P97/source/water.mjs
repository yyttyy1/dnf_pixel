// P97: a split ford, droplets and three signal glyphs. No stock FX or actors.
import {writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createFrame,painterFor,composite,hex} from '../../../../../skills/pixelfx/engine/src/core/index.js';
import {encodePNG} from '../../../../../skills/pixelfx/engine/tools/lib/png.mjs';
const out=process.argv[2]||fileURLToPath(new URL('../art/',import.meta.url));
const [ink,navy,blue,teal,lit,mint,white,cream,brass,gold,ember,red,violet,purple,plum,coral]=
 ['231d37','27426a','1e6991','2198a3','58d7be','97ffe0','fffefa','fff6de','ef9744','ffdf70','ff7138','ba2842','b585fa','704cbb','48396d','ff9f89'].map(hex);
function page(name,draw,size=64,pivot=56,count=24,cols=8,height=size){
 const w=size*cols,h=height*count/cols,pixels=new Uint8ClampedArray(w*h*4);
 for(let i=0;i<=count;i++){
   const f=createFrame(size,height), p=painterFor(f).place(size/2,pivot);
   // Use real partial coverage on this local brush, not the engine's default Bayer fade.
   p.put=(sx,sy,c,a=1)=>p.blendPx(sx,sy,c,a);
   draw(p,i);
   const a=composite(f,new Uint8ClampedArray(size*height*4),null);
   if(i===count){if(a.some(n=>n))throw Error(name+' missing clear');break;}
   for(let y=0;y<height;y++){
     const row=a.subarray(y*size*4,(y+1)*size*4);
     if(row[3]||row.at(-1)||((!y||y===height-1)&&row.some(n=>n)))throw Error(name+' cut '+i+' at '+y);
     pixels.set(row,((Math.floor(i/cols)*height+y)*w+(i%cols)*size)*4);
   }
 }
 writeFileSync(resolve(out,name+'.png'),encodePNG(w,h,pixels));
}
function star(p,x,y,r,c){
 p.glow(x,y,r+3,c,.53);p.line(x-r+1,y,x+r-1,y,c);p.line(x,y-r,x,y+r,c);p.rect(x,y-1,1,3,white);
}
function ford(p,i){
 if(i>=24)return;
 const wave=i>=12&&i<18,fade=i>=18,k=i%6,amp=fade?(24-i)/6:i===8?.5:1;
 for(const s of [-1,1]){
   const cx=s*10,cy=s-1,r=(wave?17:14)+((i+(s===1?2:0))%4);
   p.ellipse(cx,cy,r,4,navy,.6*amp);p.ellipse(cx,cy,r-2,3,teal,.72*amp);
   for(const dy of [-1,1]){
     const h=dy*3;
     p.polyline([[cx-r,cy],[cx-r+3,cy+h+dy],[cx+3,cy+h+dy],[cx+r-3,cy+h],[cx+r,cy]],s*dy===1?mint:lit,.8*amp);
     p.line(cx-r+5,cy+h,cx-r+10+k,cy+h,white,.8*amp);
   }
   p.line(cx-7,cy,cx+6,cy,blue,.94*amp);
 }
 if(i>=8&&i<=11){
   const d=3+(i-8)*3;
   p.polyline([[-d,0],[0,-4],[d,0],[0,4],[-d,0]],gold);p.glow(0,-1,6,gold,.65);
 }
}
function crest(p,i){
 if(i>=24)return;
 const wave=i>=12&&i<18,fade=i>=18,k=i%6;
 const size=wave?[7,11,16,13,8,5][k]:fade?6-k:i<8?2:[3,6,3,11][i-8];
 for(const s of [-1,1]){
   const x=s*9+(wave?-6:0),y=s+1;
   const dir=wave?-1:s,a=fade?(6-k)/6:.96;
   const u=x+dir*10,v=y-size;
   p.poly([[x,y],[x+dir*7,y-2],[u,v],[u+dir*4,v+3],[u+dir*2,y-2],[x+dir*5,y+2]],blue,a);
   p.polyline([[x+dir*2,y],[x+dir*6,y-1],[u,v],[u+dir*3,v+2]],mint,a);
   p.line(x,y,x+dir*5,y,white,a);
   if(size>3){p.rect(u-dir*2,v-5,2,3,lit,a);p.line(u-dir*2,v-5,u-dir*2,v-4,white,a);}
   if(wave||i===11)star(p,u-dir*3,v,3,mint);
 }
 if(fade)for(let j=0;j<4;j++){
   const x=-14+8*j+((j*5+k)%4),y=-8-5*k-j*2;
   p.line(x,y,x,y-2,lit,(6-k)/6);p.blend(x,y,white,(6-k)/6);
 }
}
function chorus(p,i){
 if(i>=24)return;
 const k=i%8,a=[.6,.8,.94,1,1,1,1,1][k];
 if(i<8){
   // Ember rail: paired open chevrons, flames bend away from the track.
   const x=-10+k*3;
   for(const s of [-1,1]){
     const y=-13+s*4,tip=x+12;
     p.poly([[tip,y],[x-1,y+s*12],[x-17,y+s*(10-k%3)],[x-8,y+s*8],[x-12,y+s*4],[x,y+s*6]],red,a);
     p.polyline([[x-12,y+s*9],[x-2,y+s*9],[tip,y],[x-2,y+s*6],[x-8,y+s*5]],ember,a);
     p.line(x-4,y+s*9,x+9,y+s*1,gold,a);
     p.line(x+1,y+s*6,x+8,y+s*1,cream,a);p.glow(x+5,y+s*3,7,ember,.56);
   }
   star(p,x+12,-13,4,gold);
 }else if(i<16){
   // Mist owl: two fluttering paper wings shelter a descending lamp.
   const y=-31+k*3;
   for(const s of [-1,1]){
     const u=s*(20-k),v=y-7+(k%3)*2;
     p.poly([[s*3,y],[u,v],[u-s*3,v+6],[s*13,y+2],[s*15,y+4],[s*6,y+7]],plum,a);
     p.poly([[s*5,y],[u,v],[u-s*4,v+5],[s*7,y+3]],violet,a);
     p.line(s*6,y,u,v,cream,a);p.line(s*7,y+5,s*12,y+3,violet,a);
   }
   p.poly([[0,y-9],[7,y],[0,y+10],[-7,y]],purple);
   p.poly([[0,y-7],[5,y],[0,y+7],[-5,y]],brass);
   p.line(0,y+7,0,y+12,gold);p.line(-3,y-7,3,y-7,gold);star(p,0,y,4,gold);
 }else{
   // Ore split: static clear centre framed by two slates, never fill the safe opening.
   for(const s of [-1,1]){
     const x=s*(7+k),u=x+s*7,y=-8-k*3;
     p.poly([[x,-5],[x,y+2],[u,y-4],[u+s*3,y+5],[u,-2]],navy);
     p.poly([[x,-6],[x,y+3],[u,y-2],[u,-4]],teal,a);
     p.poly([[x,y+1],[u,y-4],[u+s*3,y+4],[u,y+2]],brass);
     p.line(x,y+2,u,y-3,gold);p.line(x+s*2,y+4,x+s*2,-6,mint);star(p,u,y-3,3,gold);
     p.polyline([[x,-3],[u,-1],[u+s*6,-4]],gold);
   }
 }
}
page('ford',ford);page('crest',crest);page('chorus',chorus);

// Only the 80 px central strip stretches. Both endcaps keep the exact world-space radius.
function line(p,i){
 if(i>=32)return;
 const cap=i%2,k=(i>>1)%4,stage=i>>3;
 if(!stage){
   if(cap){
     for(const s of [-1,1])p.line(-7,7*s,7,-7*s,coral,.88);
   }else for(let x=-40;x<40;x+=10)p.line(x,0,x+4,0,coral,.82);
   return;
 }
 const large=stage===1||stage===2&&k<2,r=large?42:16;
 const amp=stage===3?[1,.84,.55,.27][k]:1,flash=stage===2&&k===0||stage===3&&k===0;
 const lo=cap?-r:-40,hi=cap?0:40;
 for(let x=lo;x<hi;x++)for(let y=-r;y<r;y++){
   const d=cap?Math.hypot(x+.5,y+.5):Math.abs(y+.5);
   if(d>r)continue;
   const arc=cap?Math.round(Math.atan2(y+.5,-x-.5)*r):x;
   let c=d<16?blue:teal,a=flash?.33:d<16?.22:.1;
   if(d>r-3){ c=navy;a=.92; }
   if(d>r-2){ c=flash?white:large?lit:gold;a=.93; }
   if(d>r-1&&((arc+96+4*k)%16)<8){ c=cream;a=1; }
   if(large&&d<=16&&d>14&&(arc+72+3*k)%12<6){ c=gold;a=.87; }
   p.blend(x,y,c,a*amp);
 }
 if(cap){
   p.polyline([[-r+9,-6],[-r+3,0],[-r+9,6]],white,amp);
   p.line(-r+4,0,-r+14,0,large?mint:gold,amp);
 }else{
   for(let x=-32+4*k;x<32;x+=16){
     const sign=stage===3?-1:1;
     p.polyline([[x,-4],[x+sign*3,0],[x,4]],large?mint:cream,.91*amp);
   }
 }
}
page('line',line,96,48,32);

// Rail, latch, field and cut-out contours: unlocked dash vs locked double rule.
function edge(p,i){
 if(i>=8)return;
 const c=[ember,violet,gold,mint][i>>1];
 p.rect(-60,-2,120,4,ink,.72);
 for(let x=-60;x<60;x++){
    if(i%2||(x+62)%12<8)p.line(x,-1,x,0,c);
    if(i%2&&Math.abs(x)>=54)p.blend(x,-1,cream,.94);
 }
}
page('edge',edge,128,8,8,8,16);
