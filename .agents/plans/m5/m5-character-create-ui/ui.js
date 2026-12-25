'use strict';
(() => {
  const looks = {base: '原装', sleeve: '霜蓝阔袖', sword: '嵌金宽剑', both: '阔袖与宽剑'};
  const $ = id => document.getElementById(id);
  const view = $('view');
  const demo = Object.freeze({ CharacterId: 'demo-01', Name: '秋霜', ClassId: 'swordsman', AppearancePresetId: 'base' });
  let roster = [demo], archive = [], draft = null, selected = null, target = null;
  const current = () => roster.find(c => c.CharacterId === selected) ?? null;
  window.CharacterSelection = Object.freeze({ current });
  const notify = () => window.dispatchEvent(new CustomEvent('character-selected', {detail: current()}));
  const preview = c => {
    $('hero').src = `${c.AppearancePresetId}.png`;
    $('hero').alt = '剑士 · ' + looks[c.AppearancePresetId];
    $('heroName').textContent = c.Name || '新剑士';
    $('heroLook').textContent = 'Lv.1　剑士　/　' + looks[c.AppearancePresetId];
  };
  const status = (text = '', error = false) => {
    $('status').textContent = text;
    $('status').className = error ? 'error' : '';
  };
  function screen(id, title, html, character) {
    $('title').textContent = title;
    view.dataset.screen = id;
    view.innerHTML = html;
    preview(character ?? demo);
    status();
    view.querySelector('[data-focus]')?.focus({preventScroll: true});
  }
  const back = '<button type="button" id="back">返回列表</button>';
  function list() {
    draft = target = null;
    const rows = roster.map(c => `<div class="row"><button data-select="${c.CharacterId}"
      class="${c === current() ? 'active' : ''}" aria-label="选择 ${c.Name}">
      <img src="${c.AppearancePresetId}.png" alt=""><span><strong>${c.Name}</strong>
      <small>Lv.1　剑士 · ${looks[c.AppearancePresetId]}</small></span></button>
      <button data-remove="${c.CharacterId}" class="danger" aria-label="删除 ${c.Name}">删除</button></div>`).join('');
    screen('list', '选择角色', `<div class="list">${rows || '<p>名册尚空，创建一名剑士吧。</p>'}</div>
      <div class="actions"><button class="primary" id="new">＋ 新建角色</button>
      ${archive.length ? '<button id="archive">已删除 (' + archive.length + ')</button>' : ''}</div>`, current() ?? roster[0]);
    const choices = view.querySelectorAll('[data-select]');
    for (const b of choices) {
      const c = roster.find(c => c.CharacterId === b.dataset.select);
      b.onfocus = b.onmouseenter = () => preview(c);
      b.onclick = () => select(c);
    }
    for (const b of view.querySelectorAll('[data-remove]')) {
      const c = roster.find(c => c.CharacterId === b.dataset.remove);
      b.onfocus = b.onmouseenter = () => preview(c);
      b.onclick = () => remove(c);
    }
    $('new').onclick = () => { draft = { Name: '', AppearancePresetId:'base' }; edit(); };
    if ($('archive')) $('archive').onclick = deleted;
    (view.querySelector('.active') ?? choices[0] ?? $('new')).focus({preventScroll:true});
  }
  const canonical = s => s.normalize('NFKC').toLowerCase();
  const nameUsed = name => roster.some(c => canonical(c.Name) === canonical(name));
  function validate(raw) {
    const name = raw.trim().normalize('NFC');
    if (!name) return '请先输入角色名。';
    if (/\p{C}/u.test(raw) || !/^[\p{L}\p{N}_·-]+$/u.test(name)) return '仅支持汉字、字母、数字、下划线、中点和短横线。';
    if ([...name].length > 12) return '角色名最多 12 个字。';
    if (nameUsed(name)) return '角色名已存在，请换一个。';
    return '';
  }
  function edit() {
    screen('edit','新建角色', `<form id="creator" novalidate>
      <div class="line"><span>职业</span><strong>剑士 · Lv.1</strong></div>
      <fieldset><legend>外观预设</legend><div class="choices">${Object.entries(looks).map(([id,name]) =>
      `<label class="look"><input type="radio" name="look" value="${id}" ${draft.AppearancePresetId===id?'checked':''}>${name}</label>`).join('')}</div></fieldset>
      <label>角色名　<small>1–12 个字</small><input id="name" type="text" data-focus autocomplete="off" placeholder="请输入角色名" aria-describedby="status"></label>
      <small>从暮铃镇启程。外观只改变装束，不影响属性。</small>
      <div class="actions"><button type="button" id="back">取消</button><button type="submit" class="primary">下一步</button></div></form>`, draft);
    const name = $('name');
    name.value = draft.Name;
    $('back').onclick = list;
    name.oninput = () => {
      draft.Name = name.value;
      status(); name.removeAttribute('aria-invalid');
      $('heroName').textContent = [...name.value.trim()].slice(0,12).join('') || '新剑士';
    };
    for (const look of view.querySelectorAll('input[name=look]')) look.onchange = () => {
      draft.AppearancePresetId = look.value;
      preview({...draft, Name: $('heroName').textContent});
    };
    $('creator').onsubmit = event => {
      event.preventDefault();
      const error = validate(name.value);
      if (error) {status(error, true); name.setAttribute('aria-invalid','true'); name.focus(); return;}
      draft.Name = name.value.trim().normalize('NFC');
      review();
    };
  }
  function summary(c) {
    return `<div class="line"><span>角色名</span><strong>${c.Name}</strong></div>
      <div class="line"><span>职业</span><strong>剑士 · Lv.1</strong></div>
      <div class="line"><span>外观</span><strong>${looks[c.AppearancePresetId]}</strong></div>`;
  }
  // Simulate an atomic swap. No filesystem, localStorage, input or settings access.
  function commit(next, trash, button) {
    if ($('fail').checked) {
      button.textContent = '重试';
      status('写入失败，原角色与备份已保留。关闭模拟写入失败后可重试。', true);
      return false;
    }
    roster = next; archive = trash;
    return true;
  }
  function review() {
    screen('review','确认创建',summary(draft) + `<p>新角色会加入本次名册，不会覆盖其他角色。</p>
      <div class="actions"><button id="back">返回修改</button><button class="primary" data-focus id="create">确认创建</button></div>`, draft);
    $('back').onclick = edit;
    $('create').onclick = () => {
      const c = Object.freeze({ CharacterId:crypto.randomUUID(), Name:draft.Name, ClassId:'swordsman', AppearancePresetId:draft.AppearancePresetId });
      if (commit([...roster,c],archive,$('create'))) { draft = null; select(c); status('新角色已加入名册。'); }
    };
  }
  function select(c) {
    selected = c.CharacterId;
    screen('selected','已选择角色',summary(c) + `<p>角色已选定，可供局域网大厅读取。</p><div class="actions">${back}</div>`, c);
    $('back').onclick = list;
    $('back').focus();
    notify();
  }
  function remove(c) {
    target = c;
    screen('delete','确认删除',summary(c) + `<p>将角色移至「已删除」？本次预览结束前可在名册中恢复。</p>
      <div class="actions"><button id="back" data-focus>取消</button><button class="danger" id="delete">确认删除</button></div>`, c);
    $('back').onclick = list;
    $('delete').onclick = () => {
      if (!commit(roster.filter(row => row !== target),[target,...archive],$('delete'))) return;
      if (selected === c.CharacterId) {selected = null; notify();}
      list(); status(`${c.Name} 已移至「已删除」。`);
    };
  }
  function deleted() {
    screen('archive','已删除的角色', `<div class="list">${archive.map((c,i) =>
      `<div class="row"><button data-restore="${i}">恢复 ${c.Name} · ${looks[c.AppearancePresetId]}</button></div>`).join('')}</div>
      <div class="actions">${back}</div>`,archive[0]);
    $('back').onclick = list;
    $('back').focus();
    for (const b of view.querySelectorAll('[data-restore]')) {
      const c = archive[Number(b.dataset.restore)];
      b.onfocus = b.onmouseenter = () => preview(c);
      b.onclick = () => {
        if (nameUsed(c.Name)) return status('名册已有同名角色，备份仍保留。',true);
        if (commit([...roster,c],archive.filter(row => row !== c),b)) { list(); status(`${c.Name} 已恢复。`); }
      };
    }
  }
  document.addEventListener('keydown', event => {
    if (event.isComposing) return;
    if (event.repeat && ['Enter','Escape',' '].includes(event.key)) event.preventDefault();
    else if (event.key === 'Escape') $('back')?.click();
  });
  list();
})();
