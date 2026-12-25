"""Storage / comparison. Fixtures identify each distinct instance by bag index."""
from collections import Counter
from plates import items, levels, modifiers, slots, rarity, steps, SPEC, unlock

STATS = {'Attack':'攻击','MaxHp':'生命','MaxMp':'MP','Defense':'减伤'}


def item_label(entry):
    key, enhancement = entry
    return items[key]['Name']+(f' +{enhancement}' if enhancement else '')


def stats(entry):
    result=Counter()
    if entry is None: return result
    key, enhancement=entry
    for pair in items[key]['BaseStats'].split('|'):
        k,v=pair.split(':')
        result[k]=int(v)
    if items[key]['Slot']=='weapon':
        result['Attack']+=sum(int(s['AttackBonus']) for s in steps[:enhancement])
    return result


def values(nums):
    return '    '.join(label+f' {nums[tag]:+}'+('%' if tag=='Defense' else '')
                       for tag,label in STATS.items() if nums[tag])


def effect(key):
    lines=[]
    for tag in filter(None,items[key]['EffectIds'].split('|')):
        row=modifiers[tag]
        amount=row['Value']
        cond=row['Condition']
        lines.append({
          'RestoreMp':(f'生命 ≥ {cond[8:]}% 时，' if cond else '')+f'普攻回蓝 +{amount}',
          'RefundCooldownMs':f'追斩命中返冷却 {amount} ms',
          'EmpowerNextBreakPercent':f'精准格挡后，下次破势伤害 +{amount}%',
          'CooldownReductionPercent':f'冷却 -{amount}%',
          'DamageTakenPercent':f'承伤 +{amount}%'
        }[row['Operation']])
    return '；'.join(lines) or '无额外规则效果'


def build(lv,equipped):
    out=Counter()
    for key,n in equipped:
        out.update(stats((key,n)))
        for tag in filter(None,items[key]['EffectIds'].split('|')):
            rule=modifiers[tag]
            stat=rule['Operation']
            if rule['Condition']: stat+='High'
            out[stat]=min(int(rule['Cap']),out[stat]+int(rule['Value']))
    for tag,field in [('MaxHp','BaseHp'),('MaxMp','BaseMp'),('Attack','BaseAttack')]:
        out[tag]+=int(levels[lv][field])
    out['Scale']=out['Attack']/int(levels[1]['BaseAttack'])
    out['CD']=1-out['CooldownReductionPercent']/100
    return out


def rack(p,lv,active,preset):
    for i,letter in enumerate('AB'):
        x=64+164*i
        attr='pressed' if letter==preset else 'normal'
        p.btn(SPEC['presetIds'][i],'预设 '+letter,x,176,156,attr)
        if letter==preset:
            p.mat(x+20,214,116,2,'aqua')
            p.mark('selected',x+16,190)
    p.plate('well',64,228,320,408)
    for i,(slot,name) in enumerate(slots.items()):
        y=240+i*72
        gear=active.get(slot)
        locked=slot=='accessory' and lv<unlock['equipment.accessory']
        p.icon(gear[0] if gear else 'empty_'+slot,76,y)
        p.text(name,152,y+4,60,24,'small','muted')
        if locked: p.mark('lock',338,y+20)
        p.text(item_label(gear) if gear else 'Lv.2 解锁' if locked else '未装备',152,y+28,184,28,
               'body',items[gear[0]]['Rarity'] if gear else 'disabled')
    p.separator(80,534,288)
    b=build(lv,active.values())
    pairs=[('生命',str(b['MaxHp'])),('MP',str(b['MaxMp'])),('攻击',f"×{b['Scale']:.2f}"),
           ('冷却',f"×{b['CD']:.2f}"),('减伤',f"{b['Defense']}%"),('额外承伤',f"{b['DamageTakenPercent']}%")]
    for i,(k,v) in enumerate(pairs):
        p.keyval(k,v,80+(i%2)*156,544+(i//2)*28,132,24,'text','small')


def bag(p,inventory,worn,selected,lv):
    count=len(inventory)
    p.text('背包',400,176,112,32,'heading')
    p.text('已满    20 / 20' if count==20 else f'{count} / 20',560,176,224,32,
           'body','danger' if count==20 else 'aqua','right')
    per=SPEC['pageSize']
    page=(selected or 0)//per
    pages=(count+per-1)//per
    for i in range(page*per,min(count,(page+1)*per)):
        y=216+72*(i%per)
        key,n=inventory[i]
        item=items[key]
        picked=i==selected
        p.target('item_'+str(i),400,y,384,64,'selected' if picked else 'normal')
        p.put('button-hover' if picked else 'well',400,y,384,64)
        if picked: p.mat(460,y+6,316,52,'blue')
        p.icon(key,404,y)
        if picked: p.mark('selected',476,y+24)
        p.text(item_label(inventory[i]),500,y+6,178,28,'body',item['Rarity'])
        p.text(slots[item['Slot']]+'   ·   '+rarity[item['Rarity']],500,y+34,172,24,'small','muted')
        if i in worn:
            p.text('已装备',678,y,90,64,'small','success','right')
        elif lv<int(item['RequiredLevel']):
            p.mark('lock',734,y+20)
        elif picked:
            p.text('已选',678,y,90,64,'small','aqua','right')
    if count==0:
        p.plate('well',400,216,384,356)
        p.text('暂时没有装备',420,340,344,44,'heading','text','center')
        p.text('通关试炼或到工坊制作装备。',420,392,344,32,'body','muted','center')
    elif pages<2:
        p.text('已穿戴的装备也占用背包位置。',400,592,384,44,'small','muted','center')
    if pages>=2:
        p.btn('prev','上一页',400,592,132,'normal' if page else 'disabled')
        p.text(f'{page+1} / {pages}',540,592,104,44,'body','text','center')
        p.btn('next','下一页',652,592,132,'normal' if page+1<pages else 'disabled')


def compare_card(p,entry,slot,y,tag):
    p.plate('well',800,y,416,132)
    p.icon(entry[0] if entry else 'empty_'+slot,820,y+16)
    p.text(tag,900,y+14,76,28,'small','muted')
    if not entry:
        p.text('未装备',980,y+14,210,28)
        p.text('该槽位暂时为空。',900,y+50,286,28,'body','muted')
        return
    key,n=entry
    p.text(item_label(entry),980,y+14,210,28,'body',items[key]['Rarity'])
    p.text(values(stats(entry)),900,y+50,290,28)
    p.text(effect(key),820,y+88,376,28,'body','danger' if 'reckless' in key else 'muted')


def storage(p,inventory,worn,selected,lv=3,xp=0,preset='A'):
    p.header('仓库与装备架',lv,xp)
    active={items[inventory[i][0]]['Slot']:inventory[i] for i in worn}
    assert len(active)==len(worn) and len(inventory)<=20
    rack(p,lv,active,preset)
    bag(p,inventory,worn,selected,lv)
    p.text('装备对比',800,176,180,32,'heading')
    if selected is None:
        p.plate('well',800,216,416,356)
        p.text('选择背包里的装备进行对比。',820,378,376,32,'body','muted','center')
        p.btn('equip','装备',800,592,416,'disabled')
        return
    entry=inventory[selected]
    key,n=entry
    item=items[key]
    slot=item['Slot']
    p.text(f"{slots[slot]}    /    Lv.{item['RequiredLevel']}",992,176,224,32,'body','muted','right')
    equipped=selected in worn
    current=active.get(slot)
    compare_card(p,current,slot,216,'穿戴中')
    if equipped:
        b=build(lv,active.values())
        p.plate('well',800,356,416,132)
        p.text('预设 '+preset+' 的附加效果',820,368,376,28,'body','brass')
        p.keyval('普攻回蓝',f"+{b['RestoreMp']}    生命 ≥ 70% 时额外 +{b['RestoreMpHigh']}",820,400,376,24,'text','small')
        p.keyval('追斩命中返冷却',f"{b['RefundCooldownMs']} ms",820,426,376,24,'text','small')
        p.keyval('精准格挡后，下次破势伤害',f"+{b['EmpowerNextBreakPercent']}%",820,452,376,24,'text','small')
    else:
        compare_card(p,entry,slot,356,'已选')
    delta=stats(None if equipped else entry)
    delta.subtract(stats(current))
    caption=('卸下后' if equipped else '装备后')+'    '+(values(delta) or '基础属性不变')
    p.text(caption,800,502,416,28,'body','brass')
    disabled=lv<int(item['RequiredLevel'])
    if disabled: hint=f"需要 Lv.{item['RequiredLevel']} 才能装备"
    elif equipped: hint='卸下后，装备仍保留在背包中。'
    elif current: hint='替换后，原装备仍保留在背包中。'
    else: hint=f'将装备到预设 {preset}。'
    p.text(hint,800,542,416,28,'small','danger' if disabled else 'muted')
    weapon=slot=='weapon'
    p.btn('unequip' if equipped else 'equip','卸下' if equipped else '装备',800,592,200 if weapon else 416,
          'disabled' if disabled else 'focus')
    if weapon:
        p.btn('enhance','强化详情' if n<3 else '已达 +3',1016,592,200,'normal' if n<3 else 'disabled')
