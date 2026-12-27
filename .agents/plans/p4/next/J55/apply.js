// One source layer, before compositing, flipping or scaling. Pure JS: no fetch or DOM.
(() => {
  const api = window.J55;
  const colors = {};
  const rgb = hex => parseInt(hex.slice(1), 16);
  for (const [role, ramps] of Object.entries(api.maps)) {
    colors[role] = Object.create(null);
    for (const [tone, map] of Object.entries(ramps)) {
      colors[role][tone] = new Map(Object.entries(map).map(([s, d]) => [rgb(s), rgb(d)]));
    }
  }
  // A short path is allowed only if no two input packages disagree on that layer.
  const paths = {};
  for (const [role, masks] of Object.entries(api.masks)) {
    const index = paths[role] = new Map(Object.entries(masks));
    for (const [key, mask] of Object.entries(masks)) {
      const short = key.slice(key.indexOf('/') + 1);
      if (!index.has(short)) index.set(short, mask);
      else if (String(index.get(short)) !== String(mask)) index.set(short, null);
    }
  }
  api.apply = function (imageData, role, toneId, path) {
    if (toneId === 'original' || !Object.hasOwn(paths, role) || typeof path !== 'string') return imageData;
    const {width, height, data} = imageData;
    const map = colors[role][toneId];
    const key = path.replace(/\\/g, '/').replace(/^(?:\.\.?\/)+/, '');
    const runs = paths[role].get(key);
    if (!map || !runs || width !== api.width || height !== api.height) return imageData;
    for (let k = 0; k < runs.length; k += 2) {
      const end = 4 * (runs[k] + runs[k + 1]);
      for (let p = 4 * runs[k]; p < end; p += 4) {
        if (data[p + 3] !== 255) continue;
        const target = map.get(data[p] << 16 | data[p + 1] << 8 | data[p + 2]);
        if (target === undefined) continue;
        data[p] = target >> 16;
        data[p + 1] = target >> 8 & 255;
        data[p + 2] = target & 255;
      }
    }
    return imageData;
  };
})();
