"""W05: deterministic B4 hybrid reconciliation (plan §8.6). Fictional values only."""
import random
import unittest

from pii.core import Entity, rules_detect
from pii.hybrid import hybrid_merge


def E(text, value, label, source, score=0.9, nth=0):
    start = -1
    for _ in range(nth + 1):
        start = text.index(value, start + 1)
    return Entity(start, start + len(value), label, score, source)


def show(text, ents):
    return [(e.label, text[e.start:e.end], e.source) for e in ents]


class TestHybrid(unittest.TestCase):
    def test_rule_format_span_beats_truncated_model_span(self):
        t = 'Email demo@example.invalid now'
        out = hybrid_merge(t, [E(t, 'demo@example.invalid', 'EMAIL', 'rules')], [E(t, 'demo@example', 'EMAIL', 'model')])
        self.assertEqual(show(t, out), [('EMAIL', 'demo@example.invalid', 'rules')])

    def test_rule_label_beats_model_mislabel(self):
        t = 'Call 9000000000 today'
        out = hybrid_merge(t, [E(t, '9000000000', 'PHONE', 'rules')], [E(t, '9000000000', 'POSTAL_CODE', 'model')])
        self.assertEqual(show(t, out), [('PHONE', '9000000000', 'rules')])

    def test_agreement_marked_hybrid(self):
        t = 'Mera naam Sita Rao hai'
        out = hybrid_merge(t, [E(t, 'Sita Rao', 'PERSON', 'cue', .65)], [E(t, 'Sita Rao', 'PERSON', 'model')])
        self.assertEqual(show(t, out), [('PERSON', 'Sita Rao', 'hybrid')])

    def test_model_adds_names_rules_cannot_see(self):
        t = 'रवि कुमार ने फोन किया'
        out = hybrid_merge(t, [], [E(t, 'रवि कुमार', 'PERSON', 'model')])
        self.assertEqual(show(t, out), [('PERSON', 'रवि कुमार', 'model')])

    def test_longer_person_span_wins_among_person_candidates(self):
        t = 'Mera naam Sita Rao Demo hai'
        out = hybrid_merge(t, [E(t, 'Sita Rao', 'PERSON', 'cue', .65)], [E(t, 'Sita Rao Demo', 'PERSON', 'model', .6)])
        self.assertEqual(show(t, out), [('PERSON', 'Sita Rao Demo', 'model')])

    def test_address_trimmed_before_rule_postal_code(self):
        t = 'Send to 12 Fictional Lane, Demo Nagar, PIN 560001.'
        out = hybrid_merge(t, [E(t, '560001', 'POSTAL_CODE', 'rules')],
                           [E(t, '12 Fictional Lane, Demo Nagar, PIN 560001', 'ADDRESS', 'model')])
        self.assertEqual(show(t, out), [('ADDRESS', '12 Fictional Lane, Demo Nagar', 'model'),
                                        ('POSTAL_CODE', '560001', 'rules')])

    def test_person_inside_email_dropped(self):
        t = 'Mail asha@example.invalid'
        out = hybrid_merge(t, [E(t, 'asha@example.invalid', 'EMAIL', 'rules')], [E(t, 'asha', 'PERSON', 'model')])
        self.assertEqual(show(t, out), [('EMAIL', 'asha@example.invalid', 'rules')])

    def test_model_structured_labels_need_plausible_surface(self):
        t = 'Email demo please, call 9000000000, code ABC'
        out = hybrid_merge(t, [], [E(t, 'demo', 'EMAIL', 'model'), E(t, '9000000000', 'PHONE', 'model'),
                                   E(t, 'ABC', 'ID_LIKE', 'model')])
        self.assertEqual(show(t, out), [('PHONE', '9000000000', 'model')])

    def test_model_structured_label_does_not_override_rule(self):
        t = 'aadhaar 0123 4567 8901'
        out = hybrid_merge(t, rules_detect(t), [E(t, '0123 4567 8901', 'PHONE', 'model')])
        self.assertEqual(show(t, out), [('ID_LIKE', '0123 4567 8901', 'rules')])

    def test_output_invariants_on_random_inputs(self):
        rng = random.Random(2026)
        labels = ['PERSON', 'ADDRESS', 'EMAIL', 'PHONE', 'POSTAL_CODE', 'ID_LIKE']
        t = 'x9 ' * 60
        for _ in range(200):
            def rand(source):
                s = rng.randrange(0, len(t) - 2)
                return Entity(s, rng.randrange(s + 1, min(len(t), s + 20) + 1), rng.choice(labels), rng.random(), source)
            rules = [rand(rng.choice(['rules', 'cue'])) for _ in range(rng.randrange(0, 6))]
            model = [rand('model') for _ in range(rng.randrange(0, 6))]
            out = hybrid_merge(t, rules, model)
            self.assertEqual(out, hybrid_merge(t, list(reversed(rules)), list(reversed(model))))  # order-independent
            for a, b in zip(out, out[1:]):
                self.assertLessEqual(a.end, b.start)  # sorted, non-overlapping
            for e in out:
                self.assertTrue(0 <= e.start < e.end <= len(t))


if __name__ == '__main__':
    unittest.main()
