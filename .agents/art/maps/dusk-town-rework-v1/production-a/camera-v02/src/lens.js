// Both the browser and the exported frames use the same integer source rectangle.
const VIEW_W = 640, VIEW_H = 360;
const clamp = (v, max) => Math.min(max, Math.max(0, v));
const distance = (p, q) => Math.hypot(q.x - p.x, q.y - p.y);

class TownLens {
  constructor(town, speed = 144, dwell = 1.1) {
    this.town = town;
    this.speed = speed;
    this.stops = [];
    this.length = this.duration = 0;
    for (const [x, y] of town.route) {
      const prev = this.stops.at(-1);
      const d = prev ? distance(prev, {x, y}) : 0;
      if (prev && d === 0) continue;
      this.length += d;
      this.duration += d / speed;
      const site = town.sites.find(s => s.x === x && s.y === y);
      const arrival = this.duration;
      if (site) this.duration += dwell;
      this.stops.push({x, y, site, arrival, leave: this.duration, length: this.length});
    }
    this.seek(0);
  }

  frame(point = this) {
    const x = Math.round(point.x), y = Math.round(point.y);
    const left = clamp(x - VIEW_W / 2, this.town.width - VIEW_W);
    const top = clamp(y - VIEW_H / 2, this.town.height - VIEW_H);
    return {x, y, left, top, px: x - left, py: y - top};
  }

  seek(t) {
    this.time = clamp(t, this.duration);
    const i = this.stops.findIndex(p => this.time <= p.leave);
    const b = this.stops[i];
    this.offRoute = false;
    if (this.time >= b.arrival) {
      this.x = b.x; this.y = b.y;
      this.travel = b.length;
      this.site = b.site;
      return;
    }
    const a = this.stops[i - 1];
    const fraction = (this.time - a.leave) / (b.arrival - a.leave);
    this.x = a.x + (b.x - a.x) * fraction;
    this.y = a.y + (b.y - a.y) * fraction;
    this.travel = a.length + (b.length - a.length) * fraction;
    this.site = null;
  }

  seekDistance(pixels) {
    const d = clamp(pixels, this.length);
    if (d === this.length) return this.seek(this.duration);
    const i = this.stops.findIndex(p => p.length >= d);
    const next = this.stops[i];
    if (next.length === d) return this.seek(next.arrival);
    this.seek(next.arrival - (next.length - d) / this.speed);
  }

  // Free inspection can leave the supplied path. Rejoin at its nearest point.
  move(x, y) {
    this.x = clamp(x, this.town.width - 1);
    this.y = clamp(y, this.town.height - 1);
    let closest = Infinity;
    for (let i = 1; i < this.stops.length; ++i) {
      const a = this.stops[i - 1], b = this.stops[i];
      const dx = b.x - a.x, dy = b.y - a.y;
      const f = clamp(((this.x - a.x)*dx + (this.y - a.y)*dy) / (dx*dx + dy*dy), 1);
      const q = {x: a.x + dx*f, y: a.y + dy*f};
      const d = distance(this, q);
      if (d < closest) {
        closest = d;
        this.join = q;
        this.time = f === 0 ? a.arrival : a.leave + (b.arrival - a.leave)*f;
        this.travel = a.length + (b.length - a.length)*f;
      }
    }
    this.offRoute = true;
    this.site = this.town.sites.find(s => distance(s, this) < 1);
  }

  advance(dt) {
    if (this.offRoute) {
      const d = distance(this, this.join);
      if (d > dt * this.speed) {
        this.x += (this.join.x - this.x) * dt * this.speed / d;
        this.y += (this.join.y - this.y) * dt * this.speed / d;
        this.site = null;
        return;
      }
      dt -= d / this.speed;
    }
    this.seek(this.time + dt);
  }
}
