# 多语言文字净区 · 公共控件

父本 `preview-4_55ky50/Project`（合流清单 `6ea22a628815f39460947f50e2bb2c7aa8f0a9ea57d5c7421a06c60da9b4464d`）。改 `Adventure/TownFrames.cs` 及 `Adventure/TownLook.cs`，启用与禁用按钮共用左右各 8 px 边距，保留前一层图标占位、按下位移、文字基线与阴影。实际热区不变。

共用 `MeasureText(text,font,size)` 和 `FitText(rect,text,font,size,out fittedSize,twoLines=false,minSize=14)`。调用者传入扣掉样式内边距及图标的文字净区；测量使用当前字体、常规字重和实际字号。原字号放得下直接绘制，超宽时先收字号，高度允许才在完整文字元素间分成两行，优先词间断开；溢出时保留末尾分隔的快捷键并按文本元素省略。余额等显式换行由页面预留两行净高。截断、换行和缩放的结果做限量复用。统一正文绘制仍以 16 为原下限，不主动改为双行。此项只适配控件，不增加语言选择或翻译表。

联合预演 `preview-11c7uwo8` 编译 272 份通过。德语分页实拍 `paged-2ozx0bru/de-materials.png` 发现 40 px 高按钮容纳 38 px 两行时文字触边；后续要求自动换行至少留下上下合计 6 px，按钮另留合计 4 px 装饰区。新稿交 `PolishJoin06` 统一编译与实机核验；本组没有单独启动播放器或修改用户存档。token 用量或压缩阈值不可读取，无法精确判断 90%，由主会话汇总交接。
