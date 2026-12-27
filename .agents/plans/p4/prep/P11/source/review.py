"""Generate a 1:1 contact sheet, close-up and self-contained local preview."""
import base64
from io import BytesIO
import json
from PIL import Image, ImageDraw, ImageFont
from check import OUT, NEXT, read

NAMES={
  'basic-cast':'X  手击','rally-hold':'X  蓄势','rally-cast':'X  合击',
  'ember-summon':'A  火狐 · 立契','ember-hold':'A  火狐 · 收心','ember-renew':'A  火狐 · 续约',
  'ember-pursuit':'A  火狐 · 追令','mist-cast_and_summon':'S  铃鸮 · 立契截令',
  'mist-hold':'S  铃鸮 · 收心','mist-renew':'S  铃鸮 · 续约','mist-intercept':'S  铃鸮 · 截令',
  'stone-summon':'D  矿甲犰 · 立契','stone-hold':'D  矿甲犰 · 收心','stone-renew':'D  矿甲犰 · 续约',
  'stone-bash':'D  矿甲犰 · 冲撞','ward-cast':'Z  护阵','guard-success':'Z  普通格挡',
  'guard-perfect':'Z  精拦'}


def review():
    index=read(OUT/'index.json')
    rows={r['key']:r for r in index['frames']}
    items=[w['id'] for w in index['weapons']]
    def art(name,i,item,side):
        key=index['clips'][name+'-'+side]['frames'][i]
        row=rows[key]
        image=Image.new('RGBA',(256,192))
        for path in (row['body'],row['weapons'][item]['image'],row['hands']):
            with Image.open(OUT/path) as layer:image.alpha_composite(layer)
        return image.crop((77,84,179,188))

    for scale,actions in ((1,list(NAMES)),(4,['basic-cast','rally-cast','ember-pursuit',
                                          'mist-intercept','stone-bash','guard-perfect'])):
        width, height=428, 142 if scale==1 else 455
        title=ImageFont.truetype('msyhbd.ttc',22)
        label=ImageFont.truetype('msyh.ttc',15)
        sheet=Image.new('RGBA',(3*width+32,len(actions)//3*height+88),'#121c31')
        d=ImageDraw.Draw(sheet)
        d.text((22,17),f'星钥手令    /    {scale}×',font=title,fill='#ffda91')
        sub='起势、强调、收势、反向强调' if scale==1 else '发令与拦截    /    双向专稿'
        d.text((3*width+6,31),sub,font=label,fill='#a2c9da',anchor='rm')
        for i,name in enumerate(actions):
            x=16+i%3*width; y=68+i//3*height
            d.rounded_rectangle((x,y,x+width-8,y+height-8),6,'#30465f' if i%2 else '#354c64')
            d.text((x+13,y+6),NAMES[name],font=label,fill='#ffedc6')
            ticks=index['clips'][name+'-right']['ticks']
            d.text((x+width-22,y+15),str(ticks)+' t',font=label,fill='#86f1db',anchor='rm')
            for j,key in enumerate([0,2,-2,2] if scale==1 else [1]):
                side='left' if j==3 or scale==4 and i%2 else 'right'
                im=art(name,key,items[i%5],side)
                sheet.alpha_composite(im.resize((102*scale,104*scale),Image.Resampling.NEAREST),
                                      (x+6+j*102,y+28))
        sheet.convert('RGB').save(OUT/f'preview-{scale}x.png')

    # Embed a single trimmed atlas so file:// can safely read RGBA for skin changes.
    atlas=Image.new('RGBA',(2048,3072))
    rects={}
    x=y=h=0
    for path in sorted((OUT/'layers').rglob('*.png')):
        with Image.open(path) as im:
            a,b,c,d=im.getbbox() or (0,0,1,1)
            crop=im.crop((a,b,c,d))
        if x+crop.width>atlas.width:x,y,h=0,y+h+1,0
        h=max(h,crop.height)
        assert y+h<=atlas.height
        atlas.paste(crop,(x,y))
        rects[path.relative_to(OUT).as_posix()]=[x,y,c-a,d-b,a,b]
        x+=crop.width+1
    stream=BytesIO()
    atlas.crop((0,0,atlas.width,y+h)).save(stream,format='PNG')
    data=base64.b64encode(stream.getvalue()).decode()
    html=(OUT/'source/preview.html').read_text('utf8')
    html=html.replace('@image@',data).replace('@apply@',(NEXT/'J55/apply.js').read_text('utf8'))
    for key,content in [('parts',rects),('names',NAMES),('index',index),('palette',read(OUT/'palette.json'))]:
        html=html.replace('@'+key+'@',json.dumps(content,ensure_ascii=False,separators=(',',':')))
    (OUT/'index.html').write_text(html,encoding='utf8',newline='\n')


if __name__=='__main__':review()
