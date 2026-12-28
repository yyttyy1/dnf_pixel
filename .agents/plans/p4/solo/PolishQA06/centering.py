"""Report the ink baseline against the visible button face in 1280×720 captures."""
import argparse
import json
from pathlib import Path

from PIL import Image


# x1..x2 excludes icons. The enamel rim occupies the two pixels just inside
# each layout edge; the four pixels of ambient drop shadow aren't part of it.
ENAMEL = [
    ('fresh-gate', '返回街上', 980, 1140, 76, 50),
    ('fresh-gate', '1 - 1', 776, 846, 196, 50),
    ('fresh-gate', '山道入口', 866, 1130, 196, 50),
    ('fresh-gate', '出发', 882, 1032, 484, 72),
    *[('fresh-gate', name, x+57, x+189, 588, 50) for x,name in zip(
        (122,330,538,746,954), ('任务手记','技能装配','装备预设','制作升阶','山门条件'))],
    ('fresh-clear', '首胜回城', 546, 734, 506, 50),
    ('extend-C1-04-clear', '章末回城', 546, 734, 506, 50),
    ('fresh-pause', '继续', 572, 708, 183, 50),
    ('fresh-pause', '游戏设置', 520, 760, 244, 50),
    ('fresh-sound', '声音', 457, 647, 41, 50),
    ('fresh-sound', '−', 438, 484, 109, 50),
    ('fresh-sound', '+', 1018, 1064, 109, 50),
    ('fresh-key-tab', '按键', 898, 1085, 41, 50),
    ('fresh-key-tab', '调整按键与恢复默认', 502, 810, 254, 50),
]
FLAT = [
    ('fresh-bindings', '向上移动', 156, 595, 144, 37),
    ('fresh-bindings', '交互 / 确认 / 拾取', 156, 595, 513, 37),
    ('fresh-bindings', '恢复默认', 166, 318, 612, 42),
    ('fresh-bindings', '返回设置', 976, 1120, 612, 42),
]


def inspect(run):
    rows = []
    for frame,name,x1,x2,y,h in ENAMEL+FLAT:
        file = run/(frame+'.png')
        if not file.is_file():
            continue
        rim = 0 if frame == 'fresh-bindings' else 2
        top,bottom = y+rim,y+h-rim
        with Image.open(file) as raw:
            assert raw.size==(1280,720)
            region=raw.convert('RGB').crop((x1,top+3,x2,bottom-3))
        ink=region.point([0]*160+[255]*96 + [0]*140+[255]*116 + [0]*80+[255]*176)
        pixels=ink.load()
        lines=[top+3+j for j in range(ink.height) if any(
            pixels[i,j]==(255,255,255) for i in range(ink.width))]
        if not lines:
            raise ValueError((file,name,'missing ink'))
        above=lines[0]-top
        below=bottom-lines[-1]-1
        rows.append(dict(frame=frame,label=name,top=above,bottom=below,dy=(above-below)/2))
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--save',type=Path)
    args=parser.parse_args()
    result=inspect(args.run)
    for row in result:
        print('{top:2}/{bottom:2} {dy:+.1f} {label}'.format(**row))
    if args.save:
        with args.save.open('x',encoding='utf8') as output:
            json.dump(result,output,ensure_ascii=False,indent=2)
