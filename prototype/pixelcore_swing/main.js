// @ts-check
// A character or model sheet: the views on the top row, a walk strip on the bottom row, on plain paper under one even
// light. `new-project --kind character` copies this file as main.js. There is no plan.json and no blockout here.
//   the paper     ONE baked layer: a backdrop at Z.WALL with occ 0 (at occ 255 it would put every figure in shade;
//                 with no layer at all the sheet light's dark sky shows) and, under each row, a floor one step darker
//   the light     sheetEnv(): ambient and one soft key, no fog, no lamps, no cast shadows. No layerStack, no keyLight
//   the boxes     one per cell, named figure:<view>, each from its OWN rig, so the lit-frame check reads that cell's
//                 silhouette: `round.mjs --box figure:front`, `shot.mjs index.html --box figure:side --scale 4`
// REPLACE the body (the table of characters.md §0 names the plan: createBiped, createQuadruped, createPlan), its ramps
// and parts. A view must read as DRAWN from that side: both eyes, both legs and the feet from the front, no face from
// behind. A figure stands 80 px or more where the cells allow, never under 40.
import { createApp, setFrame, withUrlEnv, bakeScene, Z, rampFrom, buildPalette, registerPalette, cycle,
  createBiped, createPoseSheet, createSheetCell, sheetCell, turnaroundView, sheetEnv, actorBoxFrom, actorBoxes,
  createUiTheme, uiText } from './engine/pixelcore.js';

const FRAME = { width: 480, height: 270 };                   // px:size  (new-project --size rewrites this line)
const S = setFrame(FRAME.width, FRAME.height), W = FRAME.width, H = FRAME.height;
const T = 4, STEPS = 2;                                      // the walk strip's loop, seconds, and the strides in it
const KEY = /** @type {[number, number]} */ ([-0.55, -0.83]);   // the direction TO the key: the sheet's and every figure's

// PLACEHOLDER ramps, dark → light. Plan the VALUES: hair dark, skin light, top mid, legs dark, two steps apart.
const SKIN = rampFrom([0x2c1810, 0x6e4030, 0xb07858, 0xdcaa84, 0xf6dcc0], 6);
const COAT = rampFrom([0x0e1420, 0x223448, 0x3c5a74, 0x6688a0, 0xa4c0cc], 6);
const CLOTH = rampFrom([0x16130f, 0x34302a, 0x5a544a, 0x8a8474, 0xc8c2ae], 6);
const HAIR = rampFrom([0x45546b, 0x8798ae, 0xcbd6e1, 0xffffff], 4);
const PAPER = rampFrom([0x3a3c44, 0x6c7078, 0xa4a8ae, 0xd4d6d8], 10);  // neutral, and fine enough to hold a shadow's tone on the floor
registerPalette('sheet', buildPalette({ ramps: [SKIN, COAT, CLOTH, HAIR, PAPER] }));
const ENV = withUrlEnv({ palette: 'sheet', ...sheetEnv({ key: KEY }) });

const VIEWS = 3;                                             // front, 3/4, side, back (5 adds the 3/4 back, 8 goes round)
const SHEET = createPoseSheet({ cols: VIEWS, rows: 2, view: [W, H], pad: S.px(10), label: 12 });
const C = createSheetCell(), V = { yaw: 0, label: '' };
const FIG_H = Math.max(24, Math.round((SHEET.floor - SHEET.label) * 0.82));
// no `name`: a rig's own box has ONE name, so every cell would overwrite the last; the cells report their own below
let swordAngle = 0;
const makeRig = () => createBiped({ H: FIG_H, head: 0.36, skin: SKIN, top: COAT, legs: CLOTH, hair: HAIR, sleeve: 'short', face: true, outline: 0x0b0a0e, belt: true, light: KEY, z: Z.ACTOR,
  parts: { blade: { ramp: PAPER, layer: 'front' }, spikes: { ramp: HAIR, layer: 'head' } },
  add(fig, J, layer) {
    if (layer === 'head') {
      const x=J.headU,y=J.headV,r=J.headR,p=fig.part.spikes;
      for(let i=0;i<5;i++){const u=x-r*0.8+i*r*0.36;fig.capsule(u,y+r*0.65,u+2,y+r*(1.15+(i%2)*0.23),2,0.2,p);}
      return;
    }
    if (layer !== 'front' || !Number.isFinite(J.handU[0])) return;
    const x=J.handU[0], y=J.handV[0], dx=Math.cos(swordAngle), dy=Math.sin(swordAngle), part=fig.part.blade;
    fig.capsule(x-dx*3,y-dy*3,x+dx*6,y+dy*6,1.5,1.5,part);
    fig.capsule(x+dx*6-dy*5,y+dy*6+dx*5,x+dx*6+dy*5,y+dy*6-dx*5,1,1,part);
    fig.capsule(x+dx*7,y+dy*7,x+dx*40,y+dy*40,2.5,0.1,part);
  }
});
const KEYS = [
  { hand:[-9,38,-9,22], bow:-0.12, stride:0.05, angle:1.45 },
  { hand:[24,30,-12,24], bow:0.28, stride:0.22, angle:0.08 },
  { hand:[21,19,-10,26], bow:0.18, stride:0.25, angle:-0.5 }
];
const RIGS = Array.from({ length: SHEET.n }, makeRig);
/** each cell's label and box name, fixed once */
const CELLS = RIGS.map((_, i) => {
  sheetCell(SHEET, i, C);
  const label = C.row === 0 ? ['WINDUP','STRIKE','FOLLOW'][C.col] : `SWING ${C.col + 1}`;
  return { label, name: `figure:${label.replace(/[^a-z0-9]+/gi, '-')}` };
});
const theme = createUiTheme({ text: PAPER[0], ink: PAPER[9] });
const FLOOR_BAND = [Z.SURFACE - 0.02, Z.SURFACE + 0.03];     // where a contact shadow may land: the floor, never the backdrop

/** @param {any} app */
const scene = (app) => ({
  camera: { x: 0, y: 0 },
  enter() {
    const baked = bakeScene({ seed: 1, view: [W, H], size: [W, H], layers: [{ name: 'surface', z: Z.SURFACE, parallax: 1 }],
      stages: [{ name: 'paper', paint(ctx) {
        const P = ctx.layers.surface;
        P.brush({ z: Z.WALL, occ: 0 }); P.rect(0, 0, W, H, PAPER[6]);
        P.brush({ z: Z.SURFACE, occ: 0 });                    // the floor: from each row's foot line to the row's end
        for (let row = 0; row < SHEET.rows; row++) { sheetCell(SHEET, row * SHEET.cols, C); P.rect(0, C.floor, W, C.y0 + C.h - C.floor, PAPER[4]); }
      } }] });
    app.renderer.setEnvironment(ENV);
    app.renderer.preloadPalette('sheet');
    app.setLayers(baked);
  },
  /** @param {any} r */
  render(r) {
    r.fx.style({ on: FLOOR_BAND });
    for (let i = 0; i < SHEET.n; i++) {
      sheetCell(SHEET, i, C);
      const R = RIGS[i], p = R.pose;
      const t=(r.time+C.col*0.18)%1.6;
      const k=KEYS[C.row===0 ? C.col : t<0.4?0:t<0.56?1:t<0.95?2:0];
      p.yaw=0.45; p.turn=1; p.legs='walk'; p.stride=k.stride; p.bow=k.bow; p.hands.set(k.hand); swordAngle=k.angle;
      R.build();
      R.draw(r, C.x, C.floor);
      actorBoxFrom(CELLS[i].name, R.fig, C.x, C.floor, r.time);
    }
    r.fx.style({ on: null });
  },
  /** @param {any} ui */
  drawUi(ui) { for (let i = 0; i < SHEET.n; i++) { sheetCell(SHEET, i, C); uiText(ui, CELLS[i].label, C.lx, C.ly, theme); } },
  time() {},                                                 // nothing to replay: render reads r.time
  inspect: () => ({ warnings: [], views: VIEWS, cells: SHEET.n, figure: FIG_H, loop: T }),
  boxes: () => actorBoxes(),                                 // __px.boxes() and the lit-frame check (__px.figures())
});

const app = await createApp({ canvas: /** @type {HTMLCanvasElement} */ (document.getElementById('view')), ...FRAME, seed: 1,
  scenes: { main: scene }, initial: 'main' });
app.start();
