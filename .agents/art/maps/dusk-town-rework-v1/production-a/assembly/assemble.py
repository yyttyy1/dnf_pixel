"""Regenerate the A draft from sibling art deliveries. Run with python -B."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(PACK.parent / 'tiled-scaffold'))
import check_scaffold as sc
from check_scaffold import LAYERS, BASE, STATES, require

TILE, COLS, ROWS = 8, 80, 45
SIZE = (COLS*TILE, ROWS*TILE)
GRID = (COLS, ROWS, TILE, TILE)
GROUPS = ('buildings','workshop','shops','landmarks','bridge','props','states')
STATE_OWNERS = {15:'bridge',16:'states',17:'states',18:'shops',19:'states',20:'states',21:'states'}
SHEETS = {'buildings':'landmarks', 'props':'props', 'states':'states'}
MAP = 'DuskTown.tmx'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grid(n):
    return n % COLS*TILE, n // COLS*TILE


def read_csv(layer):
    require(layer.find('data').get('encoding') == 'csv' and
            (int(layer.get('width')),int(layer.get('height'))) == GRID[:2] and
            all(float(layer.get(k, 0)) == 0 for k in ('x','y','offsetx','offsety')) and
            float(layer.get('opacity',1)) == 1, layer.get('name'))
    result = list(map(int, layer.findtext('data').split(',')))
    require(len(result) == ROWS*COLS, layer.get('name'))
    return result


def set_csv(layer, gids):
    layer.find('data').text = '\n' + ',\n'.join(
        ','.join(map(str,gids[i:i+COLS])) for i in range(0,len(gids),COLS)) + '\n'


def write_xml(root, path):
    ET.indent(root)
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)


def check_map(root):
    require(root.get('orientation') == 'orthogonal' and root.get('infinite','0') == '0' and
            tuple(int(root.get(k)) for k in ('width','height','tilewidth','tileheight')) == GRID,
            'Expected orthogonal 80x45, 8px tiles')


def atlas(path):
    ts = ET.parse(path).getroot()
    name = ts.get('name')
    require(name == path.stem and sc.props(ts).get('placeholder') != 'true', path)
    require([int(ts.get(k,0)) for k in ('tilewidth','tileheight','margin','spacing')] == [8,8,0,0]
            and ts.find('tileoffset') is None, f'Check grid: {path}')
    columns, count = int(ts.get('columns')), int(ts.get('tilecount'))
    info = ts.find('image')
    require(info.get('source') == f'../tiles/{SHEETS.get(name,name)}.png', path)
    with Image.open(path.parent / info.get('source')) as image:
        require(image.format == 'PNG' and image.mode in ('RGB','RGBA') and
                image.size == (int(info.get('width')), int(info.get('height'))) ==
                (columns*TILE, math.ceil(count/columns)*TILE), path)
        rgba = image.convert('RGBA')
    return [rgba.crop((i%columns*TILE,i//columns*TILE,(i%columns+1)*TILE,(i//columns+1)*TILE))
            for i in range(count)]


def render(gids, tiles):
    canvas = Image.new('RGBA', SIZE)
    for n, gid in enumerate(gids):
        require(0 <= gid <= len(tiles), f'Unexpected GID {gid}')
        if gid:
            canvas.paste(tiles[gid-1], grid(n))
    return canvas


def terrain(folder, root, grids, images, inputs):
    source = PACK/'terrain'
    ref = source/'DuskTown-terrain.tmx'
    if not ref.exists():
        return []
    terrain_map = ET.parse(ref).getroot()
    check_map(terrain_map)
    deps = terrain_map.findall('tileset')
    require(len(deps)==1 and deps[0].get('firstgid')=='1' and
            deps[0].get('source')=='tilesets/terrain.tsx', ref)
    inputs[ref] = sha(ref)
    for dep in ('tilesets/terrain.tsx','tiles/terrain.png'):
        shutil.copyfile(source/dep,folder/dep)
        inputs[source/dep] = sha(folder/dep)
    tiles = atlas(folder/'tilesets/terrain.tsx')
    layers = terrain_map.findall('layer')
    require([item.get('name') for item in layers]==LAYERS[:7], 'Terrain layers 00-06')
    for layer in layers:
        key = layer.get('name')
        grids[key] = read_csv(layer)
        images[key] = render(grids[key], tiles)
    root.insert(1, deps[0])
    return tiles


def placements(folder, images, inputs):
    path = PACK/folder/'placement.json'
    if not path.exists():
        return []
    rows = json.loads(path.read_bytes())
    require(isinstance(rows,list), path)
    inputs[path] = sha(path)
    if folder == 'workshop' and (path.parent/'sha256.json').is_file():
        manifest = json.loads((path.parent/'sha256.json').read_bytes())
        for filename,digest in manifest.items():
            entry = (path.parent/filename).resolve()
            require(entry.is_relative_to(path.parent) and sha(entry)==digest, f'Workshop hash: {filename}')
    for row in rows:
        name, file, x, y = (row[i] for i in ('layer','file','x','y'))
        require(name in LAYERS[6:] and type(x)==type(y)==int, row)
        require(STATE_OWNERS.get(LAYERS.index(name),folder)==folder, f'State ownership: {folder} / {name}')
        file = (path.parent/file).resolve()
        require(file.is_relative_to(path.parent) and file.suffix.lower()=='.png', row)
        inputs[file] = sha(file)
        with Image.open(file) as part:
            require(part.format=='PNG' and part.mode=='RGBA', row)
            box = part.getchannel('A').getbbox()
            require(box and x+box[0]>=0 and y+box[1]>=0 and x+box[2]<=640 and y+box[3]<=360,
                    f'Empty or clipped art: {row}')
            images[name].alpha_composite(part,(x,y))
    return rows


def pack(folder, root, name, indices, images, grids, tiles):
    # Preserve original ground GIDs, even on 06 unless its shadow pixels changed.
    first = len(tiles)+1
    bank = {}
    for i in indices:
        key = LAYERS[i]
        for n, old in enumerate(grids[key]):
            x,y = grid(n)
            part = images[key].crop((x,y,x+TILE,y+TILE))
            if not part.getbbox():
                continue
            pixels = part.tobytes()
            if old and tiles[old-1].tobytes() == pixels:
                continue
            grids[key][n] = bank.setdefault(pixels,first+len(bank))
    if not bank:
        return
    columns = min(32,len(bank))
    count = math.ceil(len(bank)/columns)*columns
    sheet = Image.new('RGBA',(columns*TILE,count//columns*TILE))
    for n,pixels in enumerate(bank):
        sheet.paste(Image.frombytes('RGBA',(8,8),pixels),(n%columns*TILE,n//columns*TILE))
    sheet.save(folder/'tiles'/f'{SHEETS[name]}.png')
    ts = ET.Element('tileset',version='1.10',tiledversion='1.12.2',name=name,
                    tilewidth='8',tileheight='8',tilecount=str(count),columns=str(columns))
    ET.SubElement(ts,'image',source=f'../tiles/{SHEETS[name]}.png',width=str(sheet.width),height=str(sheet.height))
    ref = f'tilesets/{name}.tsx'
    write_xml(ts, folder/ref)
    root.insert(1+len(root.findall('tileset')),ET.Element('tileset',firstgid=str(first),source=ref))
    tiles.extend(atlas(folder/ref))


def build(folder):
    for suffix in ('tiles','tilesets'):
        (folder/suffix).mkdir(parents=True)
    inputs = {sc.SOURCE:sha(sc.SOURCE)}
    root = ET.parse(sc.SOURCE).getroot()
    check_map(root)
    for ts in root.findall('tileset'):
        root.remove(ts)
    layers = root.findall('layer')
    require([la.get('name') for la in layers]==LAYERS,'Scaffold layer names changed')
    # Take only the layer schema, coordinates and metadata, no placeholder GIDs.
    grids = {k:[0]*(COLS*ROWS) for k in LAYERS}
    images = {k:Image.new('RGBA',SIZE) for k in LAYERS}
    tiles = terrain(folder,root,grids,images,inputs)
    missing = [] if tiles else ['terrain']
    records = {k:placements(k,images,inputs) for k in GROUPS}
    missing.extend(k for k,rows in records.items() if not rows)
    for name,indices in [('buildings',range(6,10)),('props',range(10,15)),('states',range(15,22))]:
        pack(folder,root,name,indices,images,grids,tiles)
    require(tiles,'No actual artwork delivered')
    for la in layers:
        key = la.get('name')
        set_csv(la,grids[key])
        require(render(read_csv(la),tiles).tobytes()==images[key].tobytes(), f'Packing altered {key}')
    props = root.find('properties')
    props.find("property[@name='layoutVariant']").set('value','A-ring-street')
    props.find("property[@name='conceptApproved']").set('value','true')
    props.find("property[@name='artStatus']").set('value','Production A draft; pending visual and Unity review')
    ET.SubElement(props,'property',name='missingSources',value=','.join(missing))
    write_xml(root,folder/MAP)
    require(all(sha(p)==v for p,v in inputs.items()),'Inputs changed during packing; rerun')
    return dict(assembly='A', missingSources=missing, placements=records,
                sources={p.relative_to(PACK.parent).as_posix():v for p,v in inputs.items()})


def verify(folder, temp, cli):
    source = folder/MAP
    root = ET.parse(source).getroot()
    check_map(root)
    groups = {g.get('name'):{o.get('name'):o for o in g.findall('object')}
              for g in root.findall('objectgroup')}
    args = sc.check_layout(groups)
    counts = [len(sc.flood(*args,state)[0]) for state in (False,True)]
    require({k:len(v) for k,v in groups.items()}==sc.GROUPS,'Object layers changed')
    check = temp/'parsed.json'
    sc.run(cli/'tiled.exe','--export-map','json',source,check)
    parsed = json.loads(check.read_bytes())
    require(parsed['tiledversion']=='1.12.2' and
            [l['name'] for l in parsed['layers']]==LAYERS+list(sc.GROUPS),'Tiled map/layer version')
    tiles, ranges = [], {}
    for ts in root.findall('tileset'):
        first = int(ts.get('firstgid'))
        require(first==len(tiles)+1,'Noncontiguous GIDs')
        ref = ts.get('source')
        require(ref in [f'tilesets/{k}.tsx' for k in ['terrain',*SHEETS]],ref)
        tiles.extend(atlas(folder/ref))
        ranges[ref]=[first,len(tiles)]
    used, layers = {}, {}
    for layer,entry in zip(root.findall('layer')+root.findall('objectgroup'),parsed['layers'],strict=True):
        key=entry['name']
        require(entry['visible']==(key in BASE),f'Visibility: {key}')
        if key in groups:
            require(len(entry['objects'])==len(groups[key]),key)
            for o in entry['objects']:
                ref=groups[key][o['name']]
                require(all(o[j]==float(ref.get(j,0)) for j in ('id','x','y','width','height')),key)
            continue
        gids=read_csv(layer)
        require(gids==entry['data'],f'Tiled CSV mismatch: {key}')
        used[key]=sum(bool(gid) for gid in gids)
        layers[key]=render(gids,tiles)
    return dict(tiledVersion=parsed['tiledversion'],walkCounts=counts,gidRanges=ranges,
                occupied=used,emptyLayers=[k for k,v in layers.items() if not v.getbbox()]),layers


def export(folder, dest, temp, cli, layers):
    dest.mkdir()
    copy = temp/'relocated'
    shutil.copytree(folder,copy)
    results = {}
    images = {}
    for file,names in sc.EXPORTS.items():
        expected = Image.new('RGBA',SIZE)
        for name in names:
            expected.alpha_composite(layers[name])
        if not expected.getbbox():
            continue   # an empty layer is a missing delivery, never a publishable PNG
        tool = cli/'tmxrasterizer.exe'
        picture = sc.rasterize(tool,folder/MAP,dest/file,names)
        repeat = sc.rasterize(tool,copy/MAP,temp/'repeat.png',names)
        require(picture.tobytes()==repeat.tobytes(), f'Cannot relocate {file}')
        # Qt premultiplies RGB; require agreement on alpha and opaque source colors.
        alpha = picture.getchannel('A')
        require(alpha.getbbox()==expected.getchannel('A').getbbox(), f'Raster bounds: {file}')
        a,b = picture.convert('RGBa'), expected.convert('RGBa')
        diff = max(hi for _,hi in ImageChops.difference(a,b).getextrema())
        require(diff<=(5 if len(names)>1 else 1), f'Raster mismatch: {file} ({diff})')
        if file!='town_base.png':
            require(alpha.getextrema()[0]==0,f'No transparent margin: {file}')
        results[file]=dict(alpha=alpha.getextrema(),bboxExclusive=alpha.getbbox(),
                           nonzero=SIZE[0]*SIZE[1]-alpha.histogram()[0],maxPremulError=diff,
                           rgbaSha256=hashlib.sha256(picture.tobytes()).hexdigest())
        images[file]=picture
    return results,images


def preview(root, images):
    if 'town_base.png' not in images:
        return
    result = images['town_base.png'].copy()
    idle = 'town_clock_stopped.png'
    if idle in images:
        result.alpha_composite(images[idle])
    result.resize((1280,720),Image.Resampling.NEAREST).save(root/'town_preview_1280x720.png')
    if images.keys() != sc.EXPORTS.keys():
        return
    # Simulate the renderer's order (gate/all lights before inn, unlike layer IDs).
    samples = {'initial':[16], 'bridge':[15,16], 'clock':[17], 'gate':[16,19],
               'rescued':[16,19,20,21], 'inn':[16,18], 'all-inn':[15,16,19,20,18,21]}
    (root/'variants').mkdir()
    for name,indices in samples.items():
        result=images['town_base.png'].copy()
        for i in indices:
            result.alpha_composite(images[STATES[LAYERS[i]]])
        result.save(root/'variants'/f'{name}.png')


def snapshot(root):
    return {p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}


def publish(stage, report, previous, manual):
    # Never clobber an artist's manual edits by rebuilding over them.
    generated = snapshot(stage)
    old = previous.get('artifacts',{})
    require(old.keys() <= generated.keys(), 'Delivery regressed: '+str(old.keys()-generated.keys()))
    for key in generated:
        target = HERE/key
        require(target.resolve().is_relative_to(HERE), target)
        if target.exists() and not manual:
            require(sha(target) in (generated[key],old.get(key)),f'Preserve local edit before rebuilding: {key}')
    for key in generated:
        if manual and key.startswith('tiled/'):
            continue
        target = HERE/key
        target.parent.mkdir(exist_ok=True,parents=True)
        (stage/key).replace(target)
    report['artifacts']=generated
    report['manualExport']=manual and (previous.get('manualExport',False) or any(
        v!=old.get(k) for k,v in generated.items() if k.startswith('tiled/')))
    (HERE/'provenance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tiled-dir',type=Path,default=Path('C:/Program Files/Tiled'))
    parser.add_argument('--strict',action='store_true',help='Reject partial art before writing anything')
    parser.add_argument('--export-only',action='store_true',help='Use the edited tiled/ project without rebuilding it')
    args = parser.parse_args()
    path = HERE/'provenance.json'
    previous = json.loads(path.read_bytes()) if path.exists() else {}
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        stage = work/'draft'
        folder = stage/'tiled'
        if args.export_only:
            require(previous,'Run the first assembly before --export-only')
            shutil.copytree(HERE/'tiled',folder)
            report = previous.copy()
        else:
            require(not previous.get('manualExport'),'Manual map exported; preserve the edited project before rebuilding')
            report = build(folder)
        details, layers = verify(folder,work,args.tiled_dir)
        report.update(details)
        report['exports'],images = export(folder,stage/'exports',work,args.tiled_dir,layers)
        report['missingExports'] = sorted(sc.EXPORTS.keys()-images.keys())
        report['baseOpaque'] = report['exports'].get('town_base.png',{}).get('alpha')==(255,255)
        report['inputsComplete'] = not (report['missingSources'] or report['missingExports'] or
                                         report['emptyLayers'] or not report['baseOpaque'])
        print('Missing sources:',report['missingSources'])
        print('Empty layers:',report['emptyLayers'])
        print('Relocated Tiled exports:',len(images),'/ 8. Opaque base:',report['baseOpaque'])
        if args.strict and not report['inputsComplete']:
            raise SystemExit('Incomplete A deliveries. Strict mode withheld all output.')
        preview(stage,images)
        publish(stage,report,previous,args.export_only)
    print('Tiled A draft verified; pending art and Unity review.')


if __name__ == '__main__':
    main()
