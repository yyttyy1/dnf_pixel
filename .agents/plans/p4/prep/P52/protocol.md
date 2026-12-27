# 暮铃镇布景包 · schema 1

解压到 `%LOCALAPPDATA%/DnfPixel/`，每包只含 `Mods/Towns/<id>/town.json` 及所列 PNG。UTF-8（可有 BOM，≤32 KiB），所有字段必填。不支持重名、未知字段、链接、额外项目或子目录。示例：

```json
{
  "schema": 1,
  "id": "jade-koi",
  "name": "锦鲤游街",
  "basis": "43f87b3bf2aa0fac42c989a080f3bade201b83428aa62fe739c08b6f1c9a477b",
  "patches": [
    {"slot":"roof", "file":"roof.png"},
    {"slot":"sign", "file":"sign.png"},
    {"slot":"paving", "file":"paving.png"},
    {"slot":"festival", "file":"festival.png"}
  ]
}
```

`id` 与目录同名，`[a-z0-9][a-z0-9_-]{0,47}`，禁止 Windows 设备名。`name` 1–32 UTF-16 码元，不含控制、格式、换行、尖括号和首尾空白。`patches` 为 1–4 项，`slot` 不重复，`file` 必须是同名小写 `.png`。每图 64×32 px、RGBA8、非交错、≤1 MiB、不能全透明，采用 P33 PNG 子集。按透明度叠加，未指定槽位保留原样；任一项不合格拒绝整包。

按 [slots.json](slots.json) 的世界坐标放置。原点在 `Assets/Resources/TownV02/town_base.bytes` 原图左上角，1536×864。`basis` 是该 JSON 去掉 `basis` 后按原字段顺序、无空白 UTF-8 序列化的 SHA-256，`map` 是底图文件 SHA-256。坐标、尺寸、图层顺序和交互数据不能写进玩家包。

| 槽位 | 左上角 | 用途 |
|---|---|---|
| roof | 832,290 | 东侧青瓦屋顶 |
| sign | 440,340 | 西侧摊位招牌 |
| paving | 672,536 | 广场南侧地面花纹 |
| festival | 350,505 | 西南屋檐节庆挂饰，仅在实际绘制铜叶或纸鸢时显示 |

四框以外全部保护。仅绘于暮铃镇底图上，所有剧情、章饰、传闻、原灯会、传送、人物和提示层下。候钟埠和五门内部不绘。作者可预览节庆条件，不可通过包开启灯会。
