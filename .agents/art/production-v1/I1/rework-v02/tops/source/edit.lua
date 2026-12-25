-- Two independently named static cells; no palette conversion, scaling or animation.
local root = app.params.root
local names = {'scout_jacket', 'ashguard_mail'}
local function readIcon(name)
  return Image{fromFile=app.fs.joinPath(root, 'png', name .. '.png')}
end
local out = app.fs.joinPath(root, 'source', 'tops.aseprite')
local sprite = Sprite(24, 24, ColorMode.RGB)
local layer = sprite.layers[1]
layer.name = 'Tops / v02'
for i,name in ipairs(names) do
  if i == 1 then
    layer:cel(1).image = readIcon(name)
  else
    sprite:newEmptyFrame()
    sprite:newCel(layer, i, readIcon(name), Point(0,0))
  end
  sprite:newTag(i,i).name = name
end
sprite:saveAs(out)
sprite:close()
local doc = app.open(out)
assert(doc.width == 24 and doc.height == 24 and #doc.frames == #names)
for i,name in ipairs(names) do
  local cel = doc.layers[1]:cel(i)
  local canvas = Image(24, 24, ColorMode.RGB)
  canvas:drawImage(cel.image,cel.position)
  assert(doc.tags[i].name == name and canvas.bytes == readIcon(name).bytes, name)
end
doc:close()
print('2 names and all RGBA bytes verified')
