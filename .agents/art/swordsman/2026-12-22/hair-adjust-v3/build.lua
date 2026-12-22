local dir = app.params['dir']
local s=Sprite(128,128,ColorMode.RGB)
s.layers[1].name='Raised arm behind body'
s:newCel(s.layers[1],1,Image{fromFile=dir..'/arm.png'},Point(0,0))
local body=s:newLayer()
body.name='Original body and hair occlusion'
s:newCel(body,1,Image{fromFile=dir..'/body.png'},Point(0,0))
s:saveAs(dir..'/hair_adjust_keypose.aseprite')
