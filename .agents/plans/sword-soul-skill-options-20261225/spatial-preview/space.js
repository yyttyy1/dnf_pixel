'use strict';

// Read-only observer of a single cast's EventBridge sample. All times are active ms.
// Signed world coordinates are relative to the starting foot. No game or damage callback.
class SpatialReplay {
  constructor(data, profile, {facing=1, left=-320, right=320, targets=[]}={}) {
    if (![1,-1].includes(facing) || !(left<=0 && right>=0)) throw Error('Invalid facing or bounds');
    this.data = data;
    this.profile = profile;
    this.facing = facing;
    this.left = left;
    this.right = right;
    this.targets = targets;
    this.cast = 0;
    this.retry();
  }

  retry() {
    this.cast++;
    this.ms = this.x = this.cursor = 0;
    this.cancelled = false;
    this.motion = this.wave = null;
    this.delivered = new Set();
    this.seen = new Set();
    this.contacts = [];
    this.probes = [];
  }

  eligible(t) {
    return this.left<=t.x && t.x<=this.right && Math.abs(t.depth ?? 0)<=this.data.depth;
  }

  note(event, target, ms) {
    // Only the two halves of the same close/far sweep share a target ledger.
    const key = JSON.stringify([this.cast, event.sharedWith ?? event.slot, target.id]);
    if (this.seen.has(key)) return;
    this.seen.add(key);
    this.contacts.push({slot:event.slot, kind:event.kind, target:target.id, ms});
  }

  deliver(event, cast) {
    if (cast!==this.cast || this.cancelled || this.delivered.has(event.slot)) return false;
    if (this.ms!==event.ms) throw Error('Out of order delivery');
    this.delivered.add(event.slot);
    if (event.kind==='lunge') {
      if (this.motion) throw Error('Overlapping movement');
      this.motion = {event, from:this.x};
    } else if (event.kind==='projectile') {
      if (this.wave) throw Error('Overlapping projectiles');
      const wall = this.facing>0 ? this.right : this.left;
      const from = this.x + this.facing*event.originPx;
      const travel = Math.min((wall-from)*this.facing, event.lifetimeMs*event.speedPxPerMs);
      if (travel>0) this.wave = {event, from, travel, x:from};
    } else if (event.kind==='hitbox') {
      const center = this.x + this.facing*event.offsetX;
      this.probes.push({slot:event.slot, ms:event.ms, footX:this.x, center, width:event.sizeW});
      for (const t of this.targets) {
        if (!this.eligible(t)) continue;
        const dx = (t.x-center)*2/event.sizeW;
        const dy = (this.data.pointY-event.offsetY)*2/event.sizeH;
        const inside = event.shape==='circle' ? dx*dx+dy*dy<=1 : Math.max(Math.abs(dx),Math.abs(dy))<=1;
        if (inside) this.note(event,t,event.ms);
      }
    } else throw Error('Unexpected event');
    return true;
  }

  moveTo(ms) {
    if (this.motion) {
      const {event:e,from} = this.motion;
      const k = Math.min(1,(ms-e.ms)/(e.endMs-e.ms));
      this.x = Math.max(this.left,Math.min(this.right,from + this.facing*e.dx*k));
      if (k===1) this.motion = null;
    }
    if (this.wave) {
      const {event:e,from,travel,x} = this.wave;
      const length = Math.min(travel,(ms-e.ms)*e.speedPxPerMs);
      // Sweep the whole crossed interval, including the terminal point before despawn.
      const crossed = [];
      for (const t of this.targets) {
        const distance = (t.x-from)*this.facing;
        if (this.eligible(t) && (t.x-x)*this.facing>0 && distance<=length)
          crossed.push({t,distance});
      }
      crossed.sort((a,b)=>a.distance-b.distance);
      for (const {t,distance} of crossed) this.note(e,t,e.ms+distance/e.speedPxPerMs);
      this.wave.x = from + this.facing*length;
      if (length>=travel) this.wave = null;
    }
    this.ms = ms;
  }

  // An interruption supplied on the incoming step wins ties, before any same-time event.
  advance(ms, interrupt=false) {
    if (!Number.isFinite(ms) || ms<this.ms) throw Error('Use retry before rewinding');
    const events = this.profile.events;
    while (this.cursor<events.length) {
      const e = events[this.cursor];
      if (e.ms>ms || (interrupt && e.ms===ms)) break;
      this.moveTo(e.ms);
      this.deliver(e,this.cast);
      this.cursor++;
    }
    this.moveTo(ms);
    if (interrupt) {
      this.cancelled = true;
      this.cursor = events.length;
      this.motion = null;
      // The already detached wave keeps its own path and ledger until despawn or retry.
    }
    return this;
  }
}

if (typeof module!=='undefined') module.exports = SpatialReplay;
