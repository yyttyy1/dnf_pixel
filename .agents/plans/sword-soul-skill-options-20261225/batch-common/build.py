"""Build only the private A batch. All timings and distances are laboratory fixtures."""
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CHECK = ROOT.parent / 'sword-soul-skill-rules' / 'verify_rule_candidate.py'
NAMES = {'triple_slash': '三段刃', 'air_combo': '空之连刃', 'cross_cut': '十字斩',
         'ground_wave': '地裂波动剑'}


def hit(at, x, y, w, h, stop, shape='rect'):
    return dict(type='hitbox', at=at, shape=shape, offsetX=x, offsetY=y,
                sizeW=w, sizeH=h, damage=0, hitstopMs=stop)


def cue(at, kind, ref):
    return dict(type=kind, at=at, ref=ref)


# 段名、试播毫秒、事件；起手门槛在数据中独立保存，条件结果不硬写成必定命中的时间事件。
SPEC = {
    'uppercut': ('地面按下', '近身挑高；抗浮空目标仅受接触，不抬升。', [
        ('dip', 100), ('lift', 160, hit(.4, 26, -44, 52, 76, 36)), ('recover', 140)]),
    'triple_slash': ('地面按下，后续两段分别追按', '限位后仍挥击；漏按进入收招。', [
        ('step1', 180, cue(.17,'lunge','forward_38'), hit(.58,36,-27,64,40,17)),
        ('step2', 160, cue(.12,'lunge','forward_34'), hit(.58,35,-29,60,44,17)),
        ('step3', 210, cue(.15,'lunge','forward_40'), hit(.55,40,-30,76,46,38)), ('brake', 160)]),
    'silver_airdrop': ('已在空中再按', '俯冲触地才发冲击；提前中断不生成落地波。', [
        ('tuck', 60), ('drop', 240, cue(.96,'vfx','impact_ring'), hit(.96,0,-8,106,106,35,'circle')),
        ('land', 180)]),
    'block': ('地面按住', '仅 hold 段挡正面；松开或受背击失效，无精挡、无回蓝。', [
        ('raise', 60), ('hold', 340, cue(0,'sfx','steel_ready')), ('lower', 120)]),
    'air_combo': ('已在空中追按普攻', '落地或中断清除后续空斩资格；二击需再次输入。', [
        ('reach', 60), ('slash1', 100, hit(.45, 27,-27,54,42,15)),
        ('slash2', 120, hit(.52,32,-32,64,48,20)), ('land', 140)]),
    'backstep_slash': ('后跳中向前反切', '向后限位，不转身或追踪；后跳动作另需输入适配。', [
        ('recoil', 120, cue(.1,'lunge','back_30')), ('counter', 110, hit(.42,38,-24,76,36,21)),
        ('land', 130)]),
    'thrust': ('前冲中追按', '首刺与复刺分开去重；窄线不自动纠偏。', [
        ('align', 90), ('pierce', 210, hit(.22,42,-28,78,14,12), hit(.78,50,-28,94,14,19)),
        ('withdraw', 130)]),
    'ghost_slash': ('地面按下', '短蓄力仅为动作前摇；中断不释放暗弧，不保证破招。', [
        ('gather', 210), ('release', 160, cue(.27,'vfx','dusk_crescent'), hit(.39,43,-30,86,54,48)),
        ('recover', 200)]),
    'moon_slash': ('地面起手，追按上弧', '先横切再向上；首段未追按则直接收招。', [
        ('draw', 80), ('side', 120, hit(.4,37,-23,70,32,19)),
        ('arc', 160, cue(.28,'vfx','silver_arc'), hit(.51,29,-47,58,74,32)), ('settle', 170)]),
    'wave_grab': ('地面近身按下', '试探命中且允许抓取才进旋转；空挥或免疫直接收招。', [
        ('reach', 110), ('check', 90, hit(.49,22,-29,42,44,16)), ('rotate', 260), ('recover', 150)]),
    'ground_wave': ('地面朝向施放', '离手后沿地前行，遇墙销毁，单目标仅命中一次；无本体命中框。', [
        ('cast', 150), ('launch', 80, cue(.35,'projectile','wave_runner')), ('recover', 180)]),
    'crash_strike': ('地面按下起跳', '朝前跃起后下砸，确认着地再发冲击；不可击退只记命中。', [
        ('leap', 170, cue(.2,'lunge','forward_44')), ('descend', 120),
        ('impact', 110, cue(.12,'vfx','stone_dust'), hit(.12,12,-9,116,116,46,'circle')), ('brace', 200)]),
    'kazan_field': ('地面定点施放', '单个领域；进入附状态，退出、替换、超时、重试均清除，不叠层。', [
        ('plant', 160), ('mark', 120, cue(.4,'vfx','field_boundary')), ('release', 160)]),
    'cross_cut': ('地面按下', '水平切接竖切；交点闪光不生成第三次命中。', [
        ('prepare', 100), ('horizontal', 110, hit(.52,38,-29,72,22,20)),
        ('vertical', 140, hit(.45,37,-36,28,68,29), cue(.54,'vfx','cross_joint')), ('recover', 160)]),
    'soul_grip': ('跨职资格通过，地面近身按下', '仅允许抓取时释放喷发；空挥、免疫、未取得资格均不派生。', [
        ('reach', 100), ('check', 110, hit(.39,21,-26,40,40,18)),
        ('burst', 170, cue(.48,'vfx','grip_release')), ('settle', 180)])
}


def main():
    with (ROOT / 'skills.csv').open(encoding='utf-8-sig', newline='') as file:
        rows = list(csv.DictReader(file))
    if len(rows) != len(SPEC) or {r['skill_id'] for r in rows} != {'swordsman_'+k for k in SPEC}:
        raise ValueError('skills.csv and SPEC differ')
    out = ROOT / 'rules'
    out.mkdir(exist_ok=True)
    paths, tracks = [], []
    for row in rows:
        sid = row['skill_id']
        key = sid.removeprefix('swordsman_')
        gate, branch, phases = SPEC[key]
        rule = dict(skillId=sid, name=row['name'], awakeningExcluded=True, placeholder=True,
                    kind=row['kind'], target={'block':'self', 'kazan_field':'ground'}.get(key,'direction'),
                    facing='input', moveAllowed=False, interruptible=True, guard=False,
                    cooldownSeconds=0, mpCost=0, charges=1, resourceHook='none', segments=[], events=[],
                    sources=['batch-common/README.md', 'Config/README.md', 'Assets/Scripts/Combat/SkillTimeline.cs'],
                    limitations=[gate, branch, '隔离试播占位；无正式动作资源、数值或引擎接入。'])
        track = dict(skillId=sid, name=row['name'], alias=NAMES.get(key,''), gate=gate, branch=branch,
                     placeholder=True, phases=[], totalMs=0)
        for i, (name, duration, *events) in enumerate(phases, 1):
            last = i == len(phases)
            anim = 'lab_' + key + '_' + name
            rule['segments'].append(dict(index=i, id=name, anim=anim, durationScale=1, carrier='actor',
                                         chain='end' if last else 'next', cancelWindowMs=0))
            track['phases'].append(dict(anim=anim, phase=name, startMs=track['totalMs'], durationMs=duration))
            track['totalMs'] += duration
            for j, event in enumerate(events, 1):
                rule['events'].append(dict(segmentIndex=i, index=j, active=True, **event))
        if len(phases) != int(row['segments']) or {e['type'] for e in rule['events']} != set(row['event_types'].split('|')):
            raise ValueError('Segment or event mismatch: ' + sid)
        paths.append(out / (sid + '.json'))
        paths[-1].write_text(json.dumps(rule, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
        tracks.append(track)
    subprocess.run([sys.executable, str(CHECK), *map(str,paths)],check=True)
    (ROOT / 'timeline.json').write_text(json.dumps(tracks, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    print(f"{len(tracks)} actions / {sum(len(t['phases']) for t in tracks)} phases")


if __name__ == '__main__':
    main()
