"""Assemble the standalone M5-A preview from both UI candidates."""
from pathlib import Path
from shutil import copyfile

HERE = Path(__file__).resolve().parent
CHAR = HERE.parent / 'm5-character-create-ui'
ROOM = HERE.parent / 'm5-room-create-ui' / 'candidate'
TMP = HERE.parents[2] / 'tmp'
OUT = TMP / 'm5-lobby-join'


def read(path):
    return path.read_text(encoding='utf-8')


def adapt(source, replacements):
    # Fail rather than silently applying half a bridge after an upstream edit.
    for original, new in replacements:
        if source.count(original) != 1:
            raise ValueError(f'Expected one upstream anchor: {original!r}')
        source = source.replace(original, new)
    return source


def main():
    roster = adapt(read(CHAR / 'index.html'), [
        ('暮铃镇 · 角色选择', '暮铃镇 · 双人小队'),
        ('<link rel="stylesheet" href="style.css">', '''<link id="rosterStyle" rel="stylesheet" href="style.css">
<link id="roomsStyle" rel="stylesheet" href="styles.css" media="not all">
<link rel="stylesheet" href="join.css">'''),
        ('<main>', '<body>\n<main id="roster">'),
        (' / 剑士名册', ' / 双人小队'),
        ('本次预览 · 刷新后重置', '离线演示 · 刷新后重置'),
        ('<section class="folio">', '''<section class="folio" id="home">
      <h1>暮铃镇</h1>
      <p>从钟楼前庭出发，和队友一起前往山门。</p>
      <p id="selectionInfo" role="status"></p>
      <div class="homeActions">
        <button id="goRoster">选择或新建角色</button>
        <button class="primary" id="play" disabled>局域网合作</button>
      </div>
    </section>
    <section class="folio" id="bookPage" hidden>'''),
        ('<label class="test">', '<label class="test" hidden>'),
    ]).split('<script src="ui.js">')[0]
    room_body = read(ROOM / 'index.html').split('<body>')[1].split('<script src="room.js">')[0]
    room_body = adapt(room_body, [
        ('<main class="shell">', '<main id="rooms" class="shell" hidden>'),
        ('id="fail"', 'id="failConnection"'),
        ('<div id="notice"', '''<div class="identity"><img id="roomPortrait" alt=""><strong id="roomIdentity"></strong>
        <button id="changePlayer">更换角色</button></div>
    <div id="notice"'''),
        ('<details>', '<div class="exit"><button id="toHome">返回主菜单</button><details>'),
        ('</details>', '</details></div>'),
        ('刷新页面重置演示房间', '离开房间后可更换角色'),
    ])
    roster_js = adapt(read(CHAR / 'ui.js'), [
        ('current() ?? roster[0]);', "current() ?? roster[0] ?? {Name: '剑士预览', AppearancePresetId: 'base'});"),
        ('＋ 新建角色</button>', '＋ 新建角色</button><button id="rosterBack">主菜单</button>'),
        ('角色已选定，可供局域网大厅读取。', '角色已选定。进入房间后，先退出或关闭房间才能更换角色。'),
        ('${back}</div>`, c);', '${back}<button id="enterRooms" class="primary">局域网合作</button></div>`, c);'),
        ("$('back').focus();\n    notify();", "$('enterRooms').focus();\n    notify();"),
        ("if (event.isComposing) return;", "if ($('bookPage').hidden || event.isComposing) return;"),
        ('  list();\n})();', '''  window.addEventListener('roster-open', list);
  list();
})();'''),
    ])
    room_js = adapt(read(ROOM / 'app.js'), [
        ("  const me = mock('local-01', '晚风');\n  const selection = window.CharacterSelection ?? Object.freeze({ current: () => me });",
         '  const selection = window.CharacterSelection;'),
        ("querySelectorAll('section')", "querySelectorAll('#rooms section')"),
        ("querySelector('section:not([hidden])')", "querySelector('#rooms section:not([hidden])')"),
        ("$('fail')", "$('failConnection')"),
        ('    pending = retry = null;', '''    pending = retry = null;
    $('seats').replaceChildren();
    for (const id of ['lobbyTitle', 'lobbyMeta', 'passwordRoomLabel', 'waiting']) $(id).textContent = '';'''),
        ("$('notice').textContent = message;", "$('changePlayer').hidden = view !== 'room-list';\n    $('notice').textContent = message;"),
        ("    const selected = selection.current();\n    show('room-list', message || (selected ? `当前角色　${selected.Name} · 剑士` : '请先选择剑士角色'), focusId);",
         "    show('room-list', message || '选择一间房加入，或创建自己的双人小队。', focusId);"),
        ("      card.className = 'seat';", "      card.className = 'seat';\n      if (s?.playerId === local) card.dataset.character = s.CharacterId;"),
        ("if (e.key !== 'Escape'", "if ($('rooms').hidden || e.key !== 'Escape'"),
        ('  list();\n})();', '''  window.addEventListener('rooms-open', () => {
    if (currentId || !selection.current()) return;
    rooms.failNext = false;
    $('rooms').querySelector('details').open = false;
    list('', 'openCreate');
  });
})();'''),
    ])
    scripts = ''.join(f'<script src="{name}.js"></script>\n' for name in ('ui', 'room', 'app', 'join'))
    OUT.mkdir(exist_ok=True, parents=True)
    for asset in ('base.png', 'both.png', 'sleeve.png', 'sword.png', 'town.png'):
        copyfile(TMP / 'm5-character-create-ui' / asset, OUT / asset)
    for file in (CHAR / 'style.css', ROOM / 'styles.css', ROOM / 'room.js', HERE / 'join.js', HERE / 'join.css'):
        copyfile(file, OUT / file.name)
    (OUT / 'ui.js').write_text(roster_js, encoding='utf-8')
    (OUT / 'app.js').write_text(room_js, encoding='utf-8')
    (OUT / 'index.html').write_text(roster + room_body + scripts + '</body>\n</html>\n', encoding='utf-8')
    print(OUT / 'index.html')


if __name__ == '__main__':
    main()
