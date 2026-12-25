// Original four blade treatments. Read-only project pixelfx painter; no stock actors.
import {createFrame,painterFor,composite,hex} from '../../../../skills/pixelfx/engine/src/core/index.js';
import {readFileSync, writeFileSync} from 'node:fs';
const [deep,blue,azure,ice,pearl,white]=['284b87','327cae','4dbbe3','8febff','d7f8ff','ffffff'].map(hex);
const mix=([x,y],[u,v],a)=>[x+(u-x)*a,y+(v-y)*a];
const add=([x,y],a,b)=>[x+a,y+b];
const clamp=t=>Math.max(0,Math.min(1,t));
const quad=(a,b,c)=>t=>mix(mix(a,b,t),mix(b,c,t),t);
const len=([x,y],[a,b])=>Math.hypot(x-a,y-b);

// Stamp hard pixel cross sections. Width and translucency belong to the stroke,
// never to an actor silhouette. Only the tight inner edge carries white.
function pen(p,path,width,color,alpha,from=0,to=1){
    // Re-sample by distance to keep the thickness even as the blade decelerates.
    const steps=48, pts=[path(from)], ds=[0];
    for(let i=1;i<=steps;i++){
        pts.push(path(from+(to-from)*i/steps));
        ds.push(ds[i-1]+len(pts[i-1],pts[i]));
    }
    const n=Math.ceil(ds[steps]*1.2)+1;
    for(let i=0,j=1;i<=n;i++){
        const t=i/n, d=t*ds[steps];
        while(j<steps && ds[j]<d) j++;
        const [x,y]=mix(pts[j-1],pts[j],(d-ds[j-1])/(ds[j]-ds[j-1]||1));
        const r=(typeof width==='function'?width(t):width)*(.3+.7*clamp(ds[steps]/60));
        const a=typeof alpha==='function'?alpha(t):alpha;
        if(r<=0 || a<=0) continue;
        const w=Math.floor(r);
        for(let dy=-w;dy<=w;dy++) for(let dx=-w;dx<=w;dx++) if(dy*dy+dx*dx<=r*r) p.blend(x+dx,y+dy,color,a);
    }
}
function edge(p,r,a,hot){
    const path=t=>mix(r.guard,r.tip,t);
    pen(p,path,t=>1.9*Math.sin(t*Math.PI),azure,a*.35,.22,1);
    pen(p,path,.6,hot?white:pearl,a,.4,1);
    p.glow(...r.tip,hot?10:6,ice,.48*a);
}

function slash(p,r,b,o){
    const t=r.ms, a=clamp((t-205)/30)*clamp((350-t)/70);
    if(!a) return;
    const tail=o.poses.find(v=>v.ms===190).tip;
    const fold=clamp((t-249)/101), head=r.tip;
    const start=mix(tail,head,.53*fold),mid=mix(start,head,.61);
    const sweep=quad(start,add(mid,22*fold,14-32*fold),head);
    if(b){
        pen(p,sweep,u=>.6+3.6*Math.sin(u*Math.PI),blue,u=>a*(.04+u*.14));
        pen(p,sweep,u=>.6+1.7*Math.sin(u*Math.PI),azure,u=>a*(.1+u*.3));
        pen(p,sweep,.6,ice,u=>a*(.3+.58*u),.08,1);
        pen(p,u=>add(sweep(u),-2,7-14*fold),.6,azure,a*.44,.13,.47);
    } else {
        pen(p,sweep,.8,pearl,a,.69,1);
        edge(p,r,a,t===249);
    }
}

function chase(p,r,b,o){
    const t=r.ms, a=clamp((t-86)/30)*clamp((216-t)/66);
    if(!a) return;
    const trail=o.poses.filter(v=>v.ms>=86 && v.ms<t);
    if(b){
        for(const v of [trail.at(-2),trail.at(-4)].filter(Boolean)){
            const fade=clamp(1-(t-v.ms)/78)*a;
            if(!fade) continue;
            const path=u=>mix(v.guard,v.tip,u);
            pen(p,path,u=>.5+1.9*Math.sin(u*Math.PI),blue,fade*.24,.23,1);
            pen(p,path,.65,ice,fade*.7,.38,1);
        }
    }
    const foot=mix(trail[0].tip,trail.at(-1).tip,clamp((t-140)/100));
    const rim=quad(foot,[r.tip[0]+6,foot[1]],r.tip);
    if(b){
        pen(p,rim,u=>3.6*u,azure,a*.35);
        pen(p,rim,.6,ice,a,.15,1);
    }else{
        pen(p,rim,.6,pearl,a,.75,1);
        edge(p,r,a,t===128.5);
    }
}

function cleave(p,r,b,o){
    const t=r.ms, a=clamp((t-215)/70)*clamp((420-t)/65);
    if(!a) return;
    if(!b) edge(p,r,a*(t<=280?.48:1),t===343);
    if(t<=280) return;
    const start=Math.max(280,t-66);
    // Join measured 1-ms tip samples. A 17-ms gap in the actor table spans 62 px.
    const path=u=>{
        const at=start+u*(t-start), lo=Math.floor(at);
        return mix(o.sweep[lo],o.sweep[Math.ceil(at)],at-lo);
    };
    const rim=(u,n)=>mix(path(u),r.guard,n);
    if(b){
        pen(p,u=>rim(u,.084),u=>.7+7*Math.sin(Math.PI*u),deep,u=>a*(.025+.06*u));
        pen(p,u=>rim(u,.045),u=>.5+4*Math.sin(Math.PI*u),blue,a*.29,.08,1);
        pen(p,path,u=>.6+3.6*Math.sin(Math.PI*u)*u,azure,a*.68);
        pen(p,u=>rim(u,-.085),.5,azure,a*.55,.26,.69);
        pen(p,u=>rim(u,.20),.6,ice,a*.38,.45,.85);
    } else {
        pen(p,path,u=>.5+1.1*Math.sin(Math.PI*u),ice,a,.31,1);
        pen(p,path,.6,t===343?white:pearl,a,.54,1);
    }
}

function ward(p,r,b){
    const t=r.ms;
    if(t>=310) return;
    const firm=t<150, a=firm?.92:.68;
    const reach=6+clamp(t/80)*(firm?18:13);
    const arc=quad(r.tip,add(mix(r.tip,r.guard,.52),reach*2,4),r.guard);
    if(b){
        for(let j=1;j<=reach;j++){
            pen(p,u=>mix(mix(r.tip,r.guard,u),arc(u),j/reach),.8,blue,.08);
        }
        pen(p,arc,1.6,azure,a*.28);
        pen(p,u=>add(arc(u),4,0),.5,azure,a*.58,.25,.63);
    } else {
        edge(p,r,a*.64,false);
        pen(p,arc,.75,ice,a,0,.43);
        pen(p,arc,.75,ice,a,.55,.93);
        pen(p,u=>add(arc(u),-5,0),.7,azure,a*.7,.35,.61);
        const [x,y]=arc(.49);
        for(let i=-3;i<=3;i++){
            const w=3-Math.abs(i);
            p.blend(x+w,y+i,pearl,a); p.blend(x-w,y+i,ice,a);
        }
        p.glow(x,y,7,azure,a*.4);
    }
}

const specs=JSON.parse(readFileSync(0,'utf8'));
const draw={X:slash,A:chase,S:cleave,D:ward};
for(const [key,spec] of Object.entries(specs)) for(const r of spec.poses){
    for(const back of [true,false]){
        const frame=createFrame(256,192), p=painterFor(frame);
        draw[key](p,r,back,spec);
        const out=Buffer.alloc(256*192*4);
        composite(frame,out);
        writeFileSync(1,out);
    }
}
