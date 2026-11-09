"""Static pre-flight checks for paper/main.tex (used because no LaTeX toolchain is installed).

Checks: cite keys exist in references.bib, every \\ref has a \\label, every result macro is defined
in generated/numbers.tex, braces balance, ASCII-only source (pdfLaTeX-safe), approximate length.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
tex = (HERE / 'main.tex').read_text(encoding='utf-8')
bib = (HERE / 'references.bib').read_text(encoding='utf-8')
nums = (HERE / 'generated' / 'numbers.tex').read_text(encoding='utf-8')
problems = []
keys = set(re.findall(r'@\w+\{([^,]+),', bib))
cites = {k.strip() for c in re.findall(r'\\cite\{([^}]+)\}', tex) for k in c.split(',')}
if cites - keys:
    problems.append(f'missing bib keys: {cites - keys}')
if keys - cites:
    problems.append(f'uncited bib entries: {keys - cites}')
labels, refs = set(re.findall(r'\\label\{([^}]+)\}', tex)), set(re.findall(r'\\ref\{([^}]+)\}', tex))
if refs - labels:
    problems.append(f'unresolved refs: {refs - labels}')
defined = set(re.findall(r'\\newcommand\{\\(\w+)\}', nums))
used = set(re.findall(r'\\((?:B|Diff|N|Model|Person|Addr|Phone)[A-Za-z]+)', tex)) - {'NTest', 'NDev', 'NChal', 'NTestFam'} | \
       ({'NTest', 'NDev', 'NChal', 'NTestFam'} & set(re.findall(r'\\(N[A-Za-z]+)', tex)))
if used - defined:
    problems.append(f'undefined result macros: {sorted(used - defined)}')
if tex.count('{') != tex.count('}'):
    problems.append('unbalanced braces')
nonascii = sorted({c for c in tex if ord(c) > 127})
if nonascii:
    problems.append(f'non-ASCII characters: {nonascii}')
body = tex[tex.index('\\begin{abstract}'):tex.index('\\bibliographystyle')]
body = re.sub(r'\\begin\{(table\*?|figure)\}.*?\\end\{\1\}', '', body, flags=re.S)
words = len(re.findall(r'[A-Za-z][A-Za-z\-]+', re.sub(r'\\[a-zA-Z]+\*?', '', body)))
print(f'running-text words (excluding floats): ~{words}')
print('OK' if not problems else 'PROBLEMS:\n' + '\n'.join(problems))
sys.exit(1 if problems else 0)
