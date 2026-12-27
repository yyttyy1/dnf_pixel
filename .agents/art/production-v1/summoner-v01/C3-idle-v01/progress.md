# C3 站街动作 v01 · 对暗号（2026-12-26 待看稿）

基于 C3 的独立原创动作。6 秒一轮，前段小幅换重心、呼吸和眨眼；小兔上浮，约 3.5 秒歪头眨单眼，4.1 秒兔子闭眼歪头回应再轻弹。左臂垂放，星钥跟随手腕，发梢滞后。未接入工程，无选定结论。

参考：DFO 官网 The Celestial Order 的 Mage(F) 基础时装动图前段，观察斜身驻足和轻微起伏。后面移动展示不作待机依据，未认定是全版本唯一站街。https://www.dfoneople.com/news/sales/The-Celestial-Order ；该页 https://static.dfoneople.com/img/sale/2021/0323_celestial_order_pkg/ava/ava_06_a.gif 。只做动作观察，不含外部角色素材。场景参考与剑士取自本项目同 C3 的 world.png 和 i00.png，剑士仅作静态同尺参考。

source/C3.ora 是二维分层底稿，keys.json 调整节奏与手势角度。Python + Pillow：python -B source/idle.py --frames-only 重导透明帧与单人预览，省略 --frames-only 时需要原项目参考路径。review/transparent.png 为透明 APNG。frames 分 body/spirit/fx，每组 60 个 256×192 真透明 PNG，timing.json 含脚点和逐帧握点。城镇版按 7/16 分件采样，针对小兔眼耳另作镇内小图。人物含星钥宽 54–57 px，双靴底固定，首帧复现原图。逐时刻检查持物、落地、分层无交叠；GIF / APNG 解码 6000 ms，首尾一致。原稿、城镇关键帧实看修正了歪头横幅、光点位置与缩小后兔子辨识度。

token 用量或压缩阈值不可读取，无法精确判断 90%。
