-- Each frame is a named static swatch; there is no runtime animation.
local src = app.params.src
local root = app.fs.filePath(src)
for _, name in ipairs({'items','frames'}) do
  local spec = json.decode(app.params.index)[name]
  local size = spec.size
  local sprite = Sprite(size, size, ColorMode.RGB)
  local layer = sprite.layers[1]
  layer.name = name
  local path = app.fs.joinPath(src, name .. '.aseprite')
  for i,key in ipairs(spec.keys) do
    local file = app.fs.joinPath(root, 'png', key .. '.png')
    local image = Image{fromFile=file}
    if i == 1 then
      layer:cel(i).image = image
    else
      sprite:newEmptyFrame()
      sprite:newCel(layer, i, image, Point(0, 0))
    end
    sprite:newTag(i, i).name = key
  end
  sprite:saveAs(path)
  sprite:close()
  local read = app.open(path)
  for i,key in ipairs(spec.keys) do
    local cel = read.layers[1]:cel(i)
    local full = Image(size, size, ColorMode.RGB)
    full:drawImage(cel.image, cel.position)
    local original = Image{fromFile=app.fs.joinPath(root, 'png', key .. '.png')}
    assert(original.bytes == full.bytes and read.tags[i].name == key, key)
  end
  read:close()
  print(name .. ': ' .. #spec.keys .. ' tags and RGBA matches')
end
