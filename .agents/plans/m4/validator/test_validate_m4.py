"""In-memory proposal fixtures. Never change a CSV, source file or the live report."""

import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import validate_m4 as validator


ROUTES = "chapter1-route-rewards.csv"
LEDGER = "chapter1-experience-ledger.csv"
ENCOUNTERS = "chapter1-encounters.csv"


def change(where, **fields):
    def apply(rows):
        row, = (r for r in rows if all(r[key] == value for key, value in where.items()))
        row.update(fields)
    return apply


def step(route, number, **fields):
    return change({"Route": route, "Step": str(number)}, **fields)


class ProposalFixtures(unittest.TestCase):
    def run_fixture(self, filename, modify, exit_code):
        read = validator.read_csv

        def fixture(path):
            rows = read(path)
            if path.name == filename:
                modify(rows)
            return rows

        with patch.object(validator, "read_csv", fixture), patch.object(Path, "write_text") as write, \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(validator.main(), exit_code)
        report = json.loads(output.getvalue())
        self.assertEqual(report, json.loads(write.call_args.args[0]))
        return {f["code"]: f for f in report["findings"]}

    def test_unordered_rows_are_keyed_by_route_and_step(self):
        result = self.run_fixture(ROUTES, list.reverse, 0)
        for name in ("standard", "bridge", "clock"):
            self.assertEqual(result["routes." + name]["cumulativeXP"][-3:], [1180, 1460, 1880])
            self.assertEqual(result["routes." + name]["withHiddenXP"], 1960)
        for name in ("bridge", "clock"):
            data = result["routes.skipped_rewards_reachable"]["shortcuts"][name]
            self.assertEqual(data["masksChecked"], 16)
            self.assertEqual(data["failedMasks"], [])
            self.assertEqual(data["prefixXP"], [690, 570, 420, 230, 0])

    def test_invalid_routes(self):
        cases = [
            ("missing step", list.pop, "coverage"),
            ("duplicate step", step("bridge", 6, Step="5"), "bridge"),
            ("wrong entrance", step("clock", 3, WorldRouteId="sentry_route"), "clock"),
            ("unresolvable key", step("standard", 2, RewardId="missing"), "standard"),
            ("hidden mandatory", step("clock", 1, RewardId="c1_h01_lamplighter"), "clock"),
            ("duplicate key", step("bridge", 4, RewardId="c1_c02_clear"), "skipped_rewards_reachable"),
            ("fake bundle", step("clock", 3, RewardId="bonus_690"), "skipped_rewards_reachable"),
            ("clear required despite skip", step("clock", 3, GrantMode="direct", Trigger="clear:C1-02"), "skipped_rewards_reachable"),
            ("survey on standard", step("standard", 5, GrantMode="backfill", Trigger="claim:route_survey"), "standard"),
            ("early boss", step("bridge", 7, Trigger="clear:C1-04"), "bridge"),
        ]
        for label, edit, code in cases:
            with self.subTest(label):
                self.assertIs(self.run_fixture(ROUTES, edit, 1)["routes." + code]["ok"], False)

    def test_ledger_and_encounter_corruption(self):
        hidden = {"RewardId": "c1_h01_lamplighter"}
        cases = [
            (LEDGER, change(hidden, XP="81"), "ledger.hidden_separate"),
            (LEDGER, change(hidden, RepeatPolicy="always"), "ledger.once_only"),
            (LEDGER, change(hidden, RewardId="c1_c04_boss"), "ledger.ids_unique"),
            (LEDGER, change(hidden, XP="bad"), "input.invalid"),
            (ENCOUNTERS, list.pop, "chapter.encounter_nodes"),
            (ENCOUNTERS, change({"NodeId": "C1-H1"}, RewardSource="隐藏XP80–100"), "chapter.encounter_xp_matches_ledger"),
            (ENCOUNTERS, change({"NodeId": "C1-02"}, RewardSource="首通XP90"), "chapter.encounter_xp_matches_ledger"),
            (ENCOUNTERS, change({"NodeId": "C1-04"}, RewardSource="XP280+XP120"), "chapter.encounter_xp_matches_ledger"),
            (ENCOUNTERS, change({"NodeId": "C1-03"}, Enemies="ghost"), "chapter.enemy_refs_exist"),
        ]
        for filename, edit, code in cases:
            with self.subTest(filename=filename, code=code):
                self.assertIs(self.run_fixture(filename, edit, 1)[code]["ok"], False)

    def test_keep_total_but_move_xp_past_the_boss(self):
        def move(rows):
            change({"RewardId": "c1_q04_tower_briefing"}, XP="300")(rows)
            change({"RewardId": "c1_q05_chapter_close"}, XP="460")(rows)
        result = self.run_fixture(LEDGER, move, 1)
        self.assertTrue(result["ledger.matches_lv10_budget"]["ok"])
        self.assertFalse(result["routes.standard"]["ok"])

    def test_production_limits_and_unverified_runtime(self):
        for text, expected in (("while (profile.level < 10)", False), ("while (profile.level < 90)", None)):
            with self.subTest(text=text), patch.object(Path, "read_text", return_value=text):
                findings = []
                validator.validate_runtime(findings)
                statuses = {f["code"]: f["ok"] for f in findings}
                self.assertIs(statuses["runtime.level_cap"], expected)
                for code in ("chapter_graph", "quest_claim_api", "hidden_xp_atomic"):
                    self.assertIsNone(statuses["runtime." + code])


if __name__ == "__main__":
    unittest.main(verbosity=2)
