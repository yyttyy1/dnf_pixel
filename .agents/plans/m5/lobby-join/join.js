'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const current = window.CharacterSelection.current;
  const names = {base:'原装', sleeve:'霜蓝阔袖', sword:'嵌金宽剑', both:'阔袖与宽剑'};
  const visible = id => !$(id).hidden;
  const roomList = () => visible('rooms') && !!$('rooms').querySelector('[data-view="room-list"]:not([hidden])');
  const rosterList = () => visible('roster') && visible('bookPage') && $('view').dataset.screen === 'list';
  function route(id) {
    const room = id === 'rooms';
    $('rooms').hidden = !room;
    $('roster').hidden = room;
    $('roomsStyle').media = room ? 'all' : 'not all';
    $('rosterStyle').media = room ? 'not all' : 'all';
    $('bookPage').hidden = id !== 'book';
    $('home').hidden = id !== 'home';
    document.querySelector('.test').hidden = id !== 'book';
    $('fail').checked = false;
    window.scrollTo(0, 0);
  }
  // The snapshot is authoritative; events synchronise the labels, never create characters.
  function sync(character) {
    $('play').disabled = !character;
    $('selectionInfo').textContent = character ? `已选择　${character.Name} · 剑士` : '请先选择一名剑士。';
    $('roomIdentity').textContent = character ? `${character.Name}　·　剑士　/　${names[character.AppearancePresetId]}` : '';
    if (character) $('roomPortrait').src = `${character.AppearancePresetId}.png`;
    else $('roomPortrait').removeAttribute('src');
  }
  function home() {
    route('home');
    const character = current();
    sync(character);
    $('hero').src = `${character?.AppearancePresetId ?? 'base'}.png`;
    $('hero').alt = character ? '剑士 · ' + names[character.AppearancePresetId] : '剑士预览';
    $('heroName').textContent = character?.Name ?? '初到暮铃镇';
    $('heroLook').textContent = character ? `Lv.1　剑士　/　${names[character.AppearancePresetId]}` : '剑士 · 外观预览';
    $(character ? 'play' : 'goRoster').focus({preventScroll:true});
  }
  function book() {
    route('book');
    window.dispatchEvent(new Event('roster-open'));
  }
  function rooms() {
    const character = current();
    if (!character) return book();
    sync(character);
    route('rooms');
    window.dispatchEvent(new Event('rooms-open'));
  }
  window.addEventListener('character-selected', event => sync(event.detail));
  $('goRoster').onclick = book;
  $('play').onclick = rooms;
  $('bookPage').addEventListener('click', event => {
    if (event.target.id === 'enterRooms') rooms();
    if (event.target.id === 'rosterBack') home();
  });
  $('changePlayer').onclick = () => { if (roomList()) book(); };
  $('toHome').onclick = () => { if (roomList()) home(); };
  // Only intercept Escape at the outer navigation boundary, before the inner view changes.
  document.addEventListener('keydown', event => {
    if (event.isComposing || !['Escape', 'Enter', ' '].includes(event.key)) return;
    if (event.repeat && event.key !== ' ') {
      event.preventDefault();
      event.stopPropagation();
    } else if (event.key === 'Escape' && (roomList() || rosterList())) {
      event.preventDefault();
      event.stopPropagation();
      home();
    }
  }, true);
  home();
})();
