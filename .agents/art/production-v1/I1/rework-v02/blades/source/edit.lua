-- Four static looks, one tag per Item.Id. No motion timeline.
local tmp, src = app.params.tmp, app.params.src
local root, join = app.fs.filePath(src), app.fs.joinPath
local ids=json.decode(app.params.ids)
for label, sheet in pairs(json.decode(app.params.sheets)) do
  local w,h=table.unpack(sheet.size)
  local file=join(src,label..'.aseprite')
  local s=Sprite(w,h,ColorMode.RGB)
  for j,name in ipairs(sheet.names) do
    local layer=j==1 and s.layers[1] or s:newLayer()
    layer.name=name
    layer.isEditable=(name~='Actor' and name~='Hand')
  end
  for i,id in ipairs(ids) do
    if i>1 then s:newEmptyFrame() end
    for j,name in ipairs(sheet.names) do
      local path=join(tmp,name..'_'..id..'.png')
      if name=='Icon' then path=join(root,'png',id..'.png') end
      if name=='Reveal' then path=join(root,'parts','reveal.png') end
      if name=='Actor' or name=='Hand' then path=join(tmp,name..'.png') end
      local im=Image{fromFile=path}
      local l=s.layers[j]
      if l:cel(i) then l:cel(i).image=im else s:newCel(l,i,im,Point(0,0)) end
    end
    s:newTag(i,i).name=id
  end
  s:saveAs(file)
  s:close()
  local read=app.open(file)
  for i,id in ipairs(ids) do
    local im=Image(w,h,ColorMode.RGB)
    im:drawSprite(read,i)
    local src=Image{fromFile=join(root,label=='held' and 'held' or 'png',id..'.png')}
    assert(im.bytes==src.bytes and read.tags[i].name==id,id)
    for j,name in ipairs(sheet.names) do assert(read.layers[j].name==name,name) end
  end
  read:close()
  print(label..': '..#ids..' ID and pixel matches')
end
