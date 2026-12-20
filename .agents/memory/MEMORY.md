# dnf_pixel 项目约定

## 项目记录路径

记录统一写入 `C:/Users/98166/Desktop/dnf_pixel/.agents/`（2026-12-21 由 WorkBuddy 工作区迁来；旧 `.workbuddy/` 只留历史副本）。交接规则见 `.agents/HANDOFF.md`，文件分工见根目录 `AGENTS.md`。

## Git 提交

**用户说「提交 git / 提交代码」时：`git add -A` → `git commit` → `git push`，一次做完，不要停在 commit 等确认。**

- 仓库：`C:/Users/98166/Desktop/dnf_pixel`（原在 `C:/Users/98166/WorkBuddy/2026-12-20-20-26-15/dnf_pixel`）
- 远程：`origin` = https://github.com/yyttyy1/dnf_pixel.git，分支 `master`，已配置上游追踪；GitHub 账号 `yyttyy1`。
- 不推送的情况只有两种：用户明确说「只提交别推」，或 `git push` 因冲突/权限失败——后者如实报错，不要自作主张强推。
- **环境坑**：`~/.gitconfig` 有 `[http "https://github.com"] proxy = http://127.0.0.1:33210`，该端口失效。所有 GitHub 网络操作必须带 `-c 'http.https://github.com/.proxy='` 覆盖（如 `git -c 'http.https://github.com/.proxy=' push`、`ls-remote` 同理）。
- GitHub token 存在 `~/.git-credentials`，需要时可读，不回显。

## 设计共识（摘要，详见 README.md / docs/）

- 设计宪章：**局域网版 90 版本 DNF**——房间归零给数值膨胀装断路器；小游戏单团本结局，后续 mod（全职业换新）更新。
- **1.0 先做游戏原型**（职业特色立住）；**2.0 再做护石系统**（形态优化为主、伤害小加；共享池 3 槽；产出 4–6 天一个、保底 6 天；材料转换；预设免费切换带 CD；进本前改配置、战斗中只切换）。
- 最终 Boss「抹平者」；团本按职业特色三维度（输出节奏 / 资源循环 / 技能形态）分工。

## 技术约定

- **配置驱动**：`Skill → SkillSegment → SkillEvent` 三层。段是护石改造的最小单位（`durationScale` 加速 / `carrier` 脱手 / `events[].active` 多段变单段）。事件 `at` 用段内归一化 0–1（加速时自动等比前移）；顿帧用绝对 ms（不随加速缩）。`overrideSlots` 白名单留给 2.0。
- **表格**：`Config/*.csv`（UTF-8 无 BOM），沿用 CollectionSand 的 CSV 导表惯例；导表 `node Tools/export-config.mjs`（先校验后写，失败 exit 1 不覆盖）；`--check` 只校验。字段见 `Config/README.md`。
- **美术**：像素风以**帧动画**为主（参考 DNF 剑魂的帧数节奏，只学节奏参数不抄素材；原游戏素材不入库、不入成品）。逻辑分辨率 640×360，×3 显示。
- **平台**：偏 PC；1.0 原型用零依赖 HTML5 Canvas（`file://` 可直开，故另出 `window.GAME_CONFIG` 的 `config.js`）。
- **工具环境**：node v22 可用；无 PIL；页面验证用预览截图。

## 当前进度

见 `.agents/WORK.md` 与最新交接。
