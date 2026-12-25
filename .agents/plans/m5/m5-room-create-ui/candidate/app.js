(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const local = 'local';
  const mock = (CharacterId, Name) => Object.freeze({ CharacterId, Name, ClassId: 'swordsman', AppearancePresetId: 'base' });
  const me = mock('local-01', '晚风');
  const selection = window.CharacterSelection ?? Object.freeze({ current: () => me });
  const other = mock('guest-01', '松月');
  const rooms = new RoomFixture();
  rooms.create('remote-a', mock('a', '黎川'), { name: '暮铃镇小队' });
  rooms.create('remote-b', mock('b', '青禾'), { name: '暮铃镇小队', password: '1234' });
  const full = rooms.create('remote-c', mock('c', '晚钟'), { name: '山门夜行' });
  rooms.join(full.id, 'remote-d', other);

  let currentId = null, pending = null, retry = null;
  function show(view, message, focusId) {
    document.querySelectorAll('section').forEach(el => { el.hidden = el.dataset.view !== view; });
    $('notice').textContent = message;
    const target = $(focusId);
    if (target) target.focus();
  }
  function attempt(run, onRetry) {
    try { run(); } catch (err) {
      if (!(err instanceof RoomFailure)) throw err;
      retry = onRetry;
      $('errorMessage').textContent = err.message;
      $('reason').textContent = onRetry ? '可以返回上一步重新操作。' : '返回列表后可重新选择房间。';
      $('errorRetry').hidden = !retry;
      show('error', `提示 · ${err.code}`, retry ? 'errorRetry' : 'errorBack');
    }
  }
  function element(tag, text) {
    const el = document.createElement(tag);
    el.textContent = text;
    return el;
  }
  function list(message, focusId) {
    pending = retry = null;
    $('createForm').reset();
    $('passwordForm').reset();
    const all = rooms.list();
    $('roomList').replaceChildren();
    $('count').textContent = ` / ${all.length} 间`;
    for (const r of all) {
      const card = document.createElement('article');
      card.setAttribute('role', 'listitem');
      const title = document.createElement('div');
      title.append(element('h3', r.name), element('small', `${r.id}　${r.locked ? '需密码' : '公开'}`));
      const full = r.seats.length === r.maxPlayers;
      const button = element('button', full ? '已满员' : '加入房间');
      button.dataset.join = r.id;
      button.setAttribute('aria-label', `${button.textContent} ${r.id}`);
      button.disabled = full;
      button.onclick = () => {
        pending = r;
        if (r.locked) passwordPage();
        else join();
      };
      card.append(title, element('span', '第一章 · 01'), element('span', `${r.seats.length} / 2 人`), button);
      $('roomList').append(card);
    }
    if (!all.length) $('roomList').append(element('p', '暂无房间，试试创建房间。'));
    const selected = selection.current();
    show('room-list', message || (selected ? `当前角色　${selected.Name} · 剑士` : '请先选择剑士角色'), focusId);
  }
  function form(reset) {
    const editing = Boolean(currentId);
    if (reset) {
      $('createForm').reset();
      if (editing) $('roomName').value = rooms.read(currentId).name;
    }
    $('formTitle').textContent = editing ? '房间设置' : '创建房间';
    $('submitCreate').textContent = editing ? '确认修改' : '确认创建';
    $('editHint').hidden = !editing;
    show('create-form', '第一章 · 01 为演示入口。房间仅在当前页面有效。', 'roomName');
  }
  $('openCreate').onclick = $('edit').onclick = () => form(true);
  $('cancelCreate').onclick = () => {
    $('createForm').reset();
    if (currentId) lobby('已取消修改', 'edit');
    else list('已取消创建', 'openCreate');
  };
  $('createForm').onsubmit = event => {
    event.preventDefault();
    attempt(() => {
      const fields = { name: $('roomName').value };
      if (currentId) {
        if ($('roomPassword').value || $('unlock').checked) fields.password = $('unlock').checked ? '' : $('roomPassword').value;
        rooms.edit(currentId, local, fields);
        lobby('房间设置已更新，请重新准备', 'toggleReady');
      } else {
        fields.password = $('roomPassword').value;
        currentId = rooms.create(local, selection.current(), fields).id;
        lobby('房间已创建', 'toggleReady');
      }
      $('createForm').reset();
    }, () => form(false));
  };
  $('refreshRooms').onclick = () => list('房间列表已刷新', 'refreshRooms');
  $('stale').onclick = () => attempt(() => rooms.join('closed', local, selection.current()));
  $('fail').onclick = () => {
    rooms.failNext = true;
    $('notice').textContent = '下一次有效的创建或加入将模拟连接失败。';
  };
  function passwordPage() {
    $('passwordForm').reset();
    $('passwordRoomLabel').textContent = `${pending.name} · ${pending.id}`;
    show('join-password', '演示房间密码：1234', 'joinPassword');
  }
  function join() {
    attempt(() => {
      currentId = rooms.join(pending.id, local, selection.current(), $('joinPassword').value).id;
      $('passwordForm').reset();
      pending = null;
      lobby('已加入房间', 'toggleReady');
    }, pending.locked ? passwordPage : () => list('请重新加入房间', 'refreshRooms'));
  }
  $('cancelPassword').onclick = () => list('已取消加入', 'refreshRooms');
  $('passwordForm').onsubmit = event => { event.preventDefault(); join(); };

  function lobby(message, focusId) {
    const r = rooms.read(currentId);
    const host = r.hostId === local;
    const peer = r.seats.find(s => s.playerId !== local);
    const ready = r.seats.find(s => s.playerId === local).ready;
    $('lobbyTitle').textContent = r.name;
    $('lobbyMeta').textContent = `${r.id}　第一章 · 01　${r.locked ? '需密码' : '公开'}　${r.seats.length}/2 人`;
    $('leaveRoom').textContent = host ? '关闭房间' : '退出房间';
    $('edit').hidden = $('startRoom').hidden = !host;
    $('toggleReady').textContent = ready ? '取消准备' : '准备';
    $('startRoom').disabled = !peer?.ready || !ready;
    $('waiting').textContent = !peer ? '等待另一名玩家加入' : !ready || !peer.ready ? '双方准备后才能开始' : host ? '全员就绪，请确认开始' : '等待房主开始';
    $('seats').replaceChildren();
    for (let i = 0; i < r.maxPlayers; i++) {
      const s = r.seats[i];
      const card = document.createElement('div');
      card.className = 'seat';
      card.append(element('small', `${i === 0 ? '房主' : '队员'}${s?.playerId === local ? ' · 你' : ''}`));
      if (s) card.append(element('h3', `${s.Name} · 剑士`), element(s.ready ? 'strong' : 'span', s.ready ? '已准备' : '未准备'));
      else card.append(element('span', '空闲席位'));
      $('seats').append(card);
    }
    $('peer').textContent = !host ? '房主关闭房间' : peer ? '队友离开' : '队友加入';
    $('peerReady').hidden = !peer;
    $('peerReady').textContent = peer?.ready ? '队友取消准备' : '队友准备';
    show('lobby', message, focusId);
  }
  $('peer').onclick = () => attempt(() => {
    const r = rooms.read(currentId);
    if (r.hostId !== local) {
      const closed = rooms.leave(currentId, r.hostId);
      currentId = null;
      throw new RoomFailure(closed.code, closed.message);
    }
    if (r.seats.length === 2) {
      rooms.leave(currentId, 'peer');
      lobby('队友已离开，准备已取消', 'peer');
    } else {
      rooms.inviteDemoPeer(currentId, local, other);
      lobby('队友已加入', 'peerReady');
    }
  });
  function toggle(isMe) {
    attempt(() => {
      const seat = rooms.read(currentId).seats.find(s => (s.playerId === local) === isMe);
      rooms.ready(currentId, seat.playerId, !seat.ready);
      lobby(`${isMe ? '' : '队友'}${seat.ready ? '已取消准备' : '已准备'}`, isMe ? 'toggleReady' : 'peerReady');
    });
  }
  $('toggleReady').onclick = () => toggle(true);
  $('peerReady').onclick = () => toggle(false);
  $('startRoom').onclick = () => attempt(() => {
    rooms.start(currentId, local);
    show('started', '模拟开始', 'startedBack');
  }, () => lobby('请确认准备状态', 'toggleReady'));
  function leave() {
    let message = '';
    if (currentId) {
      const result = rooms.leave(currentId, local);
      currentId = null;
      message = result.closed ? '房间已关闭' : '已退出房间';
    }
    list(message, 'refreshRooms');
  }
  $('leaveRoom').onclick = $('errorBack').onclick = $('startedBack').onclick = leave;
  $('errorRetry').onclick = () => retry?.();
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape' || e.repeat || e.isComposing) return;
    const view = document.querySelector('section:not([hidden])').dataset.view;
    if (view === 'create-form') $('cancelCreate').click();
    else if (view === 'join-password') $('cancelPassword').click();
    else if (view === 'error' && retry) retry();
    else if (view !== 'room-list') leave();
  });
  list();
})();
