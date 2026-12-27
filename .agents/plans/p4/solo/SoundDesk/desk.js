'use strict';
const $ = id => document.getElementById(id);
const {groups, items} = window.catalog;
const lookup = key => items.find(item => item.id === key);
const groupItems = group => items.filter(item => item.group === group);
const take = (item, letter) => item.versions.find(v => v.id === letter);
const upper = letter => letter.toUpperCase();
const pad = n => String(Math.floor(n)).padStart(2, '0');
const clock = n => `${pad(n/60)}:${pad(n%60)}`;
const groupIcon = {music:'bell', action:'sword', steps:'run', ui:'book', town:'style'};
const picksKey = 'dusk.desk.picks.v1';
const notesKey = 'dusk.desk.notes.v1';
const picks = {};
const focusItem = {}, last = {};
let stored = true;
try {
  const data = JSON.parse(localStorage.getItem(picksKey) || '{}');
  for (const item of items) if (take(item, data?.[item.id])) picks[item.id] = data[item.id];
  $('note').value = localStorage.getItem(notesKey) || '';
} catch { stored = false; }

const music = $('music'), foley = $('foley');
let current = items[0];
let bg = {item: groupItems('music')[0], letter:'a'};
let fx = {};
const version = () => last[current.id] || picks[current.id] || 'a';
const isTown = () => current.group === 'town';
const isMusic = () => current.group === 'music';

function save() {
  try {
    localStorage.setItem(picksKey, JSON.stringify(picks));
    localStorage.setItem(notesKey, $('note').value);
    stored = true;
  } catch { stored = false; }
  status();
}

function status() {
  $('stored').textContent = stored ? '选择与备注会保存在此浏览器。复制或下载清单后发给龙。' : '浏览器无法保存，请在关闭前复制或下载清单。';
  $('progress').textContent = `${stored ? '已选' : '仅本次'} ${Object.keys(picks).length} / ${items.length}`;
}

function summary() {
  const lines = ['暮铃镇 · 视听选稿清单', `龙，我选了 ${Object.keys(picks).length} / ${items.length} 项，未列出的先保留。`];
  for (const [group, name] of Object.entries(groups)) {
    const selected = groupItems(group).filter(item => picks[item.id]);
    if (!selected.length) continue;
    lines.push('', `【${name}】`);
    for (const item of selected) {
      const choice = take(item, picks[item.id]);
      lines.push(`${item.title}：${upper(choice.id)} · ${choice.label}${choice.song ? `《${choice.song}》` : ''}`);
    }
  }
  if ($('note').value.trim()) lines.push('', '【备注】', $('note').value.trim());
  $('summary').value = lines.join('\n');
}

$('note').oninput = () => { save(); summary(); };
$('list').onclick = () => {
  $('feedback').textContent = '';
  summary();
  $('sheet').showModal();
};
$('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText($('summary').value);
    $('feedback').textContent = '已复制，可以粘贴给龙。';
  } catch {
    $('summary').focus();
    $('summary').select();
    $('feedback').textContent = '已全选，请按 Ctrl + C 复制。';
  }
};
$('export').onclick = () => {
  const blob = new Blob(['\ufeff', $('summary').value.replace(/\n/g, '\r\n')], {type:'text/plain;charset=utf-8'});
  const link = document.createElement('a');
  link.download = '暮铃镇-视听选稿清单.txt';
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10000);
};

function choose(letter) {
  if (picks[current.id] === letter) delete picks[current.id];
  else picks[current.id] = letter;
  save();
  markChoices();
}

function markChoices() {
  const mark = picks[current.id];
  $('chosen').textContent = mark ? `已选 ${upper(mark)} · ${take(current, mark).label}　再次点击可取消` : `尚未选择 · ${isTown() ? '看图' : '试听'}后，点心形标记喜欢的版本`;
  for (const btn of document.querySelectorAll('[data-pick]')) {
    const selected = btn.dataset.pick === mark;
    btn.setAttribute('aria-pressed', selected);
    btn.querySelector('span').textContent = selected ? '已选这版' : '选这版';
  }
  for (const btn of document.querySelectorAll('[data-item]')) {
    const choice = picks[btn.dataset.item];
    btn.querySelector('em').textContent = choice ? upper(choice) : '';
  }
  const selected = groupItems(current.group).filter(item => picks[item.id]);
  $('groupCount').textContent = `${selected.length} / ${groupItems(current.group).length}`;
}

function selectItem(item) {
  current = focusItem[item.group] = item;
  const group = item.group;
  const rows = groupItems(group);
  for (const btn of document.querySelectorAll('[data-group]')) btn.setAttribute('aria-pressed', btn.dataset.group === group);
  $('groupName').textContent = groups[group];
  $('tracks').innerHTML = rows.map((row, i) => `<button data-item="${row.id}" aria-pressed="${item===row}"><small>${pad(i+1)}</small>${row.title}<em></em></button>`).join('');
  $('banner').hidden = isTown();
  $('zoom').hidden = !isTown();
  document.querySelector('main').classList.toggle('town', isTown());
  $('title').textContent = item.title;
  $('index').textContent = `${groups[group]}　/　${pad(rows.indexOf(item)+1)}`;
  if (item.art) $('art').src = item.art;
  $('hint').textContent = isTown() ? '南门 · 点击画面放大' : isMusic() ? '同曲切换保留进度 · 循环播放' : '可与配乐叠加 · 再点重播';
  $('keys').textContent = `按 A / B / C ${isTown() ? '切图' : '切听'}　·　Esc 全停`;
  $('cards').innerHTML = item.versions.map(v => {
    const name = `${upper(v.id)} · ${v.label}`;
    const bars = v.wave?.map(level => `<i style="height:${Math.max(7, level)}%"></i>`).join('');
    return `<article class="${v.id}">
      <button data-play="${v.id}" aria-label="${isTown() ? '查看' : '播放'} ${name}">
        <span class="take"><b>${upper(v.id)}</b>${v.label}<small>${isTown() ? '' : isMusic() ? clock(v.duration) : `${v.duration.toFixed(v.duration < 1 ? 3 : 2)} 秒`}</small></span>
        ${v.song ? `<span class="song">${v.song}</span>` : ''}
        ${isTown() ? '' : `<span class="sound"><span class="disc"><i class="play"></i></span><span class="wave">${bars}</span></span>`}
      </button>
      <button data-pick="${v.id}" aria-label="标记 ${name}"><svg viewBox="0 0 20 18"><path d="M1 3H3V1H8V3H12V1H17V3H19V9H17V11H15V13H13V15H11V17H9V15H7V13H5V11H3V9H1Z"/></svg><span></span></button>
    </article>`;
  }).join('');
  if (isTown()) showImage(version());
  $('next').innerHTML = `${item === items.at(-1) ? '回到首项' : '下一项'} <span>→</span>`;
  markChoices();
  updatePlayer();
}

function showImage(letter) {
  last[current.id] = letter;
  const source = take(current, letter);
  $('preview').src = $('fullImage').src = source.src;
  $('preview').alt = $('fullImage').alt = `南门 · ${source.label}`;
  $('switch').innerHTML = current.versions.map(v => `<button data-view="${v.id}" aria-pressed="${v.id===letter}">${upper(v.id)} · ${v.label}</button>`).join('');
  updatePlayer();
}

$('zoom').onclick = () => $('lightbox').showModal();
$('next').onclick = () => selectItem(items[(items.indexOf(current)+1) % items.length]);
$('groups').innerHTML = Object.entries(groups).map(([group, label]) => `<button data-group="${group}"><span class="icon ${groupIcon[group]}"></span>${label}<small>${groupItems(group).length}</small></button>`).join('');
document.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  const d = button.dataset;
  if (d.group) selectItem(focusItem[d.group] || groupItems(d.group)[0]);
  if (d.item) selectItem(lookup(d.item));
  if (d.play) audition(d.play);
  if (d.view) showImage(d.view);
  if (d.pick) choose(d.pick);
});

function playback(media) {
  $('message').textContent = '';
  media.play().catch(error => {
    if (error.name !== 'AbortError') $('message').textContent = '播放失败，请完整解压选稿台后重试。';
    updatePlayer();
  });
}

function startMusic(item, letter, restart = false) {
  if (!item) return;
  const audio = take(item, letter);
  const keep = !restart && bg.item === item;
  const position = keep ? music.currentTime % audio.duration : 0;
  bg = {item, letter};
  last[item.id] = letter;
  if (music.getAttribute('src') !== audio.src) music.src = audio.src;
  // Setting currentTime before metadata sets the initial seek, including on file://.
  music.currentTime = position;
  playback(music);
  updatePlayer();
}

function audition(letter, restart = false) {
  if (isTown()) return showImage(letter);
  if (isMusic()) return startMusic(current, letter, restart);
  last[current.id] = letter;
  fx = {item: current, letter};
  const source = take(current, letter).src;
  if (foley.getAttribute('src') !== source) foley.src = source;
  foley.currentTime = 0;
  playback(foley);
  updatePlayer();
}

function pauseMusic() {
  if (!music.paused) music.pause();
  else if (!music.hasAttribute('src') && isMusic()) startMusic(current, version());
  else startMusic(bg.item, bg.letter);
}
function stopAll() {
  for (const media of [music, foley]) {
    media.pause();
    if (media.hasAttribute('src')) media.currentTime = 0;
  }
  updatePlayer();
}

function paint(input) {
  input.style.setProperty('--percent', `${input.valueAsNumber / Number(input.max) * 100}%`);
}
function updatePlayer() {
  const loaded = music.hasAttribute('src');
  const score = !loaded && isMusic() ? {item:current, letter:version()} : bg;
  const track = score.item && take(score.item, score.letter);
  $('pause').firstElementChild.className = music.paused ? 'play' : 'pause';
  $('pause').ariaLabel = $('pause').title = music.paused ? '播放配乐' : '暂停配乐';
  $('pause').disabled = !track;
  $('replay').disabled = isTown() && !track;
  $('now').textContent = track ? `${score.item.title} · ${upper(score.letter)} ${track.label}` : '配乐';
  $('time').textContent = track ? `${clock(music.currentTime)} / ${clock(track.duration)}` : '';
  $('seek').disabled = !loaded;
  $('seek').max = track?.duration || 1;
  $('seek').value = music.currentTime;
  paint($('seek'));
  const active = isMusic() ? bg : fx;
  const media = isMusic() ? music : foley;
  for (const btn of document.querySelectorAll('[data-play]')) {
    const here = isTown() ? version() === btn.dataset.play : active.item === current && active.letter === btn.dataset.play && media.hasAttribute('src');
    btn.setAttribute('aria-pressed', here);
    btn.classList.toggle('live', !isTown() && here && !media.paused);
  }
}

for (const media of [music, foley]) {
  const control = $(media.id + 'Volume');
  control.oninput = () => {
    media.volume = control.valueAsNumber / 100;
    control.nextElementSibling.value = control.value + '%';
    paint(control);
  };
  control.oninput();
  for (const name of ['play','pause','ended','timeupdate','loadedmetadata']) media.addEventListener(name, updatePlayer);
}
$('seek').oninput = () => { music.currentTime = $('seek').valueAsNumber; paint($('seek')); };
$('pause').onclick = pauseMusic;
$('replay').onclick = () => isTown() ? startMusic(bg.item, bg.letter, true) : audition(version(), true);
$('stop').onclick = stopAll;
document.addEventListener('keydown', event => {
  if (event.ctrlKey || event.altKey || event.metaKey || event.isComposing || event.repeat || $('sheet').open) return;
  const key = event.key.toLowerCase();
  if (['a','b','c'].includes(key)) audition(key);
  if (key === 'escape' && !$('lightbox').open) stopAll();
});
status();
selectItem(current);
