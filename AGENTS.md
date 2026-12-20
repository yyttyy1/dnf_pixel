# dnf_pixel · Agent 入口

## 项目记录统一目录

- 无论从外层工作区还是直接打开本目录，均以本文件所在目录（`dnf_pixel/`）为工程根目录。助手维护的规则、记忆、日志、交接、技能、备份和临时资料统一读写本目录的 `.agents/`；不再向 `../.workbuddy/` 或 `.workbuddy/` 写入项目记录。
- 目录约定见 [.agents/HANDOFF.md](.agents/HANDOFF.md)：长期约定 `.agents/memory/MEMORY.md`，每日记录 `.agents/memory/YYYY-MM-DD.md`（Asia/Shanghai），当前任务 `.agents/WORK.md`，阶段交接 `.agents/handoffs/handoff-yyyyMMdd-HHmmss-fff.md`，项目技能 `.agents/skills/<技能名>/`，临时 `.agents/tmp/`，备份 `.agents/backups/`。

## 上下文交接

- 新会话开始：读本文件 → `.agents/HANDOFF.md` → `.agents/memory/MEMORY.md` → 按文件名倒序取最新 `handoff-*.md`，再核对源码与 Git 状态。不自动重做已完成任务；旧交接只作证据，不替代最新用户指令。
- 每轮最终回复前检查可取得的上下文用量与压缩阈值，达到 90% 时先保存并读回交接。无法取得准确读数时如实记录，在任务阶段完成、切换会话或用户要求时补充保存。

## Git

- **用户说「提交 git / 提交代码」= 本地 commit 并 push，不要停在 commit。** 详见 `.agents/memory/MEMORY.md`。
- 远端 `origin` = https://github.com/yyttyy1/dnf_pixel.git，分支 `master`（已 tracking）。
- 环境坑：`~/.gitconfig` 有一条失效的 GitHub 代理 `http://127.0.0.1:33210`。**GitHub 网络操作必须带 `-c 'http.https://github.com/.proxy='`**（如 `git -c 'http.https://github.com/.proxy=' push`）。
- 提交前扫 `git status`；不回显凭据。

## 项目速览

- **定位**：像素风格 DNF 题材小游戏，「局域网版 90 版本 DNF」；1.0 先做游戏原型，2.0 再做护石系统。设计宪章见 `README.md`，详细设计见 `docs/`。
- **配置**：`Config/*.csv` 四表（Animation / Skill / SkillSegment / SkillEvent）；`node Tools/export-config.mjs [--check]` → `prototype/data/config.json` + `config.js`。字段见 `Config/README.md`。
- **原型**：`prototype/`，1.0 计划为 640×360 零依赖 HTML5 Canvas（像素小人走路 + 普通攻击）。
- **当前进度 / 下一步**：看 `.agents/WORK.md` 和最新交接。
