'use strict';
function thumbnail(button,item) {
  if (item.id === 'none') return;
  const {pack,frames} = actor.views[0];
  const f = frames[0];
  const weapon = f.weapons[item.id];
  const icon = document.createElement('canvas');
  icon.width = icon.height = 68;
  const g = icon.getContext('2d');
  if (weapon) {
    const {img,rect:[x,y,w,h]} = art.get(pack+'/'+weapon.image);
    g.drawImage(img,x,y,w,h,34-(w>>1),34-(h>>1),w,h);
  } else {
    g.beginPath();
    g.rect(0,12,68,44);
    g.clip();
    g.translate(-94,-108);
    for (const path of [f.body,f.sleeves[item.id].back,f.sleeves[item.id].front,f.hands]) {
      layer(g,pack+'/'+path,actor.id,'original');
    }
  }
  button.prepend(icon);
}
function choose(id) {
  actor = actors.find(a => a.id === id);
  clothes(thumbnail);
  rotate(0);
}
function rotate(step) {
  turn(step);
  el('view').value = names[actor.angle];
  hero.setAttribute('aria-label', actor.name+' · '+names[actor.angle]);
}
start(() => {
  el('left').onclick = () => rotate(-1);
  el('right').onclick = () => rotate(1);
  document.addEventListener('keydown',e => {
    if (e.altKey || e.metaKey || e.ctrlKey) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
      rotate(e.key === 'ArrowLeft' ? -1 : 1);
      e.preventDefault();
    }
  });
  options('actors',actors,actors[0].id,choose);
  choose(actors[0].id);
});
