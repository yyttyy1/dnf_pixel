# 暮铃镇 · 伤害数字「晷刻」

2026-12-28 上海，剑士画面精修。用户提出将跳字作为独立美术设计。已交编译版本，尚待新包实拍。独占交付区归档：[字稿预览](字稿预览.png)（非实机，数值仅举例）、[原始透明图集](atlas.png)、[原创字形及图集构造源码](overlay/Assets/Campaign/Runtime/Features/report/ArtDigits.cs)。

## 参考与决策

先查看 DNF 端游开发商 Neople 的公开页面，按静图定位：

- [Damage Compression](https://www.dfoneople.com/news/updates/2560/Damage-Compression) 的 Before / After 对照与损伤上限实机示意。观察：连段中密集大数字影响目标轮廓，明亮字面和深边便于从背景中读出数字。此处只借鉴显示层级，项目保持实际结算数值。
- [Lifeguard Package](https://www.dfoneople.com/pg/Lifeguard-Package) 的 Damage Font 栏，蓝与红两套主题示例。借鉴色彩可以与界面关联的做法。没有下载或转用页面素材、字体、装饰或原作图形。未从静图推导动画时长。

自己的设计：用 6×9 格直绘 0–9、负号与小于号，顶端向前切出三格斜度，深墨描边、轻投影、上沿亮面和下沿反色切边。A 普通命中为暖金，B 为薄荷，C 为冰蓝；破势橙金加宽，受击始终负号珊瑚红。所有方案共用原字形。20×24 像素格，240×168 图集，Point 过滤，一次构建，场景退出释放，不依赖系统字体或外部纹理。预览图排版中的中文标题不进入游戏。

在 BattleReport 中沿用 PolishHit 血量差、合并、死亡锚点与受击定位。在同次事件中仅 `Hit` / `Detail == "Break"` / 正伤害将新产生的对敌跳字标成重击，包括先发生的受击中断或死亡事件。普通伤害不按大小虚构暴击。保留小额 `<1`、`−<1`。以 50ms 至峰值，128ms 退回阅读宽度；前 95ms 上升 6px，保持至 315ms，之后上升余下 17px，最后 240ms 淡出，总计 790ms。排位按最大弹出宽度和 36px 高度预留。

## 接入与核验

`overlay/Assets/Campaign/Runtime/` 中 `Features/report/BattleReport.cs`、`ReportHud.cs` 基于 PolishHit 的 `4f66370660cd94fb79827af06c67806511f66bc732eda73fea376f4959c98aed`、`5d778c911dbea3e82f39193a588281620f3f096098d0cec56d472013b31c73a1`。同目录新增 `ArtDigits.cs` 与 `.meta`，`Adventure/M4Game.cs` 基于 run-battle01，仅在退出时释放图集。交 PolishJoin。没有更改战斗数值、玩家输入和存档。

Win64 Player 响应文件离线编译通过，`.agents/tmp/polish-digits/compile-l52n39zr/compile.log` 为空；`bake.cs` 直接抽取原绘制函数输出 RGBA，去掉 Unity 上传步骤，原大与 2 倍已目检。运行时和实拍仍以合流后验证为准。旧 BattleFilm 仅在测试副本将 `world.Frame` 参数改成录制时钟，`TickReport` 仍读取未缩放实时时钟。已通知 PolishFilm 采集者同时统一两者；正式版均保持原有 `Time.unscaledDeltaTime`。

SHA-256：`ArtDigits.cs` 为 `ebd01705e6218a242b54dac19a16d3f9aa33d7fd548104fe38b249327bbf9de4`；`atlas.png` 为 `2882ee4d5388431efa5bd15ae887e0bcef00a0ffccf06fea980b1449e30266b7`；`字稿预览.png` 为 `5a2c587a886a591eba15071afe810139546dad62a362a13182d2da11433dd6b5`。此处二图仅作源稿留档，运行时只从代码绘制。token 用量或压缩阈值不可读取，无法精确判断 90%。交接由主协调汇总。
