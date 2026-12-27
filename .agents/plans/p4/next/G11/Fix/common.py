"""G11 rerun against the J30 Fix tree. Import only pinned validation drivers."""
import hashlib, importlib.util, sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE = HERE.parent
WORK = HERE.parents[4]/'tmp/p4-g11-fix'
SRC = WORK.parent/'p4-j30-fix'
PIN = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
COMPILED = '47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'
ORIGINAL = '0665251194c99aee739738b77f6794579f01ec33a9a6053f0d9f2904a5a9005f'

def load(path):
    spec = importlib.util.spec_from_file_location('base_'+path.stem,path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def pin_original():
    file = BASE/'evidence.sha256'
    if hashlib.sha256(file.read_bytes()).hexdigest()!=ORIGINAL: raise ValueError(file)
    for line in file.read_text().splitlines():
        h,k = line.split('  ',1)
        if hashlib.sha256((BASE/k).read_bytes()).hexdigest()!=h: raise ValueError(k)

pin_original()
driver=load(BASE/'run.py')
driver.SRC=driver.j31.SRC=SRC
driver.j31.PIN,driver.j31.COMPILED=PIN,COMPILED
need,sha,text,write = driver.need, driver.sha, driver.text, driver.write
sys.modules['run']=driver
original=load(BASE/'verify.py')

def frozen():
    pin_original()
    need(SRC.resolve()==SRC,'redirected J30 Fix')
    rows=driver.frozen()
    need(rows['Project/Assets/Campaign/Runtime/Adventure/ExpeditionSettlement.cs']==
         '78763188d3a0b7b3d632baed345dc26533638a22c19580b0361dab440de17793','settlement not fixed')
    return rows
