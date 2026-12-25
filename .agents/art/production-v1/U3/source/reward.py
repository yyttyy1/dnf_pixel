"""Preview actual grants. Never roll or grant in the UI."""
from plates import SPEC, items, data

rooms={int(d['Layer']):d for d in data('DungeonRoom')}
drops=data('DropTable')


def earned(lv,roll):
    rows=[r for r in drops if int(r['Room'])==lv]
    assert all(r['FirstClearOnly']=='1' for r in rows)
    xp=next(r['Quantity'] for r in rows if r['EntryKind']=='xp')
    fixed=[r for r in rows if r['EntryKind']=='item' and r['Guarantee']=='1']
    pick=next(r for r in rows if r['Guarantee']=='0' and r['Entry']==roll)
    return xp,fixed+[pick]


def grant(p,row,x,y,w):
    k=row['Entry']
    p.plate('well',x,y,w,96)
    p.icon(k,x+12,y+16)
    p.text('保底' if row['Guarantee']=='1' else '随机掉落',x+88,y+16,w-100,28,'small','brass')
    p.text(items[k]['Name'],x+88,y+46,w-144,28,'body',items[k]['Rarity'])
    p.text('×'+row['Quantity'],x+w-52,y+46,36,28,'body','text','right')


def strip(p,roll):
    # First room advances after 850 ms. Show no blocking or clickable reward window.
    xp,grants=earned(1,roll)
    p.plate('panel',228,116,824,216)
    p.text('巡山偶教学 · 首通',256,144,312,44,'heading','brass')
    p.text('经验 +'+xp,570,144,212,44,'body','success','right')
    p.text('Lv.1  →  Lv.2',800,144,224,44,'heading','aqua','right')
    for i,item in enumerate(grants): grant(p,item,256+260*i,208,248)


def reward(p,lv,mode,roll=None):
    if mode=='strip': return strip(p,roll)
    p.plate('panel',*SPEC['reward'])
    p.mark('bell-clasp',256,162)
    title={'first':'首通奖励','repeat':'再次通关','full':'奖励尚未提交','write':'奖励尚未提交'}[mode]
    p.text(title,320,164,336,44,'title','brass')
    p.text(f"第 {lv} 层    /    {rooms[lv]['Name']}",660,164,364,44,'body','muted','right')
    p.separator(260,220,760)
    if mode=='first':
        xp,grants=earned(lv,roll)
        p.text('经验 +'+xp,256,240,260,44,'heading','success')
        p.text(f'Lv.{lv}   →   Lv.{lv+1}',520,240,252,44,'heading','aqua','center')
        p.text('奖励已保存',780,240,244,44,'body','muted','right')
        assert len(grants)==2
        for i,item in enumerate(grants): grant(p,item,256+392*i,300,376)
        if lv==2:
            p.text('深处石门尚未开启',256,416,768,32,'heading','brass')
            p.text('回镇制作暮铁长剑并强化到 +1，即可进入第三层。',256,456,768,28)
        else:
            p.text('三层试炼完成',256,420,768,44,'heading','brass','center')
    elif mode=='repeat':
        p.plate('well',256,260,768,188)
        p.text('该层首通奖励已经领取',288,304,704,44,'heading','text','center')
        p.text('本次没有新增经验、材料或装备。',288,364,704,32,'body','muted','center')
    else:
        blocked='背包已满；整次结算未写档，请留出装备位' if mode=='full' else '保存失败，未发放本次奖励。'
        p.plate('well',256,252,768,164)
        p.text(blocked,280,276,720,40,'heading','danger','center')
        p.text('重试同一次结算不会重复领取奖励。',280,340,720,32,'body','text','center')
        p.text('选择放弃后，本次奖励不会入账。',256,438,768,32,'body','muted','center')
        p.btn('retryReward','重试本次结算  [右Shift]',256,512,376,'focus')
        p.btn('abandon','放弃本次奖励并回镇',648,512,376,'danger')
        return
    p.btn('settings','按键设置',256,512,168)
    p.btn('return','保存并返回城镇',748,512,276,'focus')
