"""Build the portable listening desk from the original PCM renders and reviewed screenshots."""
import argparse
import json
import shutil
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
TMP = ROOT / '.agents/tmp'
DEST = ROOT / 'Builds/暮铃镇-视听选稿台'
TITLES = {
    'town': '垂花街 檐铃初上 晚钟与炊烟', 'quay': '渡船不等人 绳桥缓渡 系缆等风',
    'field1': '风捎来小旗 过岭 踏碎朝霞', 'field2': '三镐两锤 铜脉 铁脉深处',
    'field3': '蓝鳍 裂海生光 白浪翻刃', 'field4': '恰逢整点 两钟隔庭 双钟追刻',
    'boss': '先手 扣关 破阵一击', 'finale': '缺失的一刻 仍有姓名 逆转归零',
    'echo': '井边风 七步留声 重燃旧火', 'mist': '水面星尘 雾下青灯 一灯渡夜',
    'festival': '铜匠开摊 满街灯花 火树开市', 'home': '你留了灯 灯还亮着 晚钟为谁响',
}
GROUPS = {
    'music': ('场景配乐', '晴空铃旅 竹影听潮 赤铁余音', [
        ('town', '暮铃镇', 'lit'), ('quay', '候钟埠', 'east'), ('field1', '山道', 'path'),
        ('field2', '矿井', 'ore'), ('field3', '潮汐裂隙', 'tide'), ('field4', '双钟院', 'dial'),
        ('boss', '章节首领', 'gate'), ('finale', '抹平者', 'blank'), ('echo', '回响', 'dusk'),
        ('mist', '雾渡夜航', 'ferry'), ('festival', '百工灯会', 'chorus'), ('home', '尾声返乡', 'dawn')]),
    'action': ('战斗音效', '银刃街机 木鼓铜锣 重甲战团', [
        ('swing', '普攻挥击', 'keeper'), ('hit', '击中', 'gate'), ('hurt', '受击', 'hammer'),
        ('combo', '连击', 'tide'), ('enemy', '击败敌人', 'ore'), ('death', '玩家死亡', 'dusk'),
        ('clear', '通关', 'dawn')]),
    'steps': ('脚步声', '轻皮靴 软底旅靴 轻甲战靴', [
        ('walk', '步行', 'watch'), ('run', '跑步', 'pump'), ('wood', '木路', 'bridge'), ('dirt', '土路', 'path')]),
    'ui': ('界面音效', '釉铃 纸印 铁扣', [
        ('hover', '悬停', 'south'), ('confirm', '确认', 'lit'), ('cancel', '取消', 'watch'),
        ('error', '操作失败', 'blank'), ('open', '打开面板', 'star'), ('tab', '切换页签', 'clock'),
        ('buy', '购买', 'pear'), ('equip', '装备', 'hammer'), ('quest', '任务', 'roll'),
        ('mail', '邮件', 'shift'), ('save', '保存', 'dawn')]),
    'town': ('城镇界面', '铜铃青釉 纸墨游记 绯红战徽', [('south', '南门', None)]),
}


def inspect_audio(source):
    # The card represents energy over time within this take, not a gain adjustment.
    with wave.open(str(source)) as audio:
        if audio.getsampwidth() != 2 or audio.getnchannels() not in (1, 2):
            raise ValueError(f'须为 16 位单声道或立体声 WAV：{source}')
        frames, channels = audio.getnframes(), audio.getnchannels()
        samples = memoryview(audio.readframes(frames)).cast('h')
        if len(samples) != frames * channels or not frames:
            raise ValueError(f'音频数据不完整：{source}')
        values = []
        for i in range(60):
            start, stop = frames * i // 60, frames * (i + 1) // 60
            chunk = samples[start*channels:stop*channels:max(1, (stop-start)//400)*channels]
            values.append((sum(x*x for x in chunk) / len(chunk)) ** .5)
        peak = max(values) or 1
        return {'duration': round(frames / audio.getframerate(), 6), 'wave': [round(v/peak*100) for v in values]}


def build(output, town, draft):
    items, groups, files, missing = [], {}, {}, []
    for group, (name, labels, rows) in GROUPS.items():
        if group == 'town' and not town:
            continue
        for key, title, art in rows:
            versions = []
            for letter, label in zip('abc', labels.split(), strict=True):
                if group == 'town':
                    source = town / f'{letter.upper()}-{label}.png'
                    src = f'assets/south-{letter}.png'
                else:
                    folder = TMP / (f'p4-score{letter}' if group == 'music' else f'p4-foley{group}/{letter}')
                    source = folder / f'{key}.wav'
                    src = f'audio/{group}/{letter}/{key}.wav'
                if not source.is_file() or not source.stat().st_size:
                    missing.append(str(source))
                    continue
                files[src] = source
                versions.append({'id': letter, 'label': label, 'src': src})
            if len(versions) != 3:
                continue
            item = {'id': key, 'title': title, 'group': group, 'versions': versions}
            if art:
                item['art'] = f'assets/{art}.png'
                files[item['art']] = ROOT / f'Assets/Resources/P4/story/{art}.png'
                for i, version in enumerate(versions):
                    version.update(inspect_audio(files[version['src']]))
                    if group == 'music':
                        version['song'] = TITLES[key].split()[i]
            groups[group] = name
            items.append(item)
    if missing and not draft:
        raise SystemExit('尚未齐套，没有发布：\n' + '\n'.join(missing))
    if not items:
        raise SystemExit('尚无完整三版。')
    files['assets/enamel.png'] = HERE.parent / 'TownEnamel/TownGlyphs-8x.png'
    for page in ('index.html', 'desk.css', 'desk.js'):
        files[page] = HERE / page
    for relative, source in files.items():
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    data = json.dumps({'groups': groups, 'items': items}, ensure_ascii=False, separators=(',', ':'))
    (output / 'assets/catalog.js').write_text(f'window.catalog = {data};\n', encoding='utf-8')
    print(output / 'index.html', f'：{len(items)} 项 / {sum(len(i["versions"]) for i in items if i["group"] != "town")} 段音频')


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--town', type=Path, help='已验收的城镇三版截图目录')
    args.add_argument('--draft', action='store_true', help='仅在临时目录预览齐套的条目')
    options = args.parse_args()
    build(TMP / 'p4-sounddesk/preview' if options.draft else DEST, options.town, options.draft)
