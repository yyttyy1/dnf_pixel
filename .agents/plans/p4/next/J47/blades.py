"""Original edge-on drawings: rows around the guard, from hilt to tip."""
from PIL import Image, ImageColor

INK={k:ImageColor.getrgb('#'+c)+(255,) for k,c in zip('knfsrmWicbdgytahlpovuq','''
0F153B 25315B 36466D 495A81 859ABD CDCED9 FDFFFF FFF3E1 D4B682 995034 673738
F0D599 FFDA75 71DAD0 56A3FF E37C63 B1DC83 FFBB95 242333 2C3249 B9B5CA 1A2036'''.split(),strict=True)}

# Blade length factors and guard, pommel. The pivot of each drawing is named in px.
PROFILES={
'worn_sword':(.78,'bcggbc',(-2,-6,'''
.kkk
kigck
.kcbk
.kgbk
.kgbkk
kkggygk
kbcigbk
kkgbbkk
.kcbk
.kcbk
kbggk
.kkk
'''),(-6,-4,'''
..kk..kkk
.kphkkhpk
.khhkhhdkk
..kdkgicbk
..khkggcbk
.khhkkbbk
khkkphkk
.k.khdk
...kk
''')),
'watchman_blade':(.89,'tltglt',(-3,-6,'''
......kkk
....kkltk
...klltk
..kltfk
.kltfk
kkgigck
ktgigtk
kkcggkk
.kftlk
..kftlk
...kftlkk
....kkttlk
......kkk
'''),(-4,-3,'''
..kkk
.kltkk
klggtk
ktigtk
kftgkk
.ktkk
..k
''')),
'tempered_blade':(1.12,'fatfaf',(-2,-5,'''
....kkk
..kkgtk
.kigbk
.kcbk
kkggkk
ktaWtgk
kkcgkk
.kcbk
.kgbbk
..kkctk
....kkk
'''),(-10,-4,'''
kkk
ktakkk..kkk
.kkaatkktiak
...kkaktigbk
....kkakggbk
..kkatkkbbk
kktakk..kk
ktak
kkk
''')),
'gatebreaker_edge':(1.02,'gbhgbc',(-3,-6,'''
..kkkkkk
.kiyyggbk
kygkkkgbk
kgkk..kbk
kgbkk.kbk
kgyphyygkk
kyphhhygbk
kgyhhggbkk
kcggkkgbk
kgkk..kgk
kygkkkgbk
.kgyggbk
..kkkkk
'''),(-7,-3,'''
...kkkkk
..kigygbk
.kgbkgybk
.khhkggbk
khdk.kkk
khk
.khk
..kdk
...kk
'''))}

# A face-on projection needs its own view; there is no direction vector at 362 ms.
FACE={
    'worn_sword':('...kkk...','..kigbk..','..kgcbk..','.kkmmrkk.','kigWWrgck','.kkmsfkk.','..kggbk..','..kcbck..','...kkk...'),
    'watchman_blade':('....kkkk.','..kklltk.','.kltffk..','ktkmWmkk.','klkWmrktk','.kkrrsktk','..kfftltk','.ktttkk..','.kkkk....'),
    'tempered_blade':('...kkkk..','..kgtfk..','.kgbkk...','kgkmWmk..','kakWmtak.','kckrffk..','.kbckk...','..kgttk..','...kkk...'),
    'gatebreaker_edge':('..kkkkk..','.kiyyggk.','kygkkkgbk','kgkphhkgk','kykWhhkbk','kgkhhdkgk','kygkkkgbk','.kggccbk.','..kkkkk..')}

def strike(k,a,t):
    factor,cord,guard,tail=PROFILES[k]
    gx,y=a['Guard'];px=a['Pommel'][0];tx=a['Tip'][0];d=1 if tx>=gx else -1
    length=round(abs(tx-gx)*factor)
    im=Image.new('RGBA',(256,192))
    def put(x,v,c):im.putpixel((x,y+v),INK[c])
    def stamp(origin,pattern):
        u,v,rows=pattern
        for j,row in enumerate(rows.strip().splitlines(),start=v):
            for i,c in enumerate(row,start=u):
                if c!='.':put(origin+d*i,j,c)
    for u in range(abs(px-gx)+1):
        for v,c in enumerate('k'+cord[u%6]+cord[(u+1)%6]+'nk',-2):put(px+d*u,v,c)
    if length>=18:stamp(px,tail)
    for u in range(length+1):
        ahead=length-u; phase=u/max(length,1);shift=0
        if k=='worn_sword':
            row='kWmrk' if phase<.57 else 'kmWsk'
            if ahead<6:row='kWk'
        elif k=='watchman_blade':
            # The leaf edge bellies out before the last step sweeps back up.
            shift=int(length>20 and .24<phase<.95)+int(length>32 and .47<phase<.82)
            row='kWmtsk' if phase>.45 else 'krWtk'
            if ahead<7:row='kWtk'
        elif k=='tempered_blade':
            shift=int(length>22 and .31<phase<.88)
            row='kmWk' if ahead>4 else 'kWk'
        else:
            row='kWmrsbgk' if u<10 or phase>.77 else 'kWrsbgk'
            if 2<=ahead<9:
                row=['kbk','kbgk','ksbgk','ksbgk','krfbgk','kmrbgyk','kWrsbgk'][ahead-2]
                shift=int(ahead<=5)
        if ahead<=1:row='k' if ahead==0 else 'kWk'
        for v,c in enumerate(row,shift-len(row)//2):put(gx+d*u,v,c)
    if t in (350,356,362,368,373):
        stamp(gx,(-4,-4,'\n'.join(FACE[k])))
    else:stamp(gx,guard)
    return im,[gx+d*length,y]
