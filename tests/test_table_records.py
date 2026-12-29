"""校验页面提交的记录，保留错误行号。运行 python -m unittest discover -s tests。"""
import unittest
from pathlib import Path

import yaml

from validator.bom_reader import BOMReader
from validator.enhanced_rules import RuleFactory


class TableRecordsTest(unittest.TestCase):
    def setUp(self):
        self.reader = BOMReader()
        self.row = dict(parent_code='P1', child_code='C1', quantity='1', unit='EA',
                        bomviewaltsuid='A', order_type='A', work_order_category='A')

    def test_missing_codes_reach_required_checks(self):
        config = Path(__file__).resolve().parents[1] / 'config' / 'validation_rules.yaml'
        rules = RuleFactory.create_rules_from_config(
            yaml.safe_load(config.read_text(encoding='utf-8')), mode='standard'
        )
        for blank in ('', '  ', None):
            with self.subTest(blank=blank):
                partial = dict(self.row, parent_code=blank, child_code=blank)
                items = self.reader.read_records([self.row, partial, self.row])
                self.assertEqual([item.row_number for item in items], [2, 3, 4])
                errors = [rule.validate(items[1], {}) for rule in rules
                          if rule.rule_id in ('VR001', 'VR002')]
                self.assertCountEqual([(err.row_number, err.field) for err in errors],
                                      [(3, 'parent_code'), (3, 'child_code')])

    def test_whitespace_only_row_is_not_a_record(self):
        empty = dict.fromkeys(self.row, '  ')
        items = self.reader.read_records([empty, self.row])
        self.assertEqual([(item.row_number, item.child_code) for item in items], [(3, 'C1')])
