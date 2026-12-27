"""Offline checks for authored packages. P33 remains the game import authority."""
import io
import json
import re
import sys
import unicodedata
from pathlib import Path
from PIL import Image, ImageChops
from atlas import ATLAS, SKINS, atlas


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), 'JSON 字段重复')
    return obj


def stem(s):
    return (isinstance(s,str) and re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}',s)
            and not re.fullmatch(r'con|prn|aux|nul|com[0-9]|lpt[0-9]',s.lower()))


def verify(folder, raw, files):
    require(len(raw) <= 32768, '清单超过 32 KiB')
    spec = json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique)
    require(type(spec) is dict,'不是 JSON 对象')
    spec.setdefault('patches',[])
    require(set(spec)=={'schema','id','actor','name','colors','patches'}, '清单字段错误')
    require(type(spec['schema']) is int and spec['schema']==1,'schema 必须为 1')
    require(stem(folder) and folder==folder.lower() and spec['id']==folder,'id 必须为小写且与目录同名')
    actor = spec['actor']
    require(isinstance(actor,str) and actor in ATLAS,'职业错误')
    name = spec['name']
    require(isinstance(name,str) and 0 < len(name.encode('utf-16-le')) <= 64 and name==name.strip()
            and all(c not in '<>' and unicodedata.category(c) not in ('Cc','Cf','Cs','Zl','Zp') for c in name), '名称错误')
    colors, patches = spec['colors'],spec['patches']
    require(type(colors) is list and len(colors)<=64 and type(patches) is list and len(patches)<=32 and (colors or patches),'色表与补丁数量错误')
    sources=set()
    for item in colors:
        require(type(item) is dict and set(item)=={'from','to'} and all(isinstance(s,str) and re.fullmatch('[0-9A-Fa-f]{6}',s) for s in item.values()),'颜色必须为六位 RGB，不带 #')
        src = item['from'].upper()
        require(src not in sources,'源色重复')
        sources.add(src)
    used, layers = set(), {}
    for p in patches:
        require(type(p) is dict and set(p)=={'atlas','cell','file','basis'},'补丁字段错误')
        key,num,file = p['atlas'],p['cell'],p['file']
        require(isinstance(key,str) and key in ATLAS[actor],'图集与职业不符')
        require(isinstance(file,str) and file.endswith('.png') and stem(file[:-4]) and file in files,'PNG 文件名不符或缺图')
        used.add(file)
        a = atlas(actor,key)
        require(p['basis']==a.basis,'图集版本不符，请重新导出底图')
        require(type(num) is int and 1<=num<=8192 and num in a.groups,'不可替换该图层')
        group = a.groups[num][1]
        require((key,group) not in layers,'同一组补丁重复')
        raw_png=files[file]
        require(len(raw_png)<=1048576 and raw_png[:8]==b'\x89PNG\r\n\x1a\n' and raw_png[24:29]==bytes([8,6,0,0,0]),'需 RGBA8 非交错 PNG')
        with Image.open(io.BytesIO(raw_png)) as im:
            im.verify()
        with Image.open(io.BytesIO(raw_png)) as im:
            mask=a.mask(num)
            require(im.size==mask.size and im.width<=256 and im.height<=192, f'补丁 {file} 尺寸应为 {mask.width}×{mask.height}')
            alpha = im.getchannel('A')
            require(alpha.getbbox() and not ImageChops.subtract(alpha,mask).getbbox(),'补丁为空或越过衣料遮罩')
            layers[key,group]=im.copy()
    require(used==set(files) and sum(map(len,files.values()))<=4194304,'包内有多余文件或容量超限')
    return spec,layers


def load(folder):
    files={}
    require(not folder.is_symlink() and not getattr(folder,'is_junction',lambda:False)(),'请使用实体目录')
    for f in folder.iterdir():
        require(f.is_file() and not f.is_symlink() and f.stat().st_nlink == 1 and f.stat().st_size<=1048576 and len(files)<33,'仅允许清单和声明的 PNG')
        files[f.name]=f.read_bytes()
    require('skin.json' in files,'缺少 skin.json')
    return verify(folder.name,files.pop('skin.json'),files)


if __name__=='__main__':
    try:
        for path in (list(map(Path,sys.argv[1:])) or sorted(SKINS.iterdir())):
            obj,patches=load(path)
            print('OK',path.name,len(obj['colors']),'colors',len(patches),'patches')
    except (OSError,ValueError) as exc:
        sys.exit('检查未通过：'+str(exc))
