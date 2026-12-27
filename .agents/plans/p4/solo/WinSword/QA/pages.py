"""Install repaint probes only into the disposable player assembly."""
import hashlib
import struct

PAGES = {'CharacterView':'Character','BagPage':'Items','JournalBoard':'JournalBoard',
         'M4Game.Trade':'Trade','ShopHud':'Shop','SalvageHud':'Salvage',
         'M4Game.AuctionView':'Auction','M4Game.Mail':'Mail','StreetRouteHud':'RouteStreet',
         'BattleResultHud':'Result','TownStyleHud':'TownStyle'}

def patch_pages(changes):
    for stem,name in PAGES.items():
        signature = 'RouteStreet(int y)' if name=='RouteStreet' else 'Draw'+name+('()' if name in ('TownStyle','JournalBoard') else '(Rect area)')
        at = f'void {signature}\n        {{'
        changes[stem+'.cs'] = [(at,at+f'\n            ObservePage("{name}");')]
    changes['CampaignHud.cs'].append(('return pressed;', 'return pressed || ChooseTownButton(text);'))

def verify(run,lines):
    from PIL import Image, ImageChops
    names = set(PAGES.values())-{'TownStyle'} | {f'TownStyle{i}' for i in range(5)}
    shots = {p.stem:p for p in run.glob('*.png')}
    if set(shots)!=names: raise RuntimeError(('Missing or unexpected pages',names^set(shots)))
    hashes = {}
    board = Image.new('RGB',(3*480,5*270))
    for i,(name,path) in enumerate(sorted(shots.items())):
        image = path.read_bytes()
        if not image.startswith(b'\x89PNG\r\n\x1a\n') or struct.unpack('>II',image[16:24]) != (1280,720):
            raise RuntimeError(path)
        with Image.open(path) as shot:
            frame = shot.convert('RGB')
        if frame.getcolors(64) is not None: raise RuntimeError(('blank screen',path))
        board.paste(frame.resize((480,270),Image.Resampling.LANCZOS),((i%3)*480,(i//3)*270))
        if name.startswith('TownStyle'):
            # Exclude button highlights and names: the full-size overview itself must change.
            town = frame.crop((160,90,1120,630))
            if name=='TownStyle0': base=town
            else:
                changes=ImageChops.difference(base,town).convert('L').histogram()
                if sum(changes[8:]) < 20000: raise RuntimeError(('unvaried town',name))
        hashes[name]=hashlib.sha256(image).hexdigest()
    if len(set(hashes.values()))!=15 or not any('canceled preview' in s for s in lines): raise RuntimeError('town previews')
    (run/'screens.sha256').write_text(''.join(f'{sha}  {name}.png\n' for name,sha in hashes.items()),encoding='utf8')
    board.save(run/'overview.jpg',quality=94,subsampling=0)
    print('10 pages, 5 distinct town previews and cancel passed',flush=True)
