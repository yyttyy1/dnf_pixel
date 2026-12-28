"""Build the fourth Win64 comparison using the same frame cuts as the original book."""
import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'PolishReview'))
import review as book
from review import ROOT, TMP, OLD, SIZE, PAGE, Image, check, digest, load

CASE = TMP/'polish-build/run-polish04'
JOIN = HERE.parent/'PolishJoin04'
CARD = HERE.parent/'PolishCard04/六套伤害数字-负字距对照.png'
TEMPLATE = HERE/'index04.html'
MOVIE = '守晷人完整实录.mp4'
WORK = TMP/'polish-review04'
FROZEN = '08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916'
CARD_SHA = 'e928e3c89b26c5c700d87b4417476f82d49ef7a14f06231c7d47e21fd524f0a3'


def manifest(path):
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    return {name:sha for sha,name in (line.split('  ', 1) for line in lines)}


def design():
    sample = load(TMP/'polish-card04/check.json')['sha256']
    check(sample['card'] == digest(CARD) == CARD_SHA, '字距预览图不匹配')
    check(digest(JOIN/'SHA256SUMS') == FROZEN, '第四版清单不匹配')
    actual = manifest(JOIN/'SHA256SUMS')
    folder = 'overlay/Assets/Campaign/Runtime/Features/report/'
    for src,key in [('ArtDigits.cs', 'after'), ('ArtDigitForms.cs', 'forms')]:
        check(sample[key] == actual[folder+src] == digest(JOIN/folder/src), src)
    check(sample['before'] == digest(HERE.parent/'PolishJoin03'/folder/'ArtDigits.cs'), '调整前字距不符')
    return dict(path=str(CARD.relative_to(ROOT)), sha256=CARD_SHA, source=sample)


def evidence(src):
    film,studio,qa = src
    sources = {film: ['frames.tsv', 'frames.rgb', 'report.json'],
               studio: [f'{mode}/frames.{ext}' for mode in ('no-flash','original-fx') for ext in ('tsv','rgb')],
               qa: ['fresh-'+name+'.png' for _,name in book.MAPPING.values()]}
    for folder,names in sources.items():
        files = manifest(folder/'evidence.sha256')
        for name in ['inputs.json', *names]:
            with (folder/name).open('rb') as f:
                check(hashlib.file_digest(f, 'sha256').hexdigest() == files[name], folder/name)
    return [digest(folder/'evidence.sha256') for folder in src]


def validate(src):
    for d,kind in zip(src, ('film', 'studio', 'qa')):
        check(d.parent == TMP/f'polish-{kind}04', d)
    approved = load(CASE/'validated.json')
    for name in ('polish.sha256', 'raw.sha256', 'digits.json'):
        check(digest(CASE/name) == approved[name], name)
    check(FROZEN == approved['polish.sha256'], '改稿清单不匹配')
    raw = approved['raw.sha256']
    check(raw == load(CASE/'digits.json')['raw'], '数字程序集不匹配')
    check(raw != load(book.FILM/'inputs.json')['raw'], '新版沿用旧包')
    for d in src:
        check(load(d/'inputs.json')['raw'] == raw, f'{d} 采集版本不一致')
    take = src[0]
    movie = load(take/'film/verified.json')
    check(movie['raw'] == raw and movie['frames'] == 1676 and movie['start'] == 20
          and movie['sha256'] == digest(take/'film/battle.mp4'), '第四章录像不符')
    return dict(inputs=[str(d.relative_to(ROOT)) for d in src], raw=raw, full_movie=movie,
                overlay=FROZEN, base_script=digest(Path(book.__file__)),
                script=digest(Path(__file__)), page=digest(TEMPLATE),
                design_only=design(), evidence=evidence(src))


def build_page(out, proof):
    page = TEMPLATE.read_text(encoding='utf8')
    for slug,(title,_) in book.MAPPING.items():
        pics = ''.join(f'<a href="{side}/{slug}.png" target="_blank"><span>{label}</span>'
                       f'<img src="{side}/{slug}.png" width="1280" height="720" alt="{title} · {label}"></a>'
                       for side,label in [('before','改前'),('after','改后')])
        page = page.replace('{{'+slug+'}}',pics)
    check('{{' not in page, '模板字段未替换')
    (out/PAGE).write_text(page, encoding='utf8')
    parser = book.Links()
    parser.feed(page)
    assets = {p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file() and p.name != PAGE}
    check(assets == parser.urls, ('页面链接不符', assets ^ parser.urls))
    for path in out.rglob('*.png'):
        with Image.open(path) as pic:
            if path.parent != out: check(pic.size == SIZE, path)
            pic.load()
    proof['refs'] = len(assets)
    proof['sha256'] = {key:digest(out/key) for key in sorted(assets|{PAGE})}
    check(proof['sha256'][MOVIE] == proof['full_movie']['sha256'], MOVIE)
    check(proof['sha256'][CARD.name] == proof['design_only']['sha256'], CARD.name)


def publish(report):
    # Copy exactly the reviewed bytes. Do not encode the video a second time.
    report = report.resolve(strict=True)
    check(report.parent.parent == WORK and report.name == 'report.json',report)
    check(not (report.parent/'published.json').exists(),'该预览已发布')
    proof = load(report)
    out = report.parent/'site'
    check(ROOT/proof['output'] == out and proof['overlay'] == FROZEN and proof['design_only'] == design(),out)
    check(proof['raw'] == load(CASE/'validated.json')['raw.sha256'], '构建不一致')
    check(proof['script'] == digest(Path(__file__)) and proof['page'] == digest(TEMPLATE), '脚本或页面已修改')
    files = {p.relative_to(out).as_posix():digest(p) for p in out.rglob('*') if p.is_file()}
    check(files == proof['sha256'],'预览媒体已更新')
    now = datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
    dest = ROOT/'Builds'/('暮铃镇-画面精修对照-'+now)
    shutil.copytree(out,dest)
    for name,sha in files.items(): check(digest(dest/name)==sha,name)
    proof['output'] = str(dest.relative_to(ROOT))
    with (report.parent/'published.json').open('x',encoding='utf8') as f:
        json.dump(proof,f,ensure_ascii=False,indent=2)
    print(dest/PAGE,report.parent/'published.json',sep='\n')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('sources', nargs='*', type=Path, help='film studio qa')
    cli.add_argument('--publish', type=Path, metavar='REPORT', help='publish a verified preview report')
    args = cli.parse_args()
    if args.publish and not args.sources: return publish(args.publish)
    if args.publish or len(args.sources) != 3: cli.error('expected film studio qa or --publish REPORT')
    src = [p.resolve(strict=True) for p in args.sources]
    proof = validate(src)
    film,studio,qa = src
    WORK.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(dir=WORK, prefix='review-'))
    out = temp/'site'
    (out/'before').mkdir(parents=True)
    (out/'after').mkdir()
    for slug,(old,new) in book.MAPPING.items():
        shutil.copyfile(OLD/(old+'.png'), out/'before'/(slug+'.png'))
        shutil.copyfile(qa/('fresh-'+new+'.png'), out/'after'/(slug+'.png'))
    shutil.copyfile(film/'film/battle.mp4', out/MOVIE)
    shutil.copyfile(CARD, out/CARD.name)
    book.motion(out,studio,proof)
    book.movie(out,film,proof)
    book.damage(out,film,proof)
    build_page(out,proof)
    proof['output'] = str(out.relative_to(ROOT))
    (temp/'report.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf8')
    print(out/PAGE,temp/'report.json',sep='\n')


if __name__ == '__main__': main()
