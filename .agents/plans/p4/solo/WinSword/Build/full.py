"""Hard requirements for the one playable SwordJourney build, including copied binary resources."""
import hashlib
import re
import struct


PAGES = {'角色':'DrawCharacter', '背包':'DrawItems', '商店':'DrawShop', '分解':'DrawSalvage',
         '拍卖':'DrawAuction', '交易':'DrawTrade', '邮箱':'DrawMail', '任务':'DrawJournalBoard',
         '引路':'RouteStreet', '战后':'DrawResult'}
STYLES = ('town_base', 'town_style_spring', 'town_style_harbor', 'town_style_snow', 'town_style_lantern')
SUPPORT = ('MarketLedger','MarketEconomy','MarketMailBox','AuctionBook','TradeDesk','BagIndex',
           'RouteFootsteps','RouteOverview','PreviewTownStyle','DrawTownStyle','ApplyTownStyle','HubMenu')


def require(ok, msg):
    if not ok:
        raise ValueError('Full-build gate: '+str(msg))


def source(project):
    runtime = project/'Assets/Campaign/Runtime'
    ui = runtime/'Features/Market'
    require((ui/'TownHub.cs').is_file(), 'missing combined town menu')
    hub = (ui/'TownHub.cs').read_text(encoding='utf-8-sig')
    # If the installer retains feature flags, all flags controlling hub entries must be enabled.
    switches = set(re.findall(r'^#if (HUB_\w+)', hub,re.M))
    enabled = set(re.findall(r'^#define (HUB_\w+)', hub,re.M))
    require(not (switches-enabled), 'disabled pages: '+str(switches-enabled))
    all_code = '\n'.join(f.read_text(encoding='utf-8-sig') for f in runtime.rglob('*.cs'))
    require('新建剑士' in all_code and '新建角色' not in (runtime/'Features/roster/RosterHud.cs').read_text(encoding='utf-8-sig'), 'sword entry')
    for feature,method in PAGES.items():
        require(re.search(r'\bvoid\s+'+method+r'\s*\(', all_code) and len(re.findall(r'\b'+method+r'\b',all_code)) >= 2, feature+' unconnected')
    for method in SUPPORT:
        require(len(re.findall(r'\b'+method+r'\b', all_code)) >= 2, method+' unconnected')
    images = {}
    for name in STYLES:
        path = project/'Assets/Resources/TownV02'/(name+'.bytes')
        raw = path.read_bytes()
        require(path.with_suffix('.bytes.meta').is_file() and raw.startswith(b'\x89PNG\r\n\x1a\n') and
                struct.unpack('>II',raw[16:24]) == (1536,864), path)
        images[name] = hashlib.sha256(raw).hexdigest()
    require(len(set(images.values())) == len(STYLES), 'duplicated town art')
    print('Full source: 10 interfaces, 5 unique town views, sword roster',flush=True)
    return images


def player(case, scanner):
    images = source(case/'Project')
    root = case/'Project/Builds/Campaign/Campaign_Data'
    dll = (root/'Managed/DnfPixel.Campaign.dll').read_bytes()
    for name in [*PAGES.values(),*SUPPORT]:
        require(name.encode()+b'\0' in dll, 'missing compiled '+name)
    for name in ('P4_SOLO_TEST','SoloDriver','TestHeld','TestDown','CheckTextures','DrawGm'):
        require(all(name.encode(enc) not in dll for enc in ('utf8','utf-16le')),name)
    index = scanner.resource_map(scanner.objects(root/'globalgamemanagers'))
    resources = scanner.objects(root/'resources.assets')
    for name, expected in images.items():
        tid, data = resources[index['townv02/'+name]]
        packed_name, offset = scanner.text(data,0)
        length = scanner.u32(data,offset)
        value = data[offset+4:offset+4+length]
        require(tid == 49 and packed_name == name and length == len(value) and
                hashlib.sha256(value).hexdigest() == expected, name)
    print('Full player: 10 interfaces and all 5 town images match',flush=True)
    return images
