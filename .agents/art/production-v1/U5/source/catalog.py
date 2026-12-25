"""Read the live catalog without creating a profile or touching user settings."""
import json
import re
from art import ROOT

SCRIPTS = ROOT/'Assets/Scripts'
SRC = SCRIPTS/'Input'
def cs(name):
    return (SRC/f'{name}.cs').read_text(encoding='utf-8-sig')

keys = cs('InputKey')
ALL = re.findall(r'InputKey\.(\w+)',keys.split('[] All = {')[1].split('};')[0])
LABEL = {k:k.removeprefix('Digit') for k in ALL}
LABEL.update({k:json.loads(value) for k,value in re.findall(
    r'case InputKey\.(\w+): return (".*?");', keys)})
rows = re.findall(r'new InputActionDefinition\(InputActionId\.(\w+), "([^"]+)", "([^"]+)", InputKey\.(\w+), (true|false), "([^"]+)"\)',cs('InputActionCatalog'))
TABLE = {aid:dict(id=uid, label=label, group=group, key=key) for aid,uid,label,key,listed,group in rows if listed=='true'}
RESERVED = {key for _,_,_,key,listed,_ in rows if listed=='false'}
DEFAULT = {aid:row['key'] for aid,row in TABLE.items()}
assert len(rows)==23 and len(TABLE)==14 and len(ALL)==80 and len(LABEL)==81
assert RESERVED == set('FGH')|{'Digit'+n for n in '123456'}
LONG = DEFAULT | dict(BasicAttack='LeftShift', Jump='Space', Chase='LeftAlt', Break='PageUp', Guard='PageDown',
                      Interact='RightShift', Pause='RightControl', Retry='LeftControl', Mute='Backspace', QuickSave='Enter')
# Same two actions before and after the conflict, for an auditable comparison.
TARGET, OWNER = 'Retry','Interact'
SWAP = LONG | {TARGET:LONG[OWNER],OWNER:LONG[TARGET]}
OVERWRITE = LONG | {TARGET:LONG[OWNER],OWNER:'None'}
for bindings in [DEFAULT,LONG,SWAP,OVERWRITE]:
    assigned = [k for k in bindings.values() if k!='None']
    assert len(set(assigned))==len(assigned) and not RESERVED.intersection(assigned)
    assert set(assigned)<=set(ALL) and bindings.keys()==TABLE.keys()
    assert all(k!='Escape' or k==DEFAULT[a] for a,k in bindings.items())

OVERLAY = cs('KeyBindingOverlay')
def literal(fragment, source=OVERLAY):
    return next(s for s in re.findall(r'"([^"\n]+)"',source) if fragment in s)

loaded = literal('已读取本机',cs('InputSettingsStore'))
saved = literal('键位已生效并保存到',cs('InputRouter'))
failed = literal('键位已在本局生效',cs('InputRouter'))+'UnauthorizedAccessException'
capture = literal('正在录入').replace('{InputActionCatalog.Get(captureAction).DisplayName}','{}')
target, owner = TABLE[TARGET]['label'],TABLE[OWNER]['label']
new_key = LABEL[LONG[OWNER]]
first = f'「{target}」已改为 {new_key}；'
overwrite = first + f'已覆盖「{owner}」，旧动作变为未绑定。'
FLOW = {
    'default': (DEFAULT,'BasicAttack','keyboard',[loaded]),
    'rebound': (LONG,OWNER,'saved',[f'「{owner}」已改为 {new_key}。'+saved]),
    'waiting': (LONG,TARGET,'record',[capture.format(target)]),
    'cancelled': (LONG,TARGET,'keyboard',[literal('已取消本次录入')]),
    'reserved': (LONG,TARGET,'lock',[literal('是后续技能槽')]),
    'swapped': (SWAP,TARGET,'saved',[first+f'已与「{owner}」交换。'+saved]),
    'overwritten': (OVERWRITE,TARGET,'saved',[overwrite+saved]),
    'write-failed': (OVERWRITE,TARGET,'alert',[overwrite,failed]),
    'restored': (DEFAULT,'restore','saved',[literal('已恢复方向键')]),
    'restore-failed': (DEFAULT,'restore','alert',[failed]),
}
