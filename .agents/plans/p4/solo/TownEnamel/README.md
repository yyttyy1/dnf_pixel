# 暮铃镇 · 铜边珐琅小物

![40 px 实际显示尺寸，深底](TownGlyphs-2x.png)

[8 倍透明预览](TownGlyphs-8x.png) · [Unity 源码](TownGlyphs.cs)

从左至右按行排列：

| 第一行 | `style` 彩檐 | `run` 翼靴 | `walk` 皮靴 | `map` 折图 | `quest` 蜡封卷 | `book` 青皮册 | `settings` 铜齿轮 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 第二行 | `coin` 方孔金币 | `bell` 暮铃 | `mail` 封信 | `sword` 剑士 | `summon` 星杖 | `pin` 路牌 | |

合流时只需将 `TownGlyphs.cs` 放入城镇 HUD 所在程序集。命名空间 `DnfPixel.Adventure`，无需 PNG、Resources 或额外依赖。图标在左上固定受光，外沿深墨色，PNG 仅作预览。字号或边框颜色交由调用方控制。

```csharp
var savedTint = GUI.color;
GUI.color = Color.white;
GUI.DrawTexture(new Rect(x, y, 40, 40), TownGlyphs.Get("book"), ScaleMode.StretchToFill, true);
GUI.color = savedTint;
```

- 纹理 20×20，RGBA32，Point/Clamp，不生成 mipmap；建议屏幕坐标和倍率取整，实际显示 40×40，紧凑处 20×20。传入空值或未知 ID 返回 `null`。
- `Get` 按 ID 首次建立并缓存。城镇 UI 宿主销毁时调用一次 `TownGlyphs.Dispose()` 即可；各菜单不需要各自清理。释放后可再次按需获取。
- 后续更改直接编辑源码内 `Design` 的字符行（上到下，每行 20 格）；`.` 为透明，`K` 为外轮廓，色表见 `Ink`。

已在 2× 和 8× 核对轮廓。将 C# 内 13 个设计独立解码，并按 Unity 纹理坐标翻转后与 8× 透明预览逐像素比对，全部一致。尚未做 Unity 或 Player 实机验收。制作、校验脚本在 `.agents/tmp/p4-townenamel/`。本阶段仅交付上述独占目录；上下文 token 用量或压缩阈值不可读取，无法精确判断 90%。
