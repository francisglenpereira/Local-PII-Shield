"""M4: static safety checks on the plain-JS UI (no DOM runtime needed)."""
import re
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / 'web'


class TestWebStatic(unittest.TestCase):
    def read(self, name):
        return (WEB / name).read_text(encoding='utf-8')

    def test_no_unsafe_html_sinks_or_storage(self):
        for name in ('app.js', 'spans.js'):
            src = self.read(name)
            for forbidden in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write',
                              'eval(', 'new Function', 'localStorage', 'sessionStorage', 'indexedDB',
                              'document.cookie'):
                with self.subTest(file=name, forbidden=forbidden):
                    self.assertNotIn(forbidden, src)

    def test_no_remote_urls_in_ui(self):
        for name in ('index.html', 'app.js', 'spans.js', 'style.css'):
            with self.subTest(file=name):
                self.assertIsNone(re.search(r'(?:https?:)?//[A-Za-z0-9.-]+\.[A-Za-z]{2,}', self.read(name)))

    def test_scores_not_shown_as_percentages(self):
        self.assertNotIn('*100', self.read('app.js').replace(' ', ''))

    def test_spans_script_loaded_before_app(self):
        html = self.read('index.html')
        self.assertLess(html.index('src="/spans.js"'), html.index('src="/app.js"'))


if __name__ == '__main__':
    unittest.main()
