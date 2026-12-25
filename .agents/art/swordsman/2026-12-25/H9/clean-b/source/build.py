"""Export five full logical parts, five visible masks, and native RGBA frames."""
import poses
from pixel import OUT, TIMES, SLOTS, GEOM, profile, weapon, hands, visible_parts, save_parts, compose
from body import legs, arm, torso

def draw(t):
    head,eye=profile(t); blade=weapon(t); palm=hands(t)
    lower,band,right,left=legs(t)
    upper=compose(arm(t,'L'),torso(t),arm(t,'R'),palm)
    parts=dict(zip(SLOTS,(head,eye,upper,lower,blade)))
    order=[(4,lower),(3,upper),(4,band),(1,head),(2,eye),(5,blade),(3,palm)]
    frame,masks=visible_parts(parts,order)
    return frame,parts,masks

def build():
    poses.save()
    (OUT/'frames').mkdir(exist_ok=True)
    for t in TIMES:
        frame,parts,masks=draw(t)
        frame.save(OUT/'frames'/f'{t:03}.png');save_parts(t,parts,masks)
    print('Wrote',len(TIMES),'H9 clean-b sample frames')

if __name__=='__main__':build()
