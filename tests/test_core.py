import unittest
from pii.core import Entity, rules_detect, sanitize, reconcile, _ascii_digits

class TestCore(unittest.TestCase):
    def test_email(self):
        text='Send this to demo@example.invalid'
        e=rules_detect(text)
        self.assertTrue(any(x.label=='EMAIL' and text[x.start:x.end]=='demo@example.invalid' for x in e))
    def test_phone_digits_devanagari(self):
        text='फोन ' + '९' + '०' * 9
        self.assertTrue(any(e.label=='PHONE' for e in rules_detect(text)))
    def test_phone_mixed_ascii_devanagari_digits(self):
        text='mobile ' + '9' + '०' * 9
        self.assertTrue(any(e.label=='PHONE' for e in rules_detect(text)))
    def test_pin_requires_cue(self):
        self.assertTrue(any(e.label=='POSTAL_CODE' for e in rules_detect('PIN ५६०००१')))
        self.assertFalse(any(e.label=='POSTAL_CODE' for e in rules_detect('The value 560001 is here')))
    def test_aadhaar_like_context(self):
        self.assertTrue(any(e.label=='ID_LIKE' for e in rules_detect('aadhaar 0123 4567 8901')))
    def test_person_cue(self):
        self.assertTrue(any(e.label=='PERSON' for e in rules_detect('My name is Ravi Kumar.')))
    def test_overlap_prioritizes_email(self):
        s='ravi@example.invalid'
        e=reconcile(s,[Entity(0,len(s),'EMAIL',.9,'rules'),Entity(0,4,'PERSON',.99,'manual')])
        self.assertEqual([x.label for x in e], ['EMAIL'])
    def test_emoji_unicode_and_redaction(self):
        s='😀 मेरा ईमेल demo@example.invalid है'
        e=rules_detect(s)
        out, mapping=sanitize(s,e)
        self.assertNotIn('demo@example.invalid',out)
        self.assertEqual(s[e[0].start:e[0].end],'demo@example.invalid')
        self.assertEqual(len(mapping),1)
    def test_placeholder_collision(self):
        text='Existing [PII_EMAIL_1] and demo@example.invalid'
        out,_=sanitize(text,rules_detect(text))
        self.assertIn('[PII_EMAIL_1]',out)
        self.assertIn('[PII_EMAIL_2]',out)
    def test_no_echo_in_mapping(self):
        s='demo@example.invalid'
        _,mapping=sanitize(s,rules_detect(s))
        self.assertNotIn(s,str(mapping))
    def test_deterministic(self):
        t='call ' + '9' + '0' * 9 + ' or email demo@example.invalid'
        self.assertEqual(rules_detect(t),rules_detect(t))
    def test_digit_normalization_does_not_move_offsets(self):
        # Language-neutral: Devanagari digits + full-width digits (U+FF11..), emoji before them.
        s='😀 १२३४ １２'
        normalized=_ascii_digits(s)
        self.assertEqual(len(s),len(normalized))
        self.assertEqual(normalized,'😀 1234 12')


EMAIL_VALUE='demo@example.invalid'


class TestEmailBoundaries(unittest.TestCase):
    """M1: an email followed by sentence punctuation must still be found, with an exact span."""

    def assertExactEmail(self, text, expected=EMAIL_VALUE):
        spans=[text[e.start:e.end] for e in rules_detect(text) if e.label=='EMAIL']
        self.assertEqual(spans,[expected],msg=f'EMAIL spans for {text!r}')

    def test_email_followed_by_punctuation(self):
        for suffix in ['.', '..', '...', ',', ';', ':', '!', '?', ')', '।', '. Next sentence', '']:
            with self.subTest(suffix=suffix):
                self.assertExactEmail('Mail '+EMAIL_VALUE+suffix)

    def test_email_inside_parentheses_and_devanagari_sentence(self):
        self.assertExactEmail('('+EMAIL_VALUE+').')
        self.assertExactEmail('मेरा ईमेल '+EMAIL_VALUE+'।')

    def test_email_with_subdomain_and_plus_tag_at_sentence_end(self):
        value='first.last+tag@mail.example.invalid'
        self.assertExactEmail('Write to '+value+'.', expected=value)

    def test_default_ui_demo_prompt_email_detected(self):
        # Same text as the textarea default in web/index.html.
        text=('My name is Ravi Kumar. Please email me at ravi@example.invalid. '
              'Mera phone number [fictional number] hai. मेरा पिन ५६०००१ है.')
        self.assertExactEmail(text, expected='ravi@example.invalid')
        out,_=sanitize(text,rules_detect(text))
        self.assertNotIn('ravi@example.invalid',out)
        self.assertIn('[PII_EMAIL_1].',out)  # the full stop survives sanitization

    def test_email_negative_controls(self):
        for text in ['user@', '@example.invalid', 'demo@example.', 'demo@localhost.', 'no email here.']:
            with self.subTest(text=text):
                self.assertFalse(any(e.label=='EMAIL' for e in rules_detect(text)))


if __name__=='__main__': unittest.main()
