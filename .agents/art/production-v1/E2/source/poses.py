"""All timestamps are relative to each state; only 'attack' combines three states."""
clips={}


def pose(clip,d,label,body=(64,83),head=(60,62),far=(40,93),elbow=(86,91),hand=(70,98),**kw):
    clips.setdefault(clip,[]).append((d,label,dict(body=body,head=head,far=far,elbow=elbow,hand=hand,**kw)))


pose('idle',240,'watch')
pose('idle',160,'inhale',(64,82),(60,61),(40,92),(86,91),(70,98),swing=-1,pack=1)
pose('idle',210,'peak',(64,81),(60,59),(40,91),(86,89),(69,96),bend=1)
pose('idle',180,'exhale',(64,82),(60,60),(40,92),(86,90),(69,97),pack=-1,swing=2)
pose('idle',80,'blink',eyes='shut',swing=1)
pose('idle',165,'low',(64,84),(60,63),(40,94),(86,92),(70,99),bend=-1)
pose('idle',165,'settle',(64,83),(60,63),(40,93),(86,91),(70,98),swing=-1)

# 78 px/s * 80 ms = 6.24 px. Ground contact foot traverses 25 px before toe-off.
for i,(fx,fy,nx,ny,dy,sway) in enumerate([
    (-14,0,14,0,1,-6),(-8,0,9,4,2,-4),(-2,0,4,7,0,0),(4,0,-3,5,-2,4),
    (11,0,-11,0,1,6),(6,4,-5,0,2,4),(1,7,1,0,0,0),(-6,5,7,0,-2,-4)]):
    pose('move',80,['plant','weight','pass','rise'][i%4]+str(i//4),(64,83+dy),(59,62+dy),
         (43-sway,92+dy),(85+sway,90+dy),(70+sway*2,97+dy-abs(sway)//2),
         feet=((63+fx,116-fy),(65+nx,116-ny)),swing=sway//2,bend=dy,pack=(1 if i%2==1 else -1))


def carry(d,label,body,head,far,elbow,rock,**kw):
    pose('attack',d,label,body,head,far,elbow,(rock[0]+6,rock[1]+7),rock=rock,eyes='aim',**kw)


pose('attack',45,'lock',(65,85),(62,63),(39,90),(90,92),(80,99),eyes='aim',swing=-2)
pose('attack',45,'reach',(66,87),(63,65),(37,86),(93,94),(98,82),eyes='aim',pack=-2)
carry(45,'grip',(67,88),(63,67),(37,83),(95,94),(94,67),swing=-3)
carry(45,'draw',(68,86),(63,65),(36,81),(99,86),(97,56),swing=-2)
carry(50,'lift',(68,83),(62,63),(34,77),(99,72),(94,42),bend=-2)
carry(55,'cock',(67,80),(60,61),(34,76),(93,58),(83,29),swing=2,bend=-4)
carry(55,'hold',(66,80),(59,61),(33,75),(90,55),(77,26),swing=1,bend=-5)
carry(40,'drive',(64,80),(56,62),(33,78),(77,54),(59,26),bend=1)
carry(40,'snap',(60,82),(53,64),(35,85),(63,57),(39,33),swing=3,bend=3)
carry(30,'last grip',(58,84),(52,66),(37,89),(52,64),(27,43),swing=5,bend=4)
pose('attack',40,'release',(57,85),(51,68),(39,90),(49,65),(33,50),openhand=True,eyes='aim',swing=6,bend=4)
pose('attack',50,'follow',(56,87),(49,70),(42,94),(47,73),(27,65),openhand=True,eyes='aim',swing=7,bend=4,pack=-3)
pose('attack',65,'through',(55,89),(47,71),(47,97),(45,84),(26,82),openhand=True,eyes='aim',swing=4,bend=5,pack=-4)
pose('attack',70,'brace',(55,90),(46,72),(52,98),(47,92),(31,95),openhand=True,eyes='aim',swing=2,bend=3,pack=-3)
land=((56,89),(47,70),(53,97),(49,94),(35,99))
pose('attack',75,'track',*land,swing=-1,bend=1,pack=-2)
pose('attack',1,'contact',*land,swing=-2,bend=0,pack=-1,eyes='shut')
pose('attack',55,'low',*land,swing=-2,bend=-1,pack=-1,eyes='shut')
pose('attack',65,'rise',(57,87),(50,67),(49,97),(56,97),(40,100),bend=-2)
pose('attack',75,'retract',(59,85),(54,63),(43,95),(67,97),(49,101),swing=1,bend=-2)
pose('attack',80,'lift chin',(62,82),(59,60),(39,92),(80,93),(63,98),swing=2,pack=1)
pose('attack',75,'ready')

pose('hurt',50,'recoil',(68,82),(70,59),(45,85),(89,86),(79,98),eyes='shut',swing=-4,bend=-3)
pose('hurt',80,'rock',(70,82),(75,61),(48,83),(90,84),(95,96),eyes='dazed',swing=-5,bend=-4)
pose('hurt',80,'dip',(67,87),(66,67),(44,95),(89,93),(79,99),eyes='shut',swing=5,bend=4)
pose('hurt',65,'restore',(65,84),(62,64),(42,94),(87,91),(75,99),swing=2)
pose('hurt',45,'ready')

pose('stagger',75,'broken',(69,81),(72,56),(44,72),(85,68),(97,57),eyes='dazed',swing=-7,bend=-4,openhand=True)
pose('stagger',95,'fall',(65,89),(63,70),(39,90),(87,93),(84,106),eyes='shut',swing=4,openhand=True)
pose('stagger',160,'fold',(60,94),(51,83),(38,108),(80,101),(68,109),eyes='dazed',swing=3,bend=6)
pose('stagger',160,'lurch',(59,93),(47,80),(37,108),(79,102),(66,108),eyes='dazed',swing=4,bend=5)
pose('stagger',160,'hang',(61,94),(53,82),(39,108),(81,103),(69,109),eyes='shut',swing=1,bend=5)
pose('stagger',110,'shake',(62,91),(56,75),(38,104),(84,101),(74,108),eyes='dazed',swing=-4,bend=-3)
pose('stagger',80,'rise',(64,87),(59,66),(39,98),(85,96),(72,104),swing=3,pack=1)
pose('stagger',60,'ready')

pose('death',60,'last recoil',(69,81),(71,58),(44,85),(89,86),(86,98),eyes='shut',bend=-3)
pose('death',70,'slump',(63,90),(57,72),(40,99),(84,95),(77,106),eyes='shut',bend=3)
pose('death',85,'go dark',(60,95),(47,87),(36,108),(80,100),(69,109),eyes='dead',bend=6)
pose('death',105,'collapse',(59,98),(40,95),(29,109),(80,102),(66,109),eyes='dead',bend=8,pack=-2)
pose('death',90,'disassemble',(59,98),(38,95),(28,109),(79,103),(65,109),eyes='dead',bend=8,pack=-2)
pose('death',70,'vanish',(59,98),(38,95),(28,109),(79,103),(65,109),eyes='dead',bend=8,pack=-2)
