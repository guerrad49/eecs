# EECS 475 homework solutions

Homework solutions for University of Michigan's EECS 475 (Introduction to
Cryptography, Winter 2018).

The latest compiled PDF is published automatically via GitHub Pages at:
`https://guerrad49.github.io/eecs/homework/solutions.pdf`

## Requirements

- Full MacTeX (provides `latexmk`, `bibtex`, and the packages `exam`,
  `subfiles`, `standalone`, `biblatex`, `pgfplots`, `listings`, `fancyvrb`,
  `colortbl`, `enumitem`, `multicol`) and `make` (comes with the Xcode
  Command Line Tools).
- Python 3, only for regenerating Python outputs in `homework/generated/`.
  Set up the environment once with `make venv`, which creates
  `homework/scripts/.venv` and installs `homework/scripts/requirements.txt`.

## Building

Always build through `make`, from the repository root:

    make                 # build build/solutions.pdf (figures first)
    make hw08            # one homework only -> build/sections/hw08.pdf
    make figures         # build homework/figures/*.pdf (only what changed)
    make venv            # create homework/scripts/.venv, install deps
    make generated       # rerun homework/scripts/*.py -> homework/generated/
    make lint            # run repo lint checks (80-char limit, refs, markers)
    make rebuild         # delete figure PDFs and rebuild everything
    make watch           # rebuild on save (latexmk -pvc)
    make clean           # remove build/ and figure PDFs

Intermediate files (`.aux`, `.log`, `.bbl`, `.blg`, ...) and built document
PDFs (`build/solutions.pdf`, `build/sections/*.pdf`) go to `build/`. Standalone
figure PDFs are written next to their sources (`homework/figures/*.pdf`).

The Makefile is the only build configuration; there is no `latexmkrc`. It
runs `latexmk` from `homework/` and sets `TEXINPUTS` so that
`\input{preamble/...}` resolves. An editor's build button or a bare
`latexmk` call does not know this, so it fails with "file not found" unless
you replicate that setup (`TEXINPUTS=<repo root>:`, working directory
`homework/`, and the figure PDFs built first).

## Layout

```
.
├── Makefile             the build configuration (run `make help`)
├── .github/workflows/   CI pipeline (lint on all branches; build + Pages on main)
├── scripts/
│   └── lint.py          repository lint checks (`make lint`)
├── preamble/
│   ├── base.tex         main-document preamble (geometry, biblatex, hyperref, ...)
│   ├── exam.tex         `exam` class config (solution title)
│   ├── listings.tex     VSCode Light+ listing styles for C and Python
│   └── figures.tex      TikZ/pgfplots packages and styles (standalone figures only)
├── build/               built PDFs (solutions.pdf, sections/*.pdf) and aux files (gitignored)
└── homework/
    ├── solutions.tex    main document
    ├── references.bib   bibliography (bibtex)
    ├── sections/        one file per homework (subfiles)
    ├── figures/         standalone TikZ/pgfplots figures (built to PDF)
    ├── scripts/         C and Python scripts, requirements.txt, .venv
    ├── data/            static problem inputs and lookup tables
    └── generated/       script outputs (committed so clones build without Python/C)
```

## How it works

- Every build runs from `homework/`, so all asset paths in `.tex` files are
  relative to it: `figures/...`, `scripts/...`, `data/...`, `generated/...`.
- `TEXINPUTS` (set in the Makefile) points at the repo root, so shared files
  are included as `\input{preamble/base}` from any file.
- Figures are compiled to PDF by `make figures`. A figure is rebuilt when its
  `.tex`, `preamble/figures.tex`, or any declared data file changes. The
  document includes them with `\includestandalone{figures/NAME}`, which loads
  `figures/NAME.pdf`.
- Bibliography uses `biblatex` with `backend=bibtex`, managed automatically
  by `latexmk` (with `BIBINPUTS` set in the Makefile).
- No `-shell-escape` is used or needed.

## Conventions

- **Line length** is capped at 80 characters in `.tex`, `.py`, and `.c` files
  (verbatim environments in `.tex` are exempt). Run `make lint` to verify.
- **Preamble imports** use the `preamble/` path (`\input{preamble/base}`).
  Load `preamble/exam` and `preamble/listings` before `preamble/base` so
  `hyperref` stays last.
- **Section files** declare `\documentclass[solutions.tex]{subfiles}`
  (the path is relative to `homework/`) and are built individually with
  `make <name>` (e.g. `make hw01_custom`, `make hw08`).
- **Figures** `\input{preamble/figures}` and nothing else. Add shared figure
  packages/styles to `preamble/figures.tex`, not to `preamble/base.tex`. Use
  fixed dimensions (e.g. `width=12cm`), never `\textwidth`: in a standalone
  build `\textwidth` is the article-class default, not the page's text width.
- **Stale figures:** `make` rebuilds a figure when its source,
  `preamble/figures.tex`, or declared data prerequisite changes. After
  changing anything else that affects figures (e.g. package updates), run
  `make rebuild`. `touch` does not work: `latexmk` compares file contents,
  not timestamps.
- **Labels** are prefixed per homework (`eq:hw04:first`, `fig:hw05:sbox`) so
  they stay unique once all sections share one document.
- **Code listings** are selected with marker comments in the script, not line
  numbers.

  In C scripts:

      // @@ name_begin
      ...code to show...
      // @@ name_end

  In Python scripts:

      # @@ name_begin
      ...code to show...
      # @@ name_end

  In the section file:

      \lstinputlisting[
          style              = hw02C,
          linerange          = {name_begin-name_end},
          rangeprefix        = //\ @@\ ,
          includerangemarker = false
      ]{scripts/des.c}

  (Use `rangeprefix = \#\ @@\ ` for Python.)
- **Script-specific highlighting** (function names, macros, constants) goes
  in a per-homework style such as `hw02C` or `hw08Py` (defined at the top of
  the section file), not in `preamble/listings.tex`.
- **Static data vs. generated outputs:** Problem inputs and lookup tables
  live in `homework/data/hwNN/`. Script outputs live in
  `homework/generated/hwNN/` and are committed so a fresh clone builds
  without Python or C. After editing a Python script, run `make generated`
  and commit the result.

## Adding a homework

1. Create `homework/sections/hwNN.tex` starting with
   `\documentclass[solutions.tex]{subfiles}` and `\begin{document}`.
2. Add to `homework/solutions.tex`:

       \section{Homework NN}
       \subfile{sections/hwNN}
       \newpage

3. Name figures `homework/figures/hwNN_<name>.tex` (one `.tex` per figure)
   and place static inputs in `homework/data/hwNN/` and script outputs in
   `homework/generated/hwNN/`.
4. Prefix every `\label` with `hwNN:` and define script-specific listing
   styles at the top of the section file.
5. Run `make hwNN` to check it alone, then `make` for the full document.
