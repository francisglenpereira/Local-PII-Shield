"""W10/W11: generator determinism, guide compliance, family-disjoint split, validator negatives."""
import copy
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'research'))
import generate_dataset as G  # noqa: E402


class TestDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = G.generate()
        cls.records = [r for recs in cls.data.values() for r in recs]

    def test_deterministic(self):
        self.assertEqual(G.generate(), self.data)
        self.assertNotEqual(G.generate(seed=7)['test'][0]['text'], self.data['test'][0]['text'])

    def test_sizes_and_negative_ratio(self):
        main = self.data['dev'] + self.data['test']
        per_slice = Counter(r['slice'] for r in main)
        self.assertEqual(per_slice, {s: 750 for s in G.SLICES})
        self.assertEqual(len(self.data['challenge']), 300)
        for s in G.SLICES:
            neg = sum(1 for r in main if r['slice'] == s and not r['gold'])
            self.assertAlmostEqual(neg / 750, 0.20, delta=0.01)

    def test_family_disjoint_split_roughly_30_70(self):
        dev_f = {r['template_family_id'] for r in self.data['dev']}
        test_f = {r['template_family_id'] for r in self.data['test']}
        self.assertFalse(dev_f & test_f)
        self.assertAlmostEqual(len(self.data['dev']) / 3000, 0.30, delta=0.03)

    def test_all_records_valid(self):
        self.assertEqual(G.validate(self.records), [])

    def test_gold_surfaces_are_the_inserted_values(self):
        for r in self.records:
            for g in r['gold']:
                surface = r['text'][g['start']:g['end']]
                if g['label'] == 'EMAIL':
                    self.assertIn('@', surface)
                if g['label'] == 'POSTAL_CODE':
                    self.assertEqual(len(surface), 6)

    def test_each_label_has_at_least_100_test_entities(self):
        counts = Counter(g['label'] for r in self.data['test'] for g in r['gold'])
        for label in G.LABELS:
            self.assertGreaterEqual(counts[label], 100, label)

    def test_validator_catches_errors(self):
        base = next(r for r in self.data['test'] if r['slice'] == 'S1' and r['gold'])
        cases = {
            'bad offsets': lambda r: r['gold'][0].update(end=len(r['text']) + 5),
            'whitespace edge': lambda r: r['gold'][0].update(start=r['gold'][0]['start'] - 1),
            'unknown label': lambda r: r['gold'][0].update(label='LOCATION'),
            'S1 Devanagari': lambda r: r.update(text=r['text'] + ' नमस्ते'),
            'Kannada': lambda r: r.update(text=r['text'] + ' ರ'),
            'not synthetic': lambda r: r.update(synthetic=False),
        }
        for name, mutate in cases.items():
            with self.subTest(name=name):
                r = copy.deepcopy(base); mutate(r)
                self.assertTrue(G.validate([r]), name)
        dup = copy.deepcopy(base); crossing = copy.deepcopy(base)
        crossing.update(record_id='x', split='dev')
        self.assertTrue(any('crosses' in e for e in G.validate([base, crossing])))
        self.assertTrue(any('duplicate' in e for e in G.validate([base, dup])))


if __name__ == '__main__':
    unittest.main()
