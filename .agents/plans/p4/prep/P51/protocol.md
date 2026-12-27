# P51 → P65 · 暮铃镇居民 Mod v1

相对 `%LOCALAPPDATA%/DnfPixel/` 安装 `Mods/Residents/<id>/`。每包一个居民、一套造型、一个完整动作。只有 `resident.json` 和以下 24 张图片，大小写与顺序固定，禁止附带文件、子目录、链接。示例清单（UTF-8，至多 32 KiB）：

```json
{
  "schema": 1, "id": "sun-guard", "name": "灯影",
  "resident": "guard", "skin": "06B", "action": "idle",
  "basis": "0793986d1bc3b5b2a05bc38a5eb35bc1b868448621444106f0fc18501b8690ef",
  "frames": [
    "f00.png", "f01.png", "f02.png", "f03.png", "f04.png", "f05.png",
    "f06.png", "f07.png", "f08.png", "f09.png", "f10.png", "f11.png",
    "f12.png", "f13.png", "f14.png", "f15.png", "f16.png", "f17.png",
    "f18.png", "f19.png", "f20.png", "f21.png", "f22.png", "f23.png"
  ]
}
```

`id` 与目录同名，`[a-z0-9][a-z0-9_-]{0,47}`，禁 Windows 设备名；`name` 同 P33，1–32 UTF-16 码元，无控制、格式、换行、首尾空白、尖括号。禁止重复或多余字段。`basis` 是**内置整张 PNG 文件字节**的 SHA256 小写，不能用重编码图或 RGBA 代替。基线：`.agents/tmp/p4-j26/Project/Assets/Resources/P4/idle/<skin>.png`。

| resident | skin | basis |
| --- | --- | --- |
| smith | 01A | 52064089cb27dd9fedb78792bbb2465e559c97f2d45158649c41f1ab2e22f125 |
| bard | 02B | fd055e06e553c62d1be306ac53ce36f4b99b1b8bedd4a811c1acfb91e7dc3ca3 |
| granny | 03B | f2bb88f379931240f30c685b62084cc950e237bdd08f8471a548039ef7b0878d |
| mage | 04A | ced100e884685d0798690701ffac41e2fe02a5590539bf5f7df874fe726b2d7c |
| mayor | 05B | 4ece30e73f091b5e5d412f907d7eecc18865c0b2dfc9ba3da5337413f721848c |
| guard | 06B | 0793986d1bc3b5b2a05bc38a5eb35bc1b868448621444106f0fc18501b8690ef |
| guard | 06A | fab6093fbebdfdb57e44e2b034139333352d95fc0f0e03b9c56b975173dbc9fb |

`06A` 仅预留，V14 合流用 `P62/atlas/06A.png` 和 P45 的当前有效造型选择。J26 六套默认不启用 `06A`，它不能替换 `06B`。

原图为 1536×64，从左至右按 64×64 切为帧 00–23；逐帧非交错 RGBA8 PNG，每图 ≤64 KiB，按 P33 `SkinModPng` 解码。每像素 alpha 必须等于同帧原图，只改可见处 RGB。透明像素的 RGB 不参与显示。原脚点 (32,58)、握点、道具轮廓、120 ms 时序、交互与对话头像均不开放配置。任一帧缺失、尺寸错误、透明度不符、身份造型或基线不匹配，整组停用；不跨居民或跨造型借帧。每组最多启用一包，旧版与未启用时使用内置图。
