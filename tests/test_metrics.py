"""W12: metric definitions checked against a hand-calculated fixture (plan §12.4)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'research'))
import metrics as M  # noqa: E402
from baselines.naive_rules import naive_detect  # noqa: E402

# 'Sita Rao mail a@b.co' : gold PERSON[0,8], EMAIL[14,20]
R1 = {'record_id': 'r1', 'template_family_id': 'f1', 'slice': 'S1', 'text': 'Sita Rao mail a@b.co',
      'gold': [{'start': 0, 'end': 8, 'label': 'PERSON'}, {'start': 14, 'end': 20, 'label': 'EMAIL'}]}
R2 = {'record_id': 'r2', 'template_family_id': 'f2', 'slice': 'S2', 'text': 'no pii here', 'gold': []}
PRED = {'r1': [(0, 4, 'PERSON'), (9, 13, 'PHONE'), (14, 20, 'EMAIL')], 'r2': [(0, 2, 'PERSON')]}


class TestMetrics(unittest.TestCase):
    def setUp(self):
        self.m = M.evaluate([R1, R2], PRED)

    def test_exact_counts_and_prf(self):
        o = self.m['overall']
        self.assertEqual((o['tp'], o['fp'], o['fn']), (1, 3, 1))
        self.assertAlmostEqual(o['precision'], 1 / 4)
        self.assertAlmostEqual(o['recall'], 1 / 2)
        self.assertAlmostEqual(o['f1'], 2 * (1 / 4) * (1 / 2) / (1 / 4 + 1 / 2))

    def test_relaxed_iou(self):
        self.assertEqual(self.m['overall']['relaxed_tp'], 2)  # PERSON IoU 4/8 = 0.5 counts

    def test_per_class_and_slice(self):
        self.assertEqual(self.m['per_class']['EMAIL']['tp'], 1)
        self.assertEqual(self.m['per_class']['PERSON']['fn'], 1)
        self.assertIsNone(self.m['per_class']['ADDRESS']['precision'])  # zero denominator
        self.assertEqual(self.m['per_slice']['S2']['fp'], 1)

    def test_leakage_and_over_redaction(self):
        o = self.m['overall']
        self.assertEqual((o['gold_entities'], o['leaked_entities']), (2, 1))
        self.assertAlmostEqual(o['entity_leakage_rate'], 0.5)
        self.assertEqual((o['pii_prompts'], o['leaked_prompts']), (1, 1))
        self.assertEqual((o['pii_free_prompts'], o['falsely_redacted_prompts']), (1, 1))
        self.assertAlmostEqual(o['chars_outside_gold_rate'], (4 + 2) / (4 + 4 + 6 + 2))
        self.assertEqual(self.m['per_class']['PERSON']['leaked'], 1)

    def test_cluster_bootstrap_is_seeded_and_bounded(self):
        a = M.bootstrap([R1, R2], {'X': PRED, 'Y': {'r1': [], 'r2': []}}, resamples=200, seed=1)
        b = M.bootstrap([R1, R2], {'X': PRED, 'Y': {'r1': [], 'r2': []}}, resamples=200, seed=1)
        self.assertEqual(a, b)
        lo, hi = a['X']['entity_leakage_rate']
        self.assertTrue(0 <= lo <= hi <= 1)
        self.assertIn('X-Y', a['paired_diff'])

    def test_naive_baseline_has_no_context_or_unicode_digits(self):
        t = 'value 560001 and ९०००००००००'
        labels = [l for _, _, l in naive_detect(t)]
        self.assertEqual(labels, ['POSTAL_CODE'])  # ASCII six digits without cue; Devanagari phone missed


if __name__ == '__main__':
    unittest.main()
