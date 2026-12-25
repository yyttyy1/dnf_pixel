// Template: build.py embeds the measured contact data into motion.js.
;(function (api, data) {
  'use strict';
  const frames = data.frames;
  const idOf = (prefix, n) => prefix + String(n).padStart(2,'0');
  const pathOf = id => 'frames/' + id + '.png';

  function create(initial = 1) {
    let state, id, face, x, index, sub, left, elapsed, frame;
    function show(name, key, i = 0, k = 0, step = frames[key].dx, hold = frames[key].ms) {
      state=name; id=key; index=i; sub=k; left=hold; x+=face*step;
    }
    function sample(dx) {
      const contacts = {};
      for(const [key,[col,y]] of Object.entries(frames[id].contacts)) {
        // The local pivot is an edge, the sampled ink is a pixel column.
        contacts[key] = [x+(face===1 ? col : 255-col)-128, y];
      }
      return frame={id,state,path:pathOf(id),face,x,dx,ms:elapsed,remaining:left,contacts};
    }
    function reset(facing = initial) {
      x=elapsed=0; face=facing<0?-1:1;
      show('idle','i00');
      return sample(0);
    }
    function launch(dir) {
      if (face !== dir) {
        face=dir;
        show('turn','i00',0,0,0,40);
      } else show('start','s1',0,1);
    }
    function bridge(name,prefix,k) {
      show(name,idOf(prefix,index)+'_'+k,index,k);
    }
    function loop(name,i,delta) {
      show(name,idOf(name[0],i),i,0,delta);
    }
    function next(dir,run) {
      const onward=dir===face;
      switch(state) {
      case 'idle': loop('idle',(index+1)%6); break;
      case 'turn': if(dir) launch(dir); else show('idle','i00'); break;
      case 'start':
        if(sub<4) show('start','s'+(sub+1),0,sub+1);
        else loop('walk',15,data.start);
        break;
      case 'walk':
        if(!onward) bridge('stop','p',1);
        else if(run) bridge('accel','a',1);
        else loop('walk',(index+1)%24);
        break;
      case 'accel':
        if(sub<5) bridge('accel','a',sub+1);
        else loop('run',index<12?7:0,data.accel);
        break;
      case 'run':
        // Finish toe-off and flight before trying to plant a brake foot.
        if((!onward || !run) && index%7<4) bridge('brake','b',1);
        else loop('run',(index+1)%14);
        break;
      case 'brake':
        if(sub<4) bridge('brake','b',sub+1);
        else loop('walk',(data.walk[index%7]+(index<7?0:12))%24,data.brake[index%7]);
        break;
      case 'stop':
        if(sub<4) bridge('stop','p',sub+1);
        else if(dir) launch(dir);
        else show('idle','i00');
        break;
      }
    }
    function step(dtMs,dir=0,run=false) {
      if(!Number.isFinite(dtMs)||dtMs<0) throw new RangeError('dtMs');
      const old=x;
      dir=Math.sign(dir)||0;
      if(state==='idle' && dir) launch(dir);
      elapsed+=dtMs;
      while(dtMs>=left) {
        dtMs-=left;
        next(dir,run);
      }
      left-=dtMs;
      return sample(x-old);
    }
    reset();
    return {step,reset,get frame(){return frame;}};
  }
  api.SwordMotion={create,paths:Object.keys(frames).map(pathOf),frames};
})(globalThis, /*MOTION_DATA*/null);
