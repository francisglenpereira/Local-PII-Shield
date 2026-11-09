"""W04: GLiNER adapter offsets, label mapping and chunking (fake predictor; no torch needed).

A real-model smoke test runs only with PII_RUN_MODEL_TESTS=1 and the pinned model present.
"""
import os
import re
import unittest

from pii.gliner_adapter import GlinerAdapter, ModelUnavailable, MODEL_DIR, windows

NAMES = ['Sita Rao', 'सीता राव', 'demo@example.invalid']


def fake_predictor(text, labels, threshold):
    """Finds fixed fictional strings; also emits an unknown label that must be ignored."""
    out = []
    for value, label in [('Sita Rao', 'person'), ('सीता राव', 'person'), ('demo@example.invalid', 'email'),
                         ('Demo Nagar', 'city')]:
        for m in re.finditer(re.escape(value), text):
            out.append({'start': m.start(), 'end': m.end(), 'text': value, 'label': label, 'score': 0.9})
    return out


class TestWindows(unittest.TestCase):
    def test_short_text_is_one_window(self):
        self.assertEqual(windows('a b c', 10, 3), [(0, 5)])
        self.assertEqual(windows('', 10, 3), [])

    def test_windows_overlap_and_cover_every_word(self):
        text = ' '.join(f'w{i}' for i in range(25))
        wins = windows(text, 10, 4)
        self.assertEqual(wins[0][0], 0)
        self.assertEqual(wins[-1][1], len(text))
        for (a1, b1), (a2, b2) in zip(wins, wins[1:]):
            self.assertLess(a2, b1)  # overlap
        for m in re.finditer(r'\S+', text):
            self.assertTrue(any(a <= m.start() and m.end() <= b for a, b in wins))

    def test_window_edges_fall_on_word_boundaries(self):
        text = 'मेरा नाम सीता है ' * 20 + '😀 end'
        for a, b in windows(text, 7, 2):
            self.assertTrue(a == 0 or text[a - 1].isspace())
            self.assertTrue(b == len(text) or text[b].isspace())


class TestAdapter(unittest.TestCase):
    def adapter(self, **kw):
        return GlinerAdapter(predictor=fake_predictor, **kw)

    def spans(self, text, **kw):
        return [(e.label, text[e.start:e.end], e.source) for e in self.adapter(**kw).predict(text)]

    def test_label_mapping_and_unknown_labels_ignored(self):
        text = 'Mera naam Sita Rao hai, Demo Nagar se. Email demo@example.invalid.'
        self.assertEqual(self.spans(text), [('PERSON', 'Sita Rao', 'model'), ('EMAIL', 'demo@example.invalid', 'model')])

    def test_offsets_exact_with_emoji_and_devanagari(self):
        text = '😀😀 मेरा नाम सीता राव है। Sita Rao too.'
        ents = self.adapter().predict(text)
        self.assertEqual([text[e.start:e.end] for e in ents], ['सीता राव', 'Sita Rao'])

    def test_long_text_entity_straddling_window_boundary_found_once(self):
        filler = ['lorem'] * 400
        for pos in (8, 9, 10, 11, 37, 150, 391):  # around window edges for window=10, overlap=3
            words = filler[:pos] + ['Sita', 'Rao'] + filler[pos:]
            text = ' '.join(words)
            with self.subTest(pos=pos):
                got = self.spans(text, window_words=10, overlap_words=3)
                self.assertEqual(got, [('PERSON', 'Sita Rao', 'model')])
                start = text.index('Sita Rao')
                ent = self.adapter(window_words=10, overlap_words=3).predict(text)[0]
                self.assertEqual((ent.start, ent.end), (start, start + 8))

    def test_repeated_mentions_across_windows_all_kept(self):
        text = ' '.join(['Sita Rao'] + ['lorem'] * 50 + ['Sita Rao'] + ['lorem'] * 50 + ['Sita Rao'])
        got = self.spans(text, window_words=12, overlap_words=4)
        self.assertEqual(len(got), 3)

    def test_misaligned_model_offsets_are_rejected(self):
        bad = lambda text, labels, threshold: [{'start': 0, 'end': 3, 'text': 'XYZ', 'label': 'person', 'score': 0.9},
                                               {'start': 5, 'end': 99, 'text': 'x', 'label': 'person', 'score': 0.9}]
        a = GlinerAdapter(predictor=bad)
        self.assertEqual(a.predict('abcdefgh'), [])
        self.assertEqual(a.last_offset_rejections, 2)

    def test_threshold_and_input_limits(self):
        a = self.adapter()
        self.assertEqual(a.predict(''), [])
        with self.assertRaises(ValueError):
            a.predict('x' * 10_001)

    def test_unavailable_model_reports_state_without_text(self):
        a = GlinerAdapter(model_dir=MODEL_DIR.parent / 'does-not-exist')
        self.assertEqual(a.status()['state'], 'not_installed')
        with self.assertRaises(ModelUnavailable) as ctx:
            a.predict('Mera naam Sita Rao hai')
        self.assertNotIn('Sita', str(ctx.exception))
        s = a.status()
        self.assertEqual((s['model_id'], s['device'], s['offline_runtime']), ('urchade/gliner_multi-v2.1', 'cpu', True))

    def test_predictor_errors_surface_as_unavailable_without_text(self):
        def boom(text, labels, threshold):
            raise RuntimeError('internal failure while reading ' + text)
        a = GlinerAdapter(predictor=boom)
        with self.assertRaises(ModelUnavailable) as ctx:
            a.predict('Mera naam Sita Rao hai')
        self.assertNotIn('Sita', str(ctx.exception))


@unittest.skipUnless(os.environ.get('PII_RUN_MODEL_TESTS') == '1' and (MODEL_DIR / 'model.safetensors').exists(),
                     'set PII_RUN_MODEL_TESTS=1 with the pinned model downloaded')
class TestRealModel(unittest.TestCase):
    def test_real_model_offline_offsets(self):
        a = GlinerAdapter()
        a.load()
        self.assertEqual(a.status()['state'], 'ready')
        text = 'My name is Ravi Kumar. ' + 'lorem ipsum ' * 200 + 'Mera naam Sita Rao hai.'
        ents = a.predict(text)
        self.assertEqual(a.last_offset_rejections, 0)
        for e in ents:
            self.assertTrue(0 <= e.start < e.end <= len(text))


if __name__ == '__main__':
    unittest.main()
