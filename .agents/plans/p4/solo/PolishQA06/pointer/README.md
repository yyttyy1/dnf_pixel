# 南门第六版 · 鼠标回归

以本次 `PolishQA06/verify.py` 生成的 `preview-*` 或 `trial-*` 为父本。运行：

```powershell
python -B -X utf8 .agents/plans/p4/solo/PolishQA06/pointer/check.py .agents/tmp/polish-qa06/<父本> <raw.sha256摘要>
```

`check.py` 校验构建摘要，复用父本的测试程序集和只读纹理，其余文件独立复制到 `.agents/tmp/polish-qa06/pointer/` 下的新目录。每次采用不同的产品标识和独立空白角色档。受控移动用父本的 `move.txt` 方向指令。鼠标消息只发给 PID 已核的独立 Unity 子窗口，截图只截这个窗口。预演目录 `rehearse-*` 使用第四版资源与第六版测试代码，正式回归目录 `mouse-*` 使用第六版资源与对应测试代码。

预期：出生镇街 → 冒险册、角色、物品、商店、邮箱 → 返回街上 → 点击旧按钮坐标无反应 → 走入门自动开启传送页 → 点击锁定行不进入 → 鼠标关闭 → 停留后仍关闭且旧按钮无效 → 退出门区再踏入 → 鼠标出发至白石小径。只出现两次进门；逐状态保存原图、菜单日志、动作时序和证据摘要。判定不替代真人手感评估。
