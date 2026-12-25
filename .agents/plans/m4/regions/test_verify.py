"""Negative cases mutate fresh copies in memory, never the draft CSVs."""

import copy
import unittest

from verify import load, validate


def mutate(data, changes):
    trial = copy.deepcopy(data)
    for table, key, column, value in changes:
        id_field = {'ledger': 'RewardId', 'nodes': 'NodeId', 'enemies': 'Id'}[table]
        row = next(row for row in trial[table] if row[id_field] == key)
        row[column] = value
    return trial


class InvalidDrafts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load()

    def test_total_matches_but_hidden_required_to_pass(self):
        # Move 1 XP to the final task. Budget unchanged; only routes with C1 rescue can still pass.
        changes = [('ledger', 'c2_q01_signal', 'XP', '1055'), ('ledger', 'c2_q05_close', 'XP', '414')]
        with self.assertRaisesRegex(ValueError, 'C2-02 blocked at Lv.14'):
            validate(mutate(self.data, changes))

    def test_all_extras_teach_skyfall_too_early(self):
        changes = [('nodes', 'C3-03', 'Side', 'C3-H1'), ('nodes', 'C3-04', 'Side', '')]
        with self.assertRaisesRegex(ValueError, 'skyfall timing'):
            validate(mutate(self.data, changes))

    def test_bad_fields(self):
        cases = [
            ('ledger', 'c2_q01_signal', 'RewardId', 'c1_c01_clear', 'duplicate or empty RewardId'),
            ('ledger', 'c2_q01_signal', 'Trigger', 'claim:chapter_close', 'duplicate or empty Trigger'),
            ('ledger', 'c3_c04_boss', 'RepeatPolicy', 'always', 'repeat or XP'),
            ('ledger', 'c4_q05_close', 'XP', '1540', 'C4 main budget'),
            ('ledger', 'c4_h01_star', 'XP', '3001', 'C4-H1 hidden XP'),
            ('ledger', 'c3_h01_ferry', 'Required', '1', 'required flag'),
            ('nodes', 'C2-B', 'RewardIds', 'c2_h01_shift', 'split entitlement'),
            ('nodes', 'C3-B', 'Next', 'C3-04', 'wrong edge'),
            ('nodes', 'C4-03', 'Next', 'C4-02', 'wrong edge'),
            ('nodes', 'C4-03', 'Side', '', 'hidden unreachable'),
            ('nodes', 'C4-04', 'RequiredLevel', '85', 'C4-04 blocked at Lv.84'),
            ('nodes', 'C2-H1', 'RequiredLevel', '31', 'C2-H1 blocked at Lv.30'),
            ('nodes', 'C2-03', 'Enemies', 'unlisted', 'enemy unlisted'),
            ('nodes', 'C2-04', 'Enemies', 'mine_slinger', 'C2-04 boss'),
            ('enemies', 'court_keeper', 'MaxHp', '0', 'stats'),
        ]
        for table, key, column, value, expected in cases:
            with self.subTest(key=key, column=column), self.assertRaisesRegex(ValueError, expected):
                validate(mutate(self.data, [(table, key, column, value)]))


if __name__ == '__main__':
    unittest.main()
