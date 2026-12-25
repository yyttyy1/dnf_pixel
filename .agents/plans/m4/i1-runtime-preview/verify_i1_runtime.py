from __future__ import annotations
import csv, hashlib, json, zipfile
from pathlib import Path
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[4]
TMP = ROOT / '.agents/tmp/m4-i1-runtime-preview'
PLAN = ROOT / '.agents/plans/m4/i1-runtime-preview'
ART = ROOT / '.agents/art/production-v1/I1/rework-v02'
ZIP = ROOT / '.agents/backups/m4-play-20261225-201534/M4-play-20261225-201534-win64.zip'

EXPECTED = {
    'weapon': ['worn_sword', 'watchman_blade', 'tempered_blade', 'gatebreaker_edge'],
    'top': ['scout_jacket', 'ashguard_mail'],
}

def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def alpha_stats(path: Path):
    im = Image.open(path).convert('RGBA')
    a = im.getchannel('A')
    bbox = a.getbbox()
    vals = set(a.getdata())
    return {'size': list(im.size), 'alpha_values': sorted(vals), 'bbox': list(bbox) if bbox else None, 'opaque_pixels': sum(1 for v in a.getdata() if v == 255)}

def read_manifest(kind: str):
    path = ART / ('blades' if kind == 'weapon' else 'tops') / 'manifest.csv'
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    return rows

checks = []
items = []
for kind in ('weapon', 'top'):
    rows = read_manifest(kind)
    by_id = {r['Id']: r for r in rows}
    if set(by_id) != set(EXPECTED[kind]):
        raise SystemExit(f'{kind} IDs mismatch: {sorted(by_id)}')
    for item_id in EXPECTED[kind]:
        row = by_id[item_id]
        src_dir = ART / ('blades' if kind == 'weapon' else 'tops')
        src = src_dir / row['File']
        dst = TMP / ('assets/weapons' if kind == 'weapon' else 'assets/tops') / f'{item_id}.png'
        if not src.is_file() or not dst.is_file():
            raise SystemExit(f'missing {kind} asset: {item_id}')
        st = alpha_stats(src)
        dst_st = alpha_stats(dst)
        if st['size'] != [24, 24] or dst_st != st:
            raise SystemExit(f'asset invariant failed: {item_id}: {st} / {dst_st}')
        if st['alpha_values'] != [0, 255] or not st['bbox'] or min(st['bbox'][0:2]) < 1 or st['bbox'][2] > 23 or st['bbox'][3] > 23:
            raise SystemExit(f'transparency/margin failed: {item_id}: {st}')
        if sha(src) != row['SHA256']:
            raise SystemExit(f'source hash mismatch: {item_id}')
        held = TMP / 'assets/held' / f'{item_id}.png' if kind == 'weapon' else None
        held_stats = None
        if held:
            held_stats = alpha_stats(held)
            if held_stats['size'] != [256, 192]:
                raise SystemExit(f'held size failed: {item_id}: {held_stats}')
        items.append({
            'id': item_id, 'name': row['Name'], 'kind': kind, 'slot': row['Slot'], 'rarity': row['Rarity'],
            'icon': f'assets/{"weapons" if kind == "weapon" else "tops"}/{item_id}.png',
            'held': f'assets/held/{item_id}.png' if held else None,
            'icon_sha256': sha(src), 'icon_stats': st, 'held_stats': held_stats,
        })
        checks.append(f'{kind}:{item_id}: 24x24 RGBA, alpha 0/255, margin >= 1, manifest hash OK')

with zipfile.ZipFile(ZIP) as z:
    names = z.namelist()
    baseline = {'zip': str(ZIP.relative_to(ROOT)).replace('\\', '/'), 'sha256': sha(ZIP), 'entries': len(names), 'has_campaign': 'Player/Campaign.exe' in names}
if baseline['entries'] != 127 or not baseline['has_campaign']:
    raise SystemExit(f'baseline package invariant failed: {baseline}')

# A read-only, independent runtime model: equipment selection is serialized by Item.Id only.
model = {
    'schema': 'i1-runtime-preview/v01',
    'baseline': baseline,
    'items': items,
    'selection': {'weapon': 'worn_sword', 'top': 'scout_jacket'},
    'limits': [
        '私有预览只验证 Item.Id、图标、四武器静态手持合成与上衣图标选择。',
        'weapon held 图来自 I1 v02 的单姿合成；未扩到走跑/横斩全动作。',
        'top 只显示 24² 图标，未接角色身体分层。',
        '未改正式工程、配置、存档、数值或时钟；M4 ZIP 只读。',
    ],
}
(TMP / 'runtime-model.json').write_text(json.dumps(model, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
(TMP / 'verification.json').write_text(json.dumps({'checks': checks, 'baseline': baseline, 'item_count': len(items)}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'ok': True, 'checks': len(checks), 'baseline_entries': baseline['entries'], 'zip_sha256': baseline['sha256']}, ensure_ascii=False))

