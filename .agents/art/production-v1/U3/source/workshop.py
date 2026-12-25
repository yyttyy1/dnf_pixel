"""One workshop view, including the weapon instance passed by the storage UI."""
from plates import items, steps, data, unlock
from storage import stats, item_label

recipes=data('Recipe')


def costs(row):
    assert int(row['GoldCost'])==0
    return [(k,int(v)) for k,v in (s.split(':') for s in row['MaterialCosts'].split('|'))]


def recipe_state(row,lv,counts,completed,bag_size):
    if not int(row['Repeatable']) and row['Id'] in completed:
        return '仅可制作一次','已制作','muted'
    if lv<unlock.get(row['UnlockFlag'],1):
        return f"Lv.{unlock[row['UnlockFlag']]} 开放",'未解锁','disabled'
    for k,q in costs(row):
        if counts.get(k,0)<q:
            return f"还差 {q} 份{items[k]['Name']}",'材料不足','danger'
    if bag_size>=20: return '需要 1 个空位','背包已满','danger'
    level=int(items[row['OutputItem']]['RequiredLevel'])
    if lv<level: return f'需要 Lv.{level}','未解锁','disabled'
    return '材料齐全','制作','success'


def diagrams(p,lv,counts,completed,bag_size):
    p.text('制作配方',400,176,196,32,'heading')
    p.text('每张限做一次',596,176,188,32,'small','muted','right')
    for i,row in enumerate(recipes):
        y=216+i*142
        key=row['OutputItem']
        note,label,color=recipe_state(row,lv,counts,completed,bag_size)
        p.plate('well',400,y,384,136)
        p.icon(key,412,y+12)
        p.text(items[key]['Name'],488,y+12,278,32,'heading',items[key]['Rarity'])
        cost='   '.join(f"{items[k]['Name']} ×{q}" for k,q in costs(row))
        p.text(cost,488,y+46,278,28,'body')
        p.text(note,416,y+80,188,44,'small',color)
        p.btn('craft.'+row['Id'],label,612,y+80,156,
              'disabled' if label!='制作' else 'focus' if i==0 else 'normal')


def supplies(p,counts,bag_size,feedback,warning):
    p.text('持有材料',64,176,144,32,'heading')
    p.text(f'背包  {bag_size} / 20',208,176,176,32,'body','danger' if bag_size==20 else 'aqua','right')
    p.plate('well',64,216,320,316)
    materials=[k for k,v in items.items() if v['Kind']=='material']
    for i,k in enumerate(materials):
        y=232+i*72
        p.icon(k,80,y)
        p.text(items[k]['Name'],156,y+4,210,28,'body',items[k]['Rarity'])
        q=counts.get(k,0)
        p.text(f'× {q}',156,y+30,210,28,'body','text' if q else 'muted','right')
    p.separator(68,550,312)
    for i,line in enumerate(feedback):
        p.text(line,68,564+i*32,312,28,'body',('danger' if warning else 'success') if not i else 'muted')


def strengthen(p,weapon,counts,can_focus):
    p.text('武器强化',800,176,220,32,'heading')
    p.text('最高 +3',1020,176,196,32,'small','muted','right')
    p.plate('well',800,216,416,420)
    if weapon is None:
        p.icon('empty_weapon',820,236)
        p.text('当前未装备武器',900,236,280,64,'heading','muted')
        p.text('到仓库选一把武器后再来。',820,348,376,32)
        p.btn('upgrade','未选择武器',820,572,376,'disabled')
        return
    key,n=weapon
    attack=stats(weapon)['Attack']
    p.icon(key,820,236)
    p.text(item_label(weapon),900,236,292,32,'heading',items[key]['Rarity'])
    p.separator(820,312,376)
    if n==3:
        p.text(f'武器攻击 +{attack}',900,272,290,28)
        p.text('这把武器已经达到强化上限。',820,368,376,32)
        p.btn('upgrade','已达 +3',820,572,376,'disabled')
        return
    step=steps[n]
    chance=round(float(step['SuccessChance'])*100)
    p.text(f"武器攻击   +{attack}  →  +{attack+int(step['AttackBonus'])}",900,272,290,28)
    enough=True
    for i,(k,qty) in enumerate(costs(step)):
        y=328+i*72
        got=counts.get(k,0)
        enough &= got>=qty
        p.icon(k,820,y)
        p.text(items[k]['Name'],896,y+4,300,28)
        p.text(f'持有 {got}   /   需要 {qty}',896,y+32,300,24,'small','success' if got>=qty else 'danger','right')
    p.keyval(f'强化   +{n} → +{n+1}',f'成功率 {chance}%',820,480,376,32,'brass')
    p.text('本次必成，消耗上列材料。' if chance==100 else '失败只扣本次材料，装备保留原等级。',820,518,376,28,
           'body','muted' if chance==100 else 'danger')
    p.btn('upgrade',f'强化至 +{n+1}' if enough else '材料不足',820,572,376,
          'disabled' if not enough else 'focus' if can_focus else 'normal')


def workshop(p,lv,counts,completed,bag_size,weapon,feedback,warning=False):
    p.header('暮铃工坊',lv)
    supplies(p,counts,bag_size,feedback,warning)
    diagrams(p,lv,counts,completed,bag_size)
    strengthen(p,weapon,counts,p.targets['craft.tempered_blade']['state']!='focus')
