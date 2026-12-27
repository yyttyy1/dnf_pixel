"""Optional full source/HUD compilation with P80's frozen compiler input. No Player launch."""
from pathlib import Path
import os, sys, subprocess, tempfile, shutil
sys.dont_write_bytecode = True
from run import TMP, WORK, RT, sha, apply


def main():
    src = TMP/'p4-prep-p80/build-ad63cws_'
    if sha(src/'candidate.sha256') != 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0':
        raise ValueError('P80 source mismatch')
    if sha(src/'compile.rsp') != '48c955e09b65af7d3431bb9edfbe5cef781a7add0e4d532e03ae1937b616034b':
        raise ValueError('P80 compile input mismatch')
    if WORK.resolve()!=WORK: raise ValueError('linked destination')
    WORK.mkdir(exist_ok=True)
    box=Path(tempfile.mkdtemp(prefix='p80-',dir=WORK))
    proj=box/'Project'
    hashes={s[66:]:s[:64] for s in (src/'candidate.sha256').read_text('utf8').splitlines()}
    lines=(src/'compile.rsp').read_text('utf8').splitlines()
    for line in lines:
        if not line.endswith('.cs"'): continue
        p=Path(line.strip('"'))
        rel=p.relative_to(src/'Project')
        dest=proj/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(p,dest)
        if sha(dest)!=hashes[rel.as_posix()]: raise ValueError('stale: '+str(rel))
    changed=apply(proj)
    rsp='\n'.join(lines).replace(src.as_posix(),box.as_posix())
    rsp+='\n-define:P94_LIGHT\n"'+(proj/RT/'Combat/ManaRules.cs').as_posix()+'"\n'
    (box/'p80.rsp').write_text(rsp,encoding='utf8')
    csc=Path(os.environ['ProgramFiles'])/'dotnet/sdk/8.0.408/Roslyn/bincore/csc.dll'
    subprocess.run(['dotnet',str(csc),'@p80.rsp'],cwd=box,check=True)
    print('P80:',len(changed),'changes;',len(list(proj.rglob('*.cs'))),'sources;',box)


if __name__=='__main__':
    main()
