# Building the IEEE paper

Sources: `main.tex` (IEEEtran, `conference` option, pdfLaTeX, ASCII-only), `references.bib` (every entry verified; see the `note` fields), `generated/*.tex` (tables, plot data and number macros produced by `research/make_paper_assets.py` from `results/exp-v1/` — never edit by hand).

```powershell
.\.venv\Scripts\python.exe research\make_paper_assets.py     # regenerate numbers from the frozen artifacts
.\.venv\Scripts\python.exe -I paper\check_paper.py           # cites, refs, macros, braces, ASCII
cd paper; pdflatex main; bibtex main; pdflatex main; pdflatex main
```

Required packages (all in TeX Live / MiKTeX): IEEEtran, cite, amsmath, amssymb, graphicx, booktabs, url, tikz, pgfplots.
Output name requested: `Local_PII_Shield_IEEE.pdf` (rename `main.pdf`).

**Build status (2026-11-09): NOT COMPILED.** No LaTeX toolchain is installed on the development laptop
(`pdflatex`, `xelatex`, `lualatex`, `latexmk`, `tectonic`, `bibtex` all absent). Installing one needs the
owner's approval. Page count and column layout are therefore **unverified**; by text density
(~3,080 running words, 3 tables, 2 figures, 11 references) the paper is estimated at roughly 5 pages,
i.e. probably short of the 6-page target. Do not pad: extend only with verified content (e.g. more
personally-read related work from `docs/LITERATURE_MATRIX.md`).

Before submission the authors must: fill the EDIT placeholders, add the AI-assistance disclosure required
by the institution/venue, read and revise every sentence, compile, and check overfull boxes and page count.
