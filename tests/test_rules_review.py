"""M3: rule boundaries, cue word-boundaries, ID/PAN cues, and reviewed-span precedence.

All values are fictional/format-only (e.g. 9000000000, ABCDE1234F, 0123 4567 8901).
"""
import unittest
from pii.core import Entity, rules_detect, sanitize, reconcile


def spans(text, label):
    return [text[e.start:e.end] for e in rules_detect(text) if e.label == label]


class TestPhoneBoundaries(unittest.TestCase):
    def test_no_trailing_separator_in_span(self):
        cases = {
            'call 9000000000 .': '9000000000',
            'call 9000000000 \n next': '9000000000',
            'call +91 90000 00000.': '+91 90000 00000',
            'call +91-90000-00000 - thanks': '+91-90000-00000',
            'फोन ९००००००००० ।': '९०००००००००',
        }
        for text, value in cases.items():
            with self.subTest(text=text):
                self.assertEqual(spans(text, 'PHONE'), [value])


class TestContextCues(unittest.TestCase):
    def test_postal_cue_must_be_a_whole_word(self):
        for text in ['spinning class fee 560001 rupees', 'Lupin batch 560001', 'zipper size 560001']:
            with self.subTest(text=text):
                self.assertEqual(spans(text, 'POSTAL_CODE'), [])

    def test_postal_cues_still_work(self):
        for text in ['PIN 560001', 'pincode: 560001', 'Postal code 560001', 'Zip 560001',
                     'पिनकोड ५६०००१', 'मेरा पिन ५६०००१ है']:
            with self.subTest(text=text):
                self.assertEqual(len(spans(text, 'POSTAL_CODE')), 1)

    def test_id_cues_from_plan(self):
        # Plan §8.3: aadhaar, aadhar, आधार, ID, PAN, पहचान
        for text in ['ID 0123 4567 8901', 'my id: 0123-4567-8901', 'पहचान 0123 4567 8901',
                     'आधार ०१२३ ४५६७ ८९०१', 'aadhar 012345678901']:
            with self.subTest(text=text):
                self.assertEqual(len(spans(text, 'ID_LIKE')), 1)

    def test_id_cue_must_be_a_whole_word(self):
        for text in ['paid 0123 4567 8901', 'avoid 0123 4567 8901', 'Japan 0123 4567 8901']:
            with self.subTest(text=text):
                self.assertEqual(spans(text, 'ID_LIKE'), [])

    def test_pan_format_with_cue(self):
        self.assertEqual(spans('PAN ABCDE1234F', 'ID_LIKE'), ['ABCDE1234F'])
        self.assertEqual(spans('pan card: ABCDE1234F.', 'ID_LIKE'), ['ABCDE1234F'])
        self.assertEqual(spans('मेरी पहचान ABCDE1234F है', 'ID_LIKE'), ['ABCDE1234F'])

    def test_pan_format_negatives(self):
        for text in ['code ABCDE1234F', 'Japan ABCDE1234F', 'PAN ABCDE12345', 'PAN XABCDE1234F', 'PAN abcde1234f']:
            with self.subTest(text=text):
                self.assertEqual(spans(text, 'ID_LIKE'), [])

    def test_contextual_id_outranks_phone(self):
        # Plan §8.6.3: a high-context ID_LIKE outranks a numeric PHONE when spans collide.
        text = 'aadhaar 90000 00000 00'
        found = [(e.label, text[e.start:e.end]) for e in rules_detect(text)]
        self.assertEqual(found, [('ID_LIKE', '90000 00000 00')])


class TestReviewedSpanPrecedence(unittest.TestCase):
    """Plan §8.6.2/5: manual reviewed choices win; never double-mask; never redact less than selected."""

    def test_manual_label_beats_automatic_label_on_same_span(self):
        text = 'call 9000000000 now'
        out, mapping = sanitize(text, [Entity(5, 15, 'PHONE', .92, 'rules'), Entity(5, 15, 'ID_LIKE', 1.0, 'manual')])
        self.assertEqual(out, 'call [PII_ID_LIKE_1] now')
        self.assertEqual(len(mapping), 1)

    def test_manual_extension_of_automatic_span_is_kept(self):
        text = 'Mera naam Sita Rao Demo hai'
        auto = Entity(10, 18, 'PERSON', .65, 'cue')        # 'Sita Rao'
        manual = Entity(10, 23, 'PERSON', 1.0, 'manual')   # 'Sita Rao Demo'
        out, mapping = sanitize(text, [auto, manual])
        self.assertEqual(out, 'Mera naam [PII_PERSON_1] hai')
        self.assertEqual(mapping[0]['end'], 23)

    def test_nested_manual_span_does_not_shrink_redaction(self):
        text = 'Email ravi@example.invalid now'
        out, mapping = sanitize(text, [Entity(6, 26, 'EMAIL', .99, 'rules'), Entity(6, 10, 'PERSON', 1.0, 'manual')])
        self.assertEqual(out, 'Email [PII_EMAIL_1] now')
        self.assertNotIn('example.invalid', out)
        self.assertEqual(len(mapping), 1)

    def test_partial_overlap_is_unioned_not_dropped(self):
        text = 'aa Sita Rao Demo bb'
        out, mapping = sanitize(text, [Entity(3, 11, 'PERSON', .65, 'cue'), Entity(8, 16, 'PERSON', 1.0, 'manual')])
        self.assertEqual(out, 'aa [PII_PERSON_1] bb')
        self.assertEqual((mapping[0]['start'], mapping[0]['end']), (3, 16))

    def test_duplicate_spans_masked_once(self):
        text = 'Email demo@example.invalid'
        e = Entity(6, 26, 'EMAIL', .99, 'rules')
        out, mapping = sanitize(text, [e, Entity(6, 26, 'EMAIL', 1.0, 'manual'), e])
        self.assertEqual(out, 'Email [PII_EMAIL_1]')
        self.assertEqual(len(mapping), 1)

    def test_adjacent_spans_stay_separate(self):
        text = 'ab'
        out, mapping = sanitize(text, [Entity(0, 1, 'PERSON', 1, 'manual'), Entity(1, 2, 'PERSON', 1, 'manual')])
        self.assertEqual(out, '[PII_PERSON_1][PII_PERSON_2]')

    def test_invalid_reviewed_spans_rejected(self):
        for bad in [Entity(5, 2, 'EMAIL', 1, 'manual'), Entity(-1, 2, 'EMAIL', 1, 'manual'),
                    Entity(0, 99, 'EMAIL', 1, 'manual'), Entity(0, 1, 'LOCATION', 1, 'manual')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                sanitize('short text', [bad])

    def test_automatic_proposals_still_use_priority_table(self):
        # reconcile() is for automatic proposals before review; unchanged behaviour.
        s = 'ravi@example.invalid'
        kept = reconcile(s, [Entity(0, len(s), 'EMAIL', .9, 'rules'), Entity(0, 4, 'PERSON', .99, 'manual')])
        self.assertEqual([k.label for k in kept], ['EMAIL'])


if __name__ == '__main__':
    unittest.main()
