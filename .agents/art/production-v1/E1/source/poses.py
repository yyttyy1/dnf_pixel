"""Key drawings in integer pixels. ms are local holds, movement belongs to EnemyBrain."""
from guard import BASE

clips={}
def add(clip,ms,head=(61,54,0,-3),hip=(64,90),far=(51,0,48,101),near=(78,0,73,101),
        back=(39,91),front=(84,95),eye='open',shoulder=None):
    x,y,r,_=head; hx,hy=hip
    def leg(a,g):
        u,up,k,v=a
        return (u,g-up),(k,v)
    def arm(s,f):
        return s,((s[0]+f[0])//2+6,(s[1]+f[1])//2+3),f
    far_arm=arm((x-12,y+19),back)
    near_arm=arm(shoulder or ((x+hx)//2+19,y+19-r),front)
    clips.setdefault(clip,[]).append((ms,(head,hip,leg(far,115),leg(near,116),far_arm,near_arm,eye)))

clips['idle']=[(240,BASE)]
add('idle',170,(61,53,0,-1),back=(39,90),front=(84,94))
add('idle',180,(61,52,0,1),back=(39,89),front=(83,93))
add('idle',140,(61,53,0,-2),back=(39,90),front=(84,94))
add('idle',80,(61,54,0,-4),eye='pin')
add('idle',150,(61,55,0,-5),back=(39,92),front=(83,95))

# 8 x 80 ms; contact shifts +7/+8 to offset the simulation's 92 px/s to the left.
walk=[(49,0,48,101),(56,0,51,102),(64,0,58,101),(71,0,64,100),
      (78,0,71,101),(80,6,66,99),(68,11,56,96),(56,7,47,97)]
for i in range(8):
    up=[0,2,0,-2][i%4]; a=[0,1,4,7,8,7,4,1][i]
    add('move',80,(59,54+up,1,(0,2,3,1)[i%4]),(64,90+up),walk[i],walk[(i+4)%8],
        (49-2*a,90+up-a),(67+3*a,89+up+a//2))

# Lock occurs immediately on entering Warning. Lean back, then lower the prow.
add('warning',100,(60,52,1,1),front=(79,91),back=(36,87),eye='flare')
add('warning',130,(64,54,2,-2),(68,91),back=(39,87),front=(87,89))
add('warning',170,(67,59,3,-4),(71,93),(51,0,50,103),(83,0,78,103),(43,90),(91,91))
add('warning',200,(64,63,5,-3),(71,95),(51,0,48,105),(85,0,76,103),(43,95),(91,89),'pin')
add('warning',180,(60,65,6,-2),(70,95),(51,0,46,105),(85,0,75,103),(41,95),(87,87),'pin')
add('warning',120,(56,66,7,0),(69,95),(51,0,45,104),(85,0,74,103),(41,95),(82,87),'flare')

# Two quick strides; on consecutive planted samples a foot moves +26 px / 50 ms.
run=[(52,0,46,99),(78,0,65,102),(91,10,74,98),(81,18,67,97),(56,10,48,96)]
for i in range(10):
    j=i%5; dy=[0,2,-3,0,-3][j]; a=[0,2,4,3,1][j]
    add('active',50,(46+(i==0)*3,65+dy,7,[1,0,-2,0,2][j]),(66,90+dy),run[j],run[(j+3)%5],
        (35+4*a,91+dy),(100-4*a,78+dy+4*a),'flare',(76,73+dy))
add('recover',80,(43,64,6,0),(61,91),(47,0,41,102),(82,0,68,102),(32,94),(73,88),'flare')
add('recover',110,(42,68,6,4),(58,95),(47,0,41,104),(80,0,66,103),(31,97),(67,98),'pin')
add('recover',170,(46,66,4,5),(59,94),(47,0,43,103),(78,0,67,103),(33,96),(70,100),'pin')
add('recover',230,(52,61,2,1),(61,92),(47,0,44,102),(78,0,70,102),(35,94),(75,99))
add('recover',170,(55,60,2,-4),(62,92),(47,0,45,102),(78,0,72,101),(36,94),(78,99))
add('recover',140,(58,57,1,-6),(63,91),(50,3,46,100),(78,0,72,101),(38,92),(81,97))
add('recover',110,(61,53,0,-2),back=(39,90),front=(83,94))
clips['recover'].append((90,BASE))

# Flash sample; does not introduce a new state. Interrupted and death override it.
add('hit',60,(66,51,-2,2),back=(40,88),front=(87,92),eye='shut')
add('hit',80,(64,52,-1,1),back=(40,90),front=(86,94),eye='pin')
add('hit',90,(62,54,0,-2),back=(39,92),front=(85,95))
clips['hit'].append((90,BASE))

add('stagger',70,(69,51,-4,-4),(66,90),back=(37,79),front=(94,83),eye='shut')
add('stagger',70,(74,51,-6,0),(68,90),back=(44,73),front=(99,80),eye='shut')
add('stagger',100,(71,54,-4,4),(69,92),back=(40,83),front=(97,92),eye='pin')
add('stagger',150,(62,61,1,2),(66,94),back=(38,94),front=(90,101),eye='shut')
add('stagger',230,(57,68,4,-2),(64,96),back=(39,103),front=(84,107),eye='shut')
add('stagger',190,(58,66,3,-4),(64,95),back=(39,101),front=(84,105),eye='pin')
add('stagger',130,(59,62,2,-5),(64,93),back=(39,98),front=(84,102),eye='pin')
add('stagger',100,(60,57,1,-3),back=(39,94),front=(84,97))
clips['stagger'].append((60,BASE))
clips['death']=[(80,clips['stagger'][1][1]),(90,clips['stagger'][3][1])]
add('death',90,(53,72,5,-4),(65,99),(48,0,44,107),(84,0,73,108),(33,102),(83,108),'off')
add('death',160,(45,88,6,2),(69,101),(48,0,45,106),(88,0,74,106),(33,100),(88,108),'off',(72,93))
add('death',180,(42,95,3,-2),(69,101),(48,0,45,106),(88,0,74,106),(33,100),(88,108),'off',(70,98))
