#!/usr/bin/env python3
"""Static consistency checks for the M4 progression and chapter-one proposals.

Run from the repository root: python .agents/plans/m4/validator/validate_m4.py
The only output file is report.json beside this script.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from itertools import accumulate
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
M4 = ROOT / ".agents" / "plans" / "m4"
CHAPTER = M4 / "chapter-encounters"
CONFIG = ROOT / "Config"

# Contract for the ordered steps, not a second source of grant amounts.
STEPS = {
    "c1_c01_clear": "clear:C1-01",
    "c1_q01_patrol_report": "claim:patrol_report",
    "c1_c02_clear": "clear:C1-02",
    "c1_q02_slope_survey": "claim:slope_survey",
    "c1_c03_clear": "clear:C1-03",
    "c1_q03_tower_route": "claim:tower_route",
    "c1_q04_tower_briefing": "claim:tower_briefing",
    "c1_c04_boss": "clear:C1-04",
    "c1_q05_chapter_close": "claim:chapter_close",
}
HIDDEN = "c1_h01_lamplighter"
ROUTES = {
    "standard": ("mountain_trial", "standard", ""),
    "bridge": ("sentry_route", "boss_direct", "bridge"),
    "clock": ("bell_gate", "boss_bell", "clock"),
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames or []
        if not columns or len(columns) != len(set(columns)):
            raise ValueError(f"{path.name}: 缺少表头或列名重复")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError(f"{path.name}: 记录列数与表头不符")
        return rows


def check(condition: bool | None, code: str, severity: str, message: str, findings: list[dict],
          **details) -> None:
    findings.append({"code": code, "severity": severity, "ok": condition, "message": message, **details})


def validate_growth(findings: list[dict]) -> int:
    draft = read_csv(M4 / "progression" / "CharacterProgression.draft.csv")
    formal = read_csv(CONFIG / "CharacterProgression.csv")

    levels = [int(row["Level"]) for row in draft]
    check(levels == list(range(1, 91)), "growth.levels_contiguous", "blocker",
          "成长草案应连续覆盖 Lv.1–90。", findings)
    check(len({row["Id"] for row in draft}) == len(draft), "growth.ids_unique", "blocker",
          "成长草案 Id 必须唯一。", findings)
    check(all(row["Id"] == f"swordsman_lv_{row['Level']}" for row in draft),
          "growth.ids_match_levels", "blocker", "成长草案 Id 必须与等级对应。", findings)
    check(len(draft) == 90 and int(draft[-1]["ExpToNext"]) == 0, "growth.cap_cost_zero", "blocker",
          "Lv.90 终点 ExpToNext 必须为 0。", findings)
    check(all(int(row["ExpToNext"]) > 0 for row in draft[:-1]), "growth.positive_cost", "blocker",
          "满级之前每个升级门槛必须大于零。", findings)
    total = sum(int(row["ExpToNext"]) for row in draft[:-1])
    check(total == 76433, "growth.total_xp", "blocker",
          f"Lv.1→90 累计升级经验应为 76,433；实际 {total:,}。", findings)
    lv10_cost = sum(int(row["ExpToNext"]) for row in draft[:9])
    check(lv10_cost == 1880, "growth.lv10_budget", "blocker",
          f"Lv.1→10 门槛应为 1,880 XP；实际 {lv10_cost:,}。", findings)

    formal_by_level = {int(row["Level"]): row for row in formal}
    first_nine_match = len(draft) >= 9 and all(
        all(row[field] == formal_by_level.get(int(row["Level"]), {}).get(field)
            for field in ("Id", "Level", "ExpToNext", "BaseHp", "BaseMp", "BaseAttack", "Unlocks"))
        for row in draft[:9]
    )
    check(first_nine_match, "growth.m2_rows_preserved", "blocker",
          "候选 Lv.1–9 应与正式 M2 成长表逐字段一致。", findings)
    lv10 = formal_by_level.get(10, {}).get("ExpToNext")
    draft_lv10 = next((row["ExpToNext"] for row in draft if row["Level"] == "10"), None)
    check(draft_lv10 == "500", "growth.lv11_cost", "blocker", "Lv.10→11 应为 500 XP。", findings)
    check(lv10 == draft_lv10 and lv10 is not None, "growth.lv10_cap_change", "dependency",
          f"Lv.10 ExpToNext：正式表 {lv10}，候选 {draft_lv10}。", findings)

    unlocks = {key for row in draft for key in row["Unlocks"].split("|") if key}
    for kind, filename, field in (("skill", "Skill.csv", "Id"), ("recipe", "Recipe.csv", "UnlockFlag")):
        proposed = {key for key in unlocks if key.startswith(kind + ".")}
        known = {row[field] for row in read_csv(CONFIG / filename)}
        if kind == "skill":
            known = {"skill." + key for key in known}
        missing = sorted(proposed - known)
        check(not missing, f"growth.{kind}_refs_exist", "dependency",
              f"正式表 {filename}.{field} 缺少：{', '.join(missing) or '无'}。", findings)
    return lv10_cost


def validate_chapter(findings: list[dict], lv10_cost: int) -> None:
    ledger = read_csv(CHAPTER / "chapter1-experience-ledger.csv")
    encounters = read_csv(CHAPTER / "chapter1-encounters.csv")

    reward_ids = [row["RewardId"] for row in ledger]
    check(len(reward_ids) == len(set(reward_ids)), "ledger.ids_unique", "blocker",
          "经验台账 RewardId 必须唯一。", findings)
    check(all(row["RepeatPolicy"] == "once" for row in ledger), "ledger.once_only",
          "blocker", "本提案所有 XP 奖励都应为一次性，不能靠重复刷房补足。", findings)
    check(all(int(row["XP"]) >= 0 and row["Required"] in {"0", "1"} for row in ledger),
          "ledger.values_valid", "blocker", "经验台账的 XP 必须非负，Required 必须为 0/1。", findings)
    required_total = sum(int(row["XP"]) for row in ledger if row["Required"] == "1")
    hidden_total = sum(int(row["XP"]) for row in ledger if row["Required"] == "0")
    check(required_total == lv10_cost, "ledger.matches_lv10_budget", "blocker",
          f"必经奖励应与 Lv.10 门槛相等；台账 {required_total:,} XP，成长门槛 {lv10_cost:,} XP。", findings)
    hidden = [row for row in ledger if row["Required"] == "0"]
    check(hidden_total == 80 and len(hidden) == 1 and hidden[0]["RewardId"] == HIDDEN
          and hidden[0]["Trigger"] == "resolve:C1-H1" and hidden[0]["Kind"] == "hidden",
          "ledger.hidden_separate", "blocker",
          f"隐藏奖励须独立于主线预算；当前可选奖励合计 {hidden_total} XP（目标 80）。", findings)
    required = {row["RewardId"]: row for row in ledger if row["Required"] == "1"}
    check(required.keys() == STEPS.keys() and all(
        required[key]["Trigger"] == trigger and
        required[key]["Kind"] == ("encounter" if trigger.startswith("clear:") else "story")
        for key, trigger in STEPS.items()), "ledger.required_keys", "blocker",
        "九个必经键必须对应原始触发和类型；不能增设补领包。", findings)

    clear_xp = {row["Trigger"].split(":", 1)[1]: int(row["XP"]) for row in ledger
                if row["Trigger"].startswith(("clear:", "resolve:"))}
    nodes = [row["NodeId"] for row in encounters]
    check(len(nodes) == len(set(nodes)) == 5 and set(nodes) == clear_xp.keys(),
          "chapter.encounter_nodes", "blocker", "四个通关节点与隐藏节点必须和台账一一对应。", findings)
    mismatches: list[str] = []
    for encounter in encounters:
        node = encounter["NodeId"]
        source = encounter["RewardSource"]
        expected = clear_xp.get(node)
        match = re.fullmatch(r"(?:首通|隐藏)?XP\s*([0-9]+)(?:\+.+)?", source)
        if not match or source.upper().count("XP") != 1 or int(match[1]) != expected:
            mismatches.append(f"{node}: 遭遇表写 {source}，台账对应 {expected} XP")
    check(not mismatches, "chapter.encounter_xp_matches_ledger", "blocker",
          "每项遭遇必须有且仅有一个精确 XP，与台账相等。", findings, mismatches=mismatches, xp=clear_xp)

    enemy_ids = {row["Id"] for row in read_csv(CONFIG / "Enemy.csv")}
    unknown_enemies: list[str] = []
    for encounter in encounters:
        for enemy_id in encounter["Enemies"].split("|"):
            if enemy_id not in enemy_ids:
                unknown_enemies.append(f"{encounter['NodeId']}→{enemy_id}")
    check(not unknown_enemies, "chapter.enemy_refs_exist", "blocker",
          "遭遇引用必须使用当前敌人 ID；未知引用：" + (", ".join(unknown_enemies) if unknown_enemies else "无。"), findings)

    drops = read_csv(CONFIG / "DropTable.csv")
    cords = [row for row in drops if row["Room"] == "1" and row["Entry"] == "bell_cord"]
    check(len(cords) == 1 and cords[0]["EntryKind"] == "item" and
          all(cords[0][field] == "1" for field in ("Guarantee", "FirstClearOnly", "Quantity")),
          "routes.cord_guarantee", "dependency", "当前第一层首通需保底一根 bell_cord。", findings)
    validate_routes(findings, required, lv10_cost, hidden_total)


def validate_routes(findings: list[dict], required: dict, lv10_cost: int, hidden_total: int) -> None:
    world = read_csv(CONFIG / "WorldRoute.csv")
    bad_world = [rid for rid, mode, choice in ROUTES.values() if
                 [(r["Mode"], r["RequiredChoice"]) for r in world if r["Id"] == rid] != [(mode, choice)]]
    check(not bad_world, "routes.shortcuts_exist", "dependency",
          "三线入口必须唯一且符合正式 WorldRoute 的模式和修复选择。", findings, mismatches=bad_world)
    rows = read_csv(CHAPTER / "chapter1-route-rewards.csv")
    check(len(rows) == 27 and {row["Route"] for row in rows} == ROUTES.keys(),
          "routes.coverage", "blocker", "路线表应仅含 standard/bridge/clock 共 27 步。", findings,
          rows=len(rows))
    amounts = {key: int(row["XP"]) for key, row in required.items()}
    shortcuts = {}
    standard = []
    for route, (rid, _, _) in ROUTES.items():
        path = sorted((r for r in rows if r["Route"] == route), key=lambda r: r["Step"])
        keys = [row["RewardId"] for row in path]
        errors = []
        if [row["Step"] for row in path] != list("123456789"):
            errors.append("Step 应为 1..9 且唯一")
        if keys != list(STEPS) or set(keys) != required.keys():
            errors.append("RewardId 顺序、数量或必经键集合不符")
        for i, row in enumerate(path, 1):
            backfill = route != "standard" and 3 <= i <= 6
            expected = ("backfill", "claim:route_survey") if backfill else (
                "direct", required.get(row["RewardId"], {}).get("Trigger"))
            if row["WorldRouteId"] != rid or (row["GrantMode"], row["Trigger"]) != expected:
                errors.append(f"Step={row['Step']} 入口、发放方式或触发不符")
        totals = list(accumulate(amounts.get(key, 0) for key in keys))
        if totals != [60, 150, 270, 420, 610, 840, 1180, 1460, 1880] or totals[-1] != lv10_cost:
            errors.append("各步累计 XP 或章末门槛不符")
        check(not errors, f"routes.{route}", "blocker", f"{route} 的九步权益与首章预算。", findings,
              errors=errors, cumulativeXP=totals, withHiddenXP=sum(amounts.get(k, 0) for k in set(keys)) + hidden_total)
        if route == "standard":
            standard = keys[2:6]
        else:
            shortcuts[route] = [r["RewardId"] for r in path if r["GrantMode"] == "backfill"
                                and r["Trigger"] == "claim:route_survey"]
    validate_backfill(findings, standard, shortcuts, amounts)


def validate_backfill(findings: list[dict], standard: list[str], shortcuts: dict, amounts: dict) -> None:
    # Abstract XP entitlement replay only. No world state or game save is exercised here.
    results = {}
    valid = standard == list(STEPS)[2:6] and all(key in amounts for key in standard)
    for route, grants in shortcuts.items():
        deltas = []
        failures = []
        for mask in range(16):
            owned = {key for index, key in enumerate(standard) if mask & (1 << index)}
            payout = sum(amounts.get(key, 0) for key in grants if key not in owned)
            settled = owned.union(grants)
            repeat = sum(amounts.get(key, 0) for key in grants + standard if key not in settled)
            if settled != set(standard) or sum(amounts.get(k, 0) for k in owned) + payout != 690 or repeat:
                failures.append(mask)
            if mask in (0, 1, 3, 7, 15):
                deltas.append(payout)
        valid = valid and grants == standard and not failures and deltas == [690, 570, 420, 230, 0]
        results[route] = {"masksChecked": 16, "failedMasks": failures, "prefixXP": deltas}
    check(valid, "routes.skipped_rewards_reachable", "blocker",
          "仅验台账模型：捷径复用标准线四键，每种已领组合仅补缺项，再领和回访增量为零。",
          findings, shortcuts=results)


def validate_runtime(findings: list[dict]) -> None:
    """Report inspected production files only. A missing old pattern is not evidence of a working API."""
    progression = "Assets/Scripts/Progression/"
    service = progression + "ProgressionService.cs"
    session = progression + "AdventureSession.cs"
    sources = {}

    def lines(name: str, pattern: str) -> list[str]:
        if name not in sources:
            try:
                sources[name] = (ROOT / name).read_text(encoding="utf-8-sig").splitlines()
            except (OSError, UnicodeError):
                sources[name] = None
        if sources[name] is None:
            return [name + " 未读取"]
        return [f"{name}:{n} {line.strip()}" for n, line in enumerate(sources[name], 1)
                if re.search(pattern, line.split("//")[0])]

    rooms = read_csv(CONFIG / "DungeonRoom.csv")
    check(None, "runtime.chapter_graph", "dependency",
          "未验：章节图与三线实际可达性。列出正式房间及旧楼层结算调用，不推断新图已接入。", findings,
          rooms=[room["Id"] for room in rooms], evidence=lines(session, r"\.GrantRoomClear\("))
    check(None, "runtime.quest_claim_api", "dependency",
          "未验：正式任务/捷径按 RewardId 跨路线去重，XP、物品、请求号同档提交和失败回滚。", findings,
          evidence=lines(service, r'"floor:"|\b[Rr]ewardId\b|\bTryCommitAtomic\('))
    check(None, "runtime.hidden_xp_atomic", "dependency",
          "未验：标准线触发救援、世界状态与隐藏 80 XP 原子写档。列出正式事件及路线限制线索。", findings,
          evidence=lines(session, r'WorldBoss\s*=.*"standard"|WallStunned|DiscoverHiddenEvent') +
          lines("Assets/Scripts/World/WorldService.cs", r'DiscoverHiddenEvent|if\s*\(State\.landmarkChoice\s*==\s*"unselected"|AddExperience\('))
    cap = lines(service, r"profile\.level\s*(?:<|>=)\s*10\b")
    cap += lines(progression + "ProfileCodec.cs", r"profile\.level\s*>\s*10\b")
    cap += lines("Tools/export-config.mjs", r"\b(?:level|levels\.length|requiredLevel|requirementAmount)\s*(?:[<>]|[!=]==)\s*10\b")
    has_limit = any(not x.endswith(" 未读取") for x in cap)
    check(False if has_limit else None,
          "runtime.level_cap", "dependency",
          "正式文件仍有 Lv.10 限制。" if has_limit else
          "未验：仅静态查找旧限制，不能证明 Lv.90 升级、存档与正式导表通过。", findings, evidence=cap)


def validate() -> dict:
    findings: list[dict] = []
    try:
        lv10_cost = validate_growth(findings)
        validate_chapter(findings, lv10_cost)
        validate_runtime(findings)
    except (OSError, csv.Error, ValueError, KeyError) as exc:
        check(False, "input.invalid", "blocker", f"输入缺失或格式错误，后续检查未执行：{exc}", findings)

    failures = [item for item in findings if not item["ok"]]
    blockers = [item for item in failures if item["severity"] == "blocker"]
    deps = [item for item in failures if item["severity"] == "dependency"]
    return {
        "status": "blockers_found" if blockers else ("dependencies_remain" if deps else "pass"),
        "scope": "仅静态检查成长、首章权益和正式文件线索；未执行隔离样机、Unity 或游戏存档。",
        "summary": {"checks": len(findings), "passed": len(findings) - len(failures),
                    "blockers": len(blockers), "dependencies": len(deps),
                    "unverifiedDependencies": sum(item["ok"] is None for item in deps)},
        "findings": findings,
    }


def main() -> int:
    report = validate()
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    (M4 / "validator" / "report.json").write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 1 if report["summary"]["blockers"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
