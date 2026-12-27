// P05 逆潮裂谷. Local screen pixels from the combat foot, facing right.
export const shoal = ['#182443','#1e4871','#277da4','#2bbcc3','#70f1de','#d5ffed','#ffffff'];
export const current = ['#20234d','#3c3285','#6051cb','#9675ff','#e2abff','#c4feff','#ffffff'];
export const gate = ['#163341','#156169','#18ae8e','#45e3ad','#96ffcb','#eeffd1','#ffffff'];
export const brass = ['#462440','#824036','#c37034','#f4ac4a','#ffe77d','#fff8c5','#ffffff'];
export function spec(name, desc, steps, fps, palette=shoal) {
  return {name, desc, tags:['dnf','rift'], size:[320,208], origin:[160,200],
    duration:steps/fps,loop:false,fps,bg:'dark',options:{palette,seed:5}};
}
export const sat = n => Math.max(0,Math.min(1,n));
export const ease = n => 1-(1-sat(n))**3;
// Tapered, lit pen with a dark undercut. Samples are actual pixels, no AA or dither.
export function stroke(p, c, points, width, shine=1, count=112) {
  for (let i=0; i<=count; ++i) {
    const k=i/count, [x,y]=points(k), r=width(k);
    if (r<.2) continue;
    const xi=Math.round(x), yi=Math.round(y), b=Math.ceil(r);
    if (r>1) {
      p.px(xi,yi+b,c[0]);
      p.px(xi,yi-b,c[1]);
      p.px(xi+b,yi,c[0]);
      p.px(xi-b,yi,c[1]);
    }
    for(let dx=-b; dx<=b; ++dx) for(let dy=-b; dy<=b; ++dy) {
      const q=dx*dx+dy*dy;
      if(q>r*r) continue;
      const edge=q>(r-.92)**2;
      const n=edge&&dy>0?1:dy>r*.4?2:dy<-r*.55?3:dy<=-.1?4:3;
      p.px(xi+dx,yi+dy,c[n]);
    }
  }
  for(let i=1; i<count; ++i) {
    const k=i/count, [x,y]=points(k), r=width(k);
    if(r<.55) continue;
    const xx=Math.round(x), yy=Math.round(y-r*.4);
    p.px(xx,yy,c[shine===2?6:shine?5:4]);
    if(r>3 && shine) p.px(xx,yy+1,c[4]);
  }
}
export function pearl(p,c,x,y,r=3,shine=1) {
  if (r<.45) return;
  x=Math.round(x); y=Math.round(y);
  const w=Math.round(r), h=Math.ceil(r*1.4);
  for(let dy=-h;dy<=h;++dy) {
    const a=Math.round((1-Math.abs(dy)/h)*w);
    for(let dx=-a;dx<=a;dx++) {
      const n=dx===a||dx===-a ? dy>0?1:2 : dx>=0?3:4;
      p.px(x+dx,y+dy,c[n]);
    }
  }
  p.line(x,y-Math.floor(h*.65),x,y+Math.floor(h*.2),c[5]);
  if(shine){ p.px(x,y-1,c[6]); p.glow(x,y,2+r*2.4,c[3],.28); }
}
export function gleam(p,c,x,y,r) {
  if (r<1) return;
  x=Math.round(x); y=Math.round(y); r=Math.round(r);
  p.line(x-r,y,x+r,y,c[4]); p.line(x,y-r-2,x,y+r+2,c[4]);
  p.line(x-r*.55,y,x+r*.55,y,c[6]); p.line(x,y-r*.8,x,y+r*.8,c[6]);
  p.glow(x,y,2*r,c[3],.34);
}
