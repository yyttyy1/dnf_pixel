"""Build the six-style edition of the offline comparison without changing earlier evidence."""
import shutil
from pathlib import Path
import review as book
from review import BASE, ROOT, TMP, PAGE, SIZE, check, digest, load, Image

CARD = BASE.parent/'PolishDigitCard/六套伤害数字.png'
TEMPLATE = BASE/'index03.html'
MOVIE = '守晷人完整实录.mp4'


def build_page(out, proof):
    take = ROOT/proof['inputs'][0]
    source = take/'film/battle.mp4'
    movie = load(take/'film/verified.json')
    approved = TMP/'polish-build/run-polish03/validated.json'
    check(movie['raw'] == proof['raw'] == load(approved)['raw.sha256'], '采集版本不一致')
    check(movie['frames'] == 1676 and movie['start'] == 20 and movie['sha256'] == digest(source), '第四章录像不符')
    check(digest(CARD) == '8865d15143bc782da1ac6cc9cfc90ecd38d7392fa9b4c2f9b19401942e9eff51', '六款设计稿版本有更新，需重新确认')
    shutil.copyfile(source, out/MOVIE)
    shutil.copyfile(CARD, out/CARD.name)
    proof.update(full_movie=movie, base_script=proof['script'], script=digest(Path(__file__)), page=digest(TEMPLATE),
                 design_only={'path':str(CARD.relative_to(ROOT)), 'sha256':digest(CARD)})
    page = TEMPLATE.read_text(encoding='utf8')
    for slug,(title,_) in book.MAPPING.items():
        pics = ''.join(f'<a href="{side}/{slug}.png" target="_blank"><span>{label}</span>'
                       f'<img src="{side}/{slug}.png" width="1280" height="720" alt="{title} · {label}"></a>'
                       for side,label in [('before','改前'),('after','改后')])
        page = page.replace('{{'+slug+'}}',pics)
    check('{{' not in page, '模板字段未替换')
    (out/PAGE).write_text(page,encoding='utf8')
    parser = book.Links()
    parser.feed(page)
    assets = {p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file() and p.name != PAGE}
    check(assets == parser.urls, ('页面链接不符', assets ^ parser.urls))
    for path in out.rglob('*.png'):
        with Image.open(path) as pic:
            if path.parent != out: check(pic.size == SIZE,path)
            pic.load()
    proof['refs'] = len(assets)
    proof['sha256'] = {key:digest(out/key) for key in sorted(assets|{PAGE})}


if __name__ == '__main__':
    book.build_page = build_page
    book.main()
