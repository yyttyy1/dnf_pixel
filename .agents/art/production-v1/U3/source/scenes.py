"""Fixtures for still layouts. No save game or player state is read or written."""
from storage import storage
from workshop import workshop
from reward import reward

OLD=('worn_sword',0)
SWORD=('tempered_blade',0)
NORMAL=[OLD,('windstep_boots',0),('scout_jacket',0),SWORD]
FULL=NORMAL+[
    ('reckless_boots',0), ('watch_charm',0), ('echo_charm',0),('watchman_blade',3),
    ('duelist_charm',0),('gatebreaker_edge',3),('ashguard_mail',0),('scout_jacket',0),
    ('worn_sword',1),('watchman_blade',0),('tempered_blade',2),('duelist_charm',0),
    ('echo_charm',0),('windstep_boots',0),('reckless_boots',0),('watchman_blade',3)]
OWN=[9,10,4,6]
RICH=dict(iron_ore=3,ash_wood=2,bell_cord=1)
CRAFTED=['tempered_blade']


def scenes():
    yield 'storage','换装对比',storage,(NORMAL,[0,1,2],3)
    yield 'starter','新档 · 饰品未解锁',storage,([OLD],[0],0,1)
    yield 'empty','空背包 · 空预设',storage,([],[],None,2,0,'B')
    yield 'locked','等级不足',storage,([OLD,('gatebreaker_edge',0)],[0],1,3)
    for i,n in enumerate([4,9,14,19]):
        yield f'full-{i+1}',f'满包 · 第 {i+1} 页',storage,(FULL,OWN,n,10,0,'B')
    yield 'trade','战靴 · 利弊',storage,(FULL,[0,1,2,6],4,7,223,'A')
    yield 'charm','饰品 · 高血回蓝',storage,(FULL,[0,1,2,8],6,7,223,'A')
    yield 'workshop','工坊 · 配方',workshop,(3,RICH,[],3,OLD,['已解锁暮铁长剑图纸','可制作 1 次，成品放入背包。'])
    yield 'craft','制作完成',workshop,(3,dict(iron_ore=1,ash_wood=1,bell_cord=1),CRAFTED,4,OLD,
        ['制作完成：暮铁长剑','已放入背包，到仓库可装备。'])
    yield 'upgrade','必成 · +0 → +1',workshop,(3,dict(iron_ore=1,ash_wood=1,bell_cord=1),CRAFTED,4,SWORD,
        ['已装备暮铁长剑','本次强化必定成功。'])
    yield 'upgraded','强化成功 · 材料不足',workshop,(3,dict(bell_cord=1),CRAFTED,4,('tempered_blade',1),
        ['强化成功：暮铁长剑 +1','第三层的石门已开启。'])
    yield 'failed','强化失败 · 保留原级',workshop,(4,{},[],4,('watchman_blade',1),
        ['强化失败，已消耗本次材料。','巡林人短刃仍为 +1。'],True)
    yield 'cap','满级 · 极值',workshop,(10,dict(iron_ore=2147483647,ash_wood=2,gate_shard=2),[],20,('watchman_blade',3),
        ['背包已满，未扣除任何资源。','制作需要 1 个空位。'],True)
    yield 'risk','+2 → +3 · 50%',workshop,(7,dict(iron_ore=2,gate_shard=1),[],20,('watchman_blade',2),
        ['强化不占新位置。','请核对成功率和消耗。'])
    yield 'short','不足 · 不扣材料',workshop,(2,dict(iron_ore=3,bell_cord=1),[],2,OLD,
        ['强化材料不足','装备与材料均未变化。'],True)
    yield 'no-weapon','未装备武器',workshop,(2,dict(iron_ore=3,bell_cord=1),[],2,None,
        ['当前没有穿戴武器。','仓库可选择武器。'],True)
    yield 'first','一层首通 · 自动过房',reward,(1,'strip','windstep_boots')
    yield 'gate','二层首通 · 石门',reward,(2,'first','scout_jacket')
    yield 'clear','三层首通 · 完成',reward,(3,'first','duelist_charm')
    yield 'double','残片 · 两份来源',reward,(3,'first','gate_shard')
    yield 'repeat','重返 · 无新增',reward,(3,'repeat')
    yield 'blocked','满包 · 未提交',reward,(2,'full')
    yield 'retry','保存失败 · 重试',reward,(2,'write')
