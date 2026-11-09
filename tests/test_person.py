"""M2: PERSON cue boundaries. All names are fictional placeholders.

Annotation policy (plan §11.5): name only; exclude honorifics, `-ji`, Hindi
postpositions/copulas (`hai`, `है`, `ko`, ...) and sentence punctuation (`।`).
"""
import unittest
from pii.core import rules_detect


def person_spans(text):
    return [(e.start, e.end, text[e.start:e.end]) for e in rules_detect(text) if e.label == 'PERSON']


class TestPersonBoundaries(unittest.TestCase):
    def assertPerson(self, text, *names):
        spans = person_spans(text)
        self.assertEqual([s[2] for s in spans], list(names), msg=f'PERSON spans for {text!r}')
        for start, end, value in spans:  # offsets point into the ORIGINAL string
            self.assertEqual(text.index(value, start), start)
            self.assertEqual(end - start, len(value))

    def test_english(self):
        cases = {
            'My name is Ravi Kumar.': 'Ravi Kumar',
            'My name is Ravi Kumar Sharma, from the demo team.': 'Ravi Kumar Sharma',
            'My name is Ravi and I study CSE.': 'Ravi',
            'my name is ravi kumar and email demo@example.invalid': 'ravi kumar',
            'My name is Ravi but friends call me R.': 'Ravi',
            'My name is Dr. Ravi Kumar.': 'Ravi Kumar',
            'Name: Asha Demo': 'Asha Demo',
        }
        for text, name in cases.items():
            with self.subTest(text=text):
                self.assertPerson(text, name)

    def test_hinglish(self):
        cases = {
            'Mera naam Sita Rao hai.': 'Sita Rao',
            'mera nam Sita hai': 'Sita',
            'Mera naam hai Sita Rao.': 'Sita Rao',
            'mera naam sita rao hai aur main student hoon': 'sita rao',
            'Mera naam Sita ji hai': 'Sita',
        }
        for text, name in cases.items():
            with self.subTest(text=text):
                self.assertPerson(text, name)

    def test_hindi_devanagari(self):
        cases = {
            'मेरा नाम सीता है': 'सीता',
            'मेरा नाम सीता।': 'सीता',
            'मेरा नाम सीता राव है।': 'सीता राव',
            'मेरा नाम है सीता': 'सीता',
            'मेरा नाम लक्ष्मी है।': 'लक्ष्मी',   # conjunct with virama stays intact
            'नाम: सीता राव': 'सीता राव',
        }
        for text, name in cases.items():
            with self.subTest(text=text):
                self.assertPerson(text, name)

    def test_offsets_after_emoji_and_mixed_script(self):
        text = '😀 Hello. मेरा नाम सीता राव है। Email demo@example.invalid.'
        spans = person_spans(text)
        self.assertEqual([s[2] for s in spans], ['सीता राव'])
        start = text.index('सीता')
        self.assertEqual(spans[0][:2], (start, start + len('सीता राव')))

    def test_no_name_after_cue(self):
        for text in ['My name is', 'My name is .', 'Mera naam hai.', 'मेरा नाम है।', 'mera naam hai aur']:
            with self.subTest(text=text):
                self.assertEqual(person_spans(text), [])


if __name__ == '__main__':
    unittest.main()
