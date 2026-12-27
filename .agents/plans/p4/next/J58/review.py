"""Five stop mirror review: J53 default, right profile, rear, left profile, front."""
import json
from PIL import Image
from build import HERE, SOURCE, IDLE, compose, load


def review():
    data = json.loads((HERE/'index.json').read_text(encoding='utf8'))
    frames, delays = [], []
    for direction in ('angled','right','back','left','front'):
        poses = IDLE['frames'] if direction == 'angled' else [f for f in data['frames'] if f['view']==direction]
        for f in poses:
            row = Image.new('RGBA',(292,126),'#505768')
            for i,(s,w) in enumerate((('base','none'),('sleeve','tempered_blade'))):
                if direction=='angled':
                    actor = load(SOURCE/f['body'])
                    for path in (f['sleeves'][s]['back'],f['weapons'][w]['image'],f['sleeves'][s]['front'],f['hands']):
                        actor.alpha_composite(load(SOURCE/path))
                else:
                    actor = compose(f,s,w)
                row.alpha_composite(actor.crop((55,65,201,191)),(146*i,0))
            frames.append(row.resize((876,378),Image.Resampling.NEAREST))
            delays.append(f['durationMs'])
    frames[0].save(HERE/'turntable.apng',save_all=True,append_images=frames[1:],duration=delays,loop=0)
    with Image.open(HERE/'turntable.apng') as movie:
        total = 0
        for i in range(movie.n_frames):
            movie.seek(i)
            total += movie.info['duration']
        assert total == 8400
        print('Five directions:',movie.n_frames, 'stored frames,',total,'ms')


if __name__ == '__main__':
    review()
