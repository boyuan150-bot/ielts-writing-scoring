import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from merge_result import main

SCORE = {'overall': 6.5, 'task': 6, 'coherence': 7, 'lexical': 6.5,
         'grammar': 6, 'overall_comment': '仅用于接口测试的虚构评价'}

class MergeResultTests(unittest.TestCase):
    def test_flat_judge_preserves_scores(self):
        result = json.loads(main(json.dumps(SCORE), '{"errors": []}')['result'])
        self.assertEqual(result['overall_band'], 6.5)
        self.assertEqual(result['band_scores']['task_achievement'], 6)

    def test_legacy_nested_result(self):
        result = json.loads(main(json.dumps({'最终结果': SCORE}), '{"errors": []}')['result'])
        self.assertEqual(result['overall_band'], 6.5)

    def test_json_code_fence(self):
        result = main('```json\n' + json.dumps(SCORE) + '\n```', '{"errors": []}')
        self.assertEqual(json.loads(result['result'])['overall_band'], 6.5)

    def test_missing_score_is_not_silently_zero(self):
        with self.assertRaises(ValueError):
            main('{"task": 6}', '{"errors": []}')

    def test_bad_json_is_not_silently_zero(self):
        with self.assertRaises(ValueError):
            main('not-json', '{"errors": []}')

    def test_out_of_range_and_nonfinite_rejected(self):
        for value in (10, -1, True, '6.5', float('nan')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                main(json.dumps({**SCORE, 'overall': value}), '{"errors": []}')

    def test_corrections_preserved(self):
        errors = {'errors': [{'type': '语法', 'original': 'He go.',
                              'correction': 'He goes.', 'explanation': '主谓一致'}]}
        result = json.loads(main(json.dumps(SCORE), json.dumps(errors))['result'])
        self.assertEqual(result['errors'], errors['errors'])

    def test_invalid_error_schema_rejected(self):
        for text in ('[]', '{}', '{"errors": "none"}', '{"errors": [1]}', 'not-json'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                main(json.dumps(SCORE), text)

if __name__ == '__main__': unittest.main()
