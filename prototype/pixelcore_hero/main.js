// Hand-built static reconstruction. No createBiped and no reference bitmap sampled as texture.
import {createApp,setFrame,bakeScene,Z,rampFrom,buildPalette,registerPalette,sheetEnv} from './engine/pixelcore.js';
const W=320,H=180;setFrame(W,H);
const C={ink:0x313245,line:0x55526a,hair0:0x85869f,hair1:0xbbbaca,hair2:0xe6e7ef,hair3:0xffffff,skin0:0xbb776d,skin1:0xeaa18b,skin2:0xffc7a2,skin3:0xffdfb5,blue0:0x273d66,blue1:0x3d608e,blue2:0x668db5,blue3:0x9ac2dd,cream0:0xa89a96,cream1:0xd3c5b3,cream2:0xffedcf,eye:0x385895,white:0xffffff,steel0:0x686d88,steel1:0xb2b8cf,steel2:0xe7f1ff,gold:0xdbb16f,bg:0x202636};
registerPalette('hero',buildPalette({ramps:Object.values(C).map(c=>rampFrom([c,c],2))}));
function drawHero(P,ox,oy){
 const Y=y=>y>60?60+(y-60)*0.84:y;
 const poly=(pts,c)=>P.poly(pts.map(([x,y])=>[x+ox,Y(y)+oy]),C[c]);
 const rect=(x,y,w,h,c)=>P.rect(x+ox,Y(y)+oy,w,Math.max(1,Y(y+h)-Y(y)),C[c]);
 const ellipse=(x,y,rx,ry,c)=>P.ellipse(x+ox,Y(y)+oy,rx,y>60?ry*0.84:ry,C[c]);
 // lower body, separated shorts, trousers and high boots
 poly([[54,83],[72,82],[77,94],[74,107],[80,117],[67,119],[62,102],[59,117],[47,117],[50,105],[49,94]],'ink');
 poly([[52,88],[62,87],[61,101],[56,110],[50,109]],'cream1');
 poly([[63,88],[72,87],[74,99],[71,108],[65,109]],'cream2');
 rect(60,90,3,12,'cream0');rect(68,96,5,6,'cream1');
 poly([[49,106],[57,108],[57,114],[59,116],[57,119],[46,119],[46,115]],'ink');
 poly([[65,107],[73,105],[75,113],[79,116],[78,119],[66,119]],'ink');
 rect(49,109,6,3,'steel0');rect(67,108,5,3,'steel0');rect(47,116,9,2,'hair1');rect(68,116,9,2,'hair1');
 // torso silhouette and tunic
 poly([[49,63],[57,59],[68,59],[75,65],[73,81],[76,91],[67,95],[61,91],[49,92],[48,80]],'ink');
 poly([[52,66],[59,62],[65,63],[70,66],[69,79],[72,88],[65,91],[61,87],[52,89]],'blue1');
 poly([[55,65],[59,64],[59,79],[55,82],[52,81]],'blue3');
 poly([[62,65],[66,65],[66,81],[69,87],[63,87]],'cream2');
 rect(59,65,3,20,'cream1');rect(52,82,18,4,'blue0');rect(59,82,5,3,'gold');rect(60,83,3,1,'cream2');
 rect(51,87,4,5,'blue2');rect(69,87,4,5,'blue0');
 rect(54,68,2,12,'cream2');rect(66,68,2,12,'cream1');rect(56,77,3,2,'blue0');rect(63,77,3,2,'blue0');
 rect(53,87,4,2,'blue3');rect(66,87,4,2,'blue2');
 // far bare arm at right
 poly([[71,65],[76,66],[79,77],[78,82],[81,89],[78,94],[74,92],[73,82]],'ink');
 poly([[73,67],[75,68],[77,78],[75,83],[78,89],[76,91],[74,88],[74,79]],'skin2');
 rect(74,81,4,4,'blue0');rect(76,87,3,3,'skin1');
 // near arm on left, bent at elbow toward sword grip
 poly([[49,65],[53,68],[50,78],[46,83],[45,89],[40,90],[39,86],[42,77],[45,68]],'ink');
 poly([[47,68],[50,69],[47,78],[43,83],[42,87],[44,88],[46,81],[49,77]],'skin2');
 rect(42,81,5,5,'blue0');rect(43,82,3,2,'steel1');ellipse(43,89,3,3,'skin1');rect(42,87,3,3,'skin2');
 // neck and ear; face big but not template cylinder
 rect(58,57,9,8,'skin0');rect(60,58,6,6,'skin2');
 ellipse(48,48,5,7,'ink');ellipse(48,48,4,5,'skin1');rect(47,46,2,5,'skin2');
 poly([[48,35],[56,29],[69,30],[78,37],[79,46],[76,55],[69,61],[59,60],[51,55],[48,48]],'ink');
 poly([[50,36],[58,32],[70,33],[76,38],[77,47],[74,54],[68,58],[60,58],[53,53],[50,47]],'skin2');
 poly([[51,43],[53,51],[59,56],[68,58],[61,58],[54,54],[51,49]],'skin1');
 rect(56,48,4,3,'skin3');rect(71,47,4,3,'skin3');
 // eyes, brows, small mouth
 rect(55,41,6,2,'line');rect(69,40,6,2,'line');
 rect(55,44,6,8,'ink');rect(56,45,4,6,'eye');rect(56,45,2,3,'white');rect(58,49,2,2,'blue2');
 rect(69,43,6,8,'ink');rect(70,44,4,6,'eye');rect(70,44,2,3,'white');rect(72,48,2,2,'blue2');
 rect(65,53,3,1,'skin0');rect(64,56,4,1,'skin0');
 // short spiked hair: asymmetrical outer silhouette and separately built locks
 const outer=[[46,46],[42,41],[44,36],[39,32],[45,30],[41,25],[49,26],[43,18],[55,20],[52,11],[65,17],[66,10],[73,20],[77,15],[79,26],[86,22],[83,33],[88,31],[83,41],[79,46],[76,39],[73,33],[68,36],[65,28],[60,38],[56,34],[52,43],[49,39],[48,47]];
 poly(outer,'ink');
 const inside=[[47,42],[45,39],[47,35],[43,32],[49,31],[46,27],[53,29],[47,21],[58,23],[56,16],[65,21],[67,15],[72,26],[76,21],[76,30],[82,27],[79,35],[84,34],[80,41],[77,35],[73,30],[68,33],[65,24],[60,34],[56,31],[52,39],[49,35]];
 poly(inside,'hair2');
 poly([[47,21],[59,25],[64,30],[60,34],[56,31],[52,39],[50,35],[53,29]],'hair1');
 poly([[56,16],[64,19],[70,29],[67,28],[63,23]],'hair3');
 poly([[49,23],[58,25],[62,28],[56,27]],'hair3');
 poly([[68,17],[72,25],[71,30],[69,26]],'hair3');
 poly([[77,24],[76,31],[80,29]],'hair3');
 poly([[47,33],[51,32],[49,37],[48,41],[46,39]],'hair0');
 poly([[61,26],[65,25],[62,33],[59,36]],'hair3');
 rect(47,37,3,5,'steel0');rect(48,37,2,3,'steel2');
 // diagonal longsword, hilt stays attached to near hand, blade points down-right
 poly([[42,87],[45,86],[51,93],[49,95]],'ink');
 poly([[43,88],[45,88],[49,93],[48,94]],'steel0');
 poly([[46,95],[50,91],[54,91],[54,94],[51,97],[48,98]],'gold');
 poly([[50,96],[53,93],[76,116],[77,121],[72,119]],'ink');
 poly([[51,97],[53,95],[74,116],[75,119],[72,117]],'steel1');
 poly([[53,97],[74,117],[73,118],[51,98]],'steel2');
 // fingers in front of hilt
 rect(42,87,3,3,'skin2');rect(44,89,2,2,'skin1');
}
const scene=app=>({camera:{x:0,y:0},enter(){const b=bakeScene({seed:1,view:[W,H],size:[W,H],layers:[{name:'surface',z:Z.SURFACE,parallax:1}],stages:[{name:'hand-built-hero',paint(ctx){const P=ctx.layers.surface;P.brush({z:Z.WALL,occ:0});P.rect(0,0,W,H,C.bg);P.brush({z:Z.ACTOR,occ:0});drawHero(P,96,20);}}]});app.renderer.setEnvironment({palette:'hero',...sheetEnv({key:[-0.5,-0.8]})});app.renderer.preloadPalette('hero');app.setLayers(b);},render(){},time(){},inspect:()=>({warnings:[],method:'custom polygons; static reconstruction; no sprite textures'}),boxes:()=>({'hero':{x:132,y:29,w:55,h:114}})});
const app=await createApp({canvas:document.getElementById('view'),width:W,height:H,seed:1,scenes:{main:scene},initial:'main'});app.start();
