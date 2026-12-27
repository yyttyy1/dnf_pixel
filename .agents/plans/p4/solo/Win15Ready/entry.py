"""Private two-class entry edits. All hooks are unique; fail closed on a changed source."""
import re
import wave

PRODUCT = 'TwinJourney15'
RT = 'Assets/Campaign/Runtime/'
ADV = RT+'Adventure/'
FEATURES = RT+'Features/'


def need(ok, reason):
    if not ok:
        raise ValueError(str(reason))


def once(text, old, new):
    need(text.count(old)==1, 'Missing/ambiguous hook: '+old[:110])
    return text.replace(old,new)


def span(text, start, end, new=''):
    i=text.index(start)
    return once(text,text[i:text.index(end,i)],new)


def audio(project):
    sounds={}
    for f in sorted((project/'Assets/Resources/CampaignSounds').glob('*.wav')):
        with wave.open(str(f),'rb') as wav:
            channels,frames=wav.getnchannels(),wav.getnframes()
            need(wav.getframerate()==48000 and channels in (1,2) and wav.getsampwidth()==2 and frames>0 and
                 wav.getcomptype()=='NONE' and len(wav.readframes(frames))==frames*2*channels, f)
            need(re.fullmatch(r'[a-zA-Z0-9_]+',f.stem), f)
            sounds[f.stem]=(channels,frames)
    need(len(sounds)>=116,'missing audio')
    return sounds


def edits(project):
    changes={}
    def edit(key,*pairs):
        src=changes.get(key) or (project/key).read_bytes()
        text=src.decode('utf8')
        for pair in pairs:
            text=once(text,*pair) if len(pair)==2 else span(text,*pair)
        changes[key]=text.encode('utf8')

    edit('ProjectSettings/ProjectSettings.asset',
         ('productGUID: 10ad67313f4034357812315f3c407484','productGUID: 4bc0d2225537488e84cfaa2320a4ed58'),
         ('companyName: DefaultCompany','companyName: DuskBell'),('productName: Dusk Dojo','productName: '+PRODUCT),
         ('bundleVersion: 1.0\n','bundleVersion: 1.5.0\n'),('Standalone: com.DefaultCompany.2DProject','Standalone: com.duskbell.twinjourney15'),
         ('overrideDefaultApplicationIdentifier: 0','overrideDefaultApplicationIdentifier: 1'))
    edit(ADV+'CampaignDataFolder.cs',('                string old = Path.Combine(install, Name);\n',''),
         ('                        // Never merge,','                        return live;', ''),
         ('                    phase = "无法读取安装目录的旧档。','                    phase = "无法新建用户存档。',''))
    edit(FEATURES+'wardrobe/GameMirror.cs',('string LocalClothesRoot => Application.isEditor',
         '        void OpenFittingRoom()', 'string LocalClothesRoot => Path.Combine(Path.GetDirectoryName(DataFolder), "local-appearance");\n\n'))
    for folder, name in [('townMods','Town'),('residents','Resident')]:
        edit(FEATURES+folder+'/'+name+'ModPanel.cs', ('DnfPixel 的 Mods/', PRODUCT+' 的 local-appearance/Mods/'))

    # Keep both selection and recovery paths; do not coerce an existing summoner back to the original slot.
    for file in ['RosterHud','RecoveryHud']:
        edit(FEATURES+'roster/'+file+'.cs', ('召唤师 · 单人测试','召唤师 · 伙伴'))
    edit(FEATURES+'roster/RosterHud.cs',('召唤师单人测试席正在出战','召唤师正在出战'),('单人测试席：四章中','四章中'),
         ('rosterCursor = Math.Min(list.Length, size) + 1;',
          'rosterCursor = Math.Min(list.Length - rosterPage * size, size) + 1 + ((rosterArchive ? pages > 1 : roster.Count < size) ? 1 : 0);'))

    edit(ADV+'M4Game.cs',('                ConfigureExpedition(DataFolder, combatConfig.bytes);\n',''),
         ('            PumpExpedition(Time.unscaledDeltaTime);\n',''),
         ('PairFrame(Time.unscaledDeltaTime) || TickHomecoming() || TickAtlas() || ExpeditionKeys()', 'TickHomecoming() || TickAtlas()'))
    edit(ADV+'CampaignHud.cs',('                if (PairDesk != null','#if UNITY_5_3_OR_NEWER',''),
         ('暮铃镇   /   远征手记','暮铃镇   /   冒险手记'))
    edit(ADV+'QuayHud.cs',('            if (world.Party != null)\n                note = south',
         '            if (world.Party == null && !south && !home)', ''))
    edit(FEATURES+'Market/TownHub.cs', ('new HubTab(AtlasPage.Roster,"角色名册"),',
         '        };','new HubTab(AtlasPage.Roster,"角色名册")\n'),
         ('            if (id == ExchangePage)', '            foreach (var tab in HubTabs)',''),
         ('                if (TestSeatLocked(item.Id)) continue;\n',''))
    edit(FEATURES+'Market/M4Game.Trade.cs',('                if (TradeButton(734, 7, 158, 38, "联机寄售", true, true)) { SetAtlas(ExchangePage); return; }\n',''))
    edit(FEATURES+'Market/M4Game.Exchange.cs',('        HubTab exchangeTab;\n',''))
    edit(ADV+'TownAtlas.cs',
         ('            var hallKey =','        }\n\n        // J42',
          '            return (rosterKey == InputKey.None ? "冒险册 → 角色名册" : rosterKey + " 名册") + "    新建剑士或召唤师";\n'),
         ('            else if (!TestSeatLocked(AtlasPage.Lobby)', '            else return false;', ''),
         ('        bool TestSeatLocked(', '        void SetAtlas(', ''),('TestSeatLocked(next) || ',''),
         ('            if (atlas == AtlasPage.Lobby) { if (openingExpedition)', '            HubFind(atlas)', ''),
         ('            // Lobby heartbeats', '            if (PreferencesFrame())', ''),
         ('            else if (atlas == AtlasPage.Sword)', '            else HubKeys();', ''),
         ('            if (atlas==AtlasPage.Lobby)', 'Label(390,70,590,', '            '),
         ('Label(318,595,892,atlas == AtlasPage.Lobby', 'StoryLine,small,54);','Label(318,595,892,'),
         ('                    case AtlasPage.Saves:', '                    default: HubFind', ''))

    # The regular local range is independent of the mirror lesson and the old drill pages.
    edit(ADV+'Campaign.cs', ('            OfferPractice(options);\n',''))
    edit(FEATURES+'guide/GuideHud.cs', ('抵达逆潮闸心前，若已学旋风和招架，可查看舟册练习。','也可以带着当前招式练三桩阵。'))
    edit(ADV+'CampaignTown.cs', ('{ OfferRange(); OfferMirrorLesson(); }','OfferRange();'),
         ('(PickRange(item.option) || PickMirrorLesson(item.option))','PickRange(item.option)'))
    edit(ADV+'FerryHud.cs',('            try { RegisterMirror();', '            world.PreferKite', ''))
    edit(ADV+'FerryRoutes.cs',('            new Route(FerryBoard.Mirror,','        };',''))
    edit(ADV+'OptionalJournal.cs', ('            Sailing(FerryBoard.Mirror,','        }\n    }',''))
    edit(ADV+'FerryContract.cs',('            if (trip.Paired != paired', '        }\n    }',
         '''            return !paired && !trip.Paired && trip.Mode == FerryMode.Full && trip.PracticePart == 0 &&
                (trip.MapId == Lantern || trip.MapId == Mist && !trip.KiteFirst);
'''))
    edit(FEATURES+'side_adventures/SideRequest.cs',('Enum.IsDefined(typeof(SideActivity), activity)',
         '(activity == SideActivity.MistCrossing || activity == SideActivity.LanternWalk)'))
    edit(FEATURES+'side_adventures/SideStore.cs', ('            if (version < 15 || confirms == null',
         '        }\n\n        public SideResult Retry()', '            return SideResult.Rejected;\n'))
    # Remove the actual socket constructors, even if a future menu accidentally calls the transport.
    edit(FEATURES+'lan/LanPeer.cs', ('        public static string[] LocalAddresses()', '        void Open()',
         '''        public static string[] LocalAddresses() => Array.Empty<string>();
        public bool Host(int port, string bindAddress = "0.0.0.0") => Fail("单机版不建立网络连接。");
        public bool Join(string address, int port) => Fail("单机版不建立网络连接。");

'''))

    # Keep BuildCampaign.Build as the sole intended build command; extend its import gate to the full set.
    sounds=audio(project)
    key='Assets/Editor/BuildCampaign.cs'
    text=(project/key).read_text('utf8')
    calls=re.findall(r'Audio\("(\w+)", (\d+), (\d+)\);',text)
    need(len(calls)>=47 and all(sounds[k]==(int(c),int(n)) for k,c,n in calls), 'audio drift')
    edit(key, ('        Audio("','    }\n}', ''.join(f'        Audio("{k}", {c}, {n});\n' for k,(c,n) in sounds.items())))
    return changes
