local dir = app.params['dir']
local sprite = Sprite(128, 128, ColorMode.RGB)
local durations = {0.5, 0.18, 0.18, 0.18, 0.18, 0.18, 0.22, 0.7}
for i = 0, 7 do
  if i > 0 then sprite:newEmptyFrame() end
  local image = Image{fromFile=dir .. '/scratch_' .. string.format('%02d', i) .. '.png'}
  sprite:newCel(sprite.layers[1], i + 1, image, Point(0, 0))
  sprite.frames[i + 1].duration = durations[i + 1]
end
sprite.layers[1].name = 'Composite scratch v2 - free hand only'
local tag = sprite:newTag(1, 8)
tag.name = 'Scratch v2 free hand'
sprite:saveAs(dir .. '/scratch_v2_free_hand.aseprite')
