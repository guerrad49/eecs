# EECS 475 build interface.  Run `make help` for the target list.
#
# This Makefile is the only build configuration (there is no latexmkrc).
# It sticks to what the GNU Make 3.81 that ships with macOS supports.
#
# - latexmk always runs from homework/, so the asset paths used in the
#   .tex files (figures/, scripts/, data/, generated/) resolve.
# - TEXINPUTS lets \input{preamble/...} find the shared preamble files.
#   The trailing ":" keeps TeX's default search path.
# - Intermediate files (.aux, .log, .bbl, .blg, ...) and built document PDFs
#   go to build/; figure PDFs are written next to their sources for standalone.

BUILD := $(CURDIR)/build
export TEXINPUTS := $(CURDIR):$(TEXINPUTS)

# Python: use the venv in homework/scripts if it exists (see `make venv`).
VENV   := homework/scripts/.venv
PYTHON ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)

LATEXMK := latexmk -pdf -interaction=nonstopmode -file-line-error

FIG_SRC  := $(wildcard homework/figures/*.tex)
FIG_PDF  := $(FIG_SRC:.tex=.pdf)
SECTIONS := $(patsubst homework/sections/%.tex,%,\
              $(wildcard homework/sections/*.tex))

.PHONY: all pdf figures generated venv lint rebuild watch clean help \
        $(SECTIONS)

all: pdf

pdf: figures
	cd homework && BIBINPUTS="$(CURDIR)/homework:$(BUILD)/main:$(BIBINPUTS)" \
	  $(LATEXMK) -auxdir=$(BUILD)/main -outdir=$(BUILD) solutions.tex
	@echo "Wrote build/solutions.pdf"

# --- figures: homework/figures/NAME.tex -> homework/figures/NAME.pdf ---
# Rebuilt when the figure source, shared figure preamble, or plotted data changes.
figures: $(FIG_PDF)

homework/figures/hw01_freq_b.pdf: homework/generated/hw01/b_frequency
homework/figures/hw01_ioc_c.pdf:  homework/generated/hw01/c_ic_values
homework/figures/hw01_freq_d.pdf: homework/generated/hw01/d_frequency

homework/figures/%.pdf: homework/figures/%.tex preamble/figures.tex
	cd homework && $(LATEXMK) -auxdir=$(BUILD)/figures -outdir=figures figures/$*.tex

# --- one homework on its own: `make hw08` -> build/sections/hw08.pdf ---
$(SECTIONS): %: figures
	cd homework && BIBINPUTS="$(CURDIR)/homework:$(BUILD)/$@:$(BIBINPUTS)" \
	  $(LATEXMK) -auxdir=$(BUILD)/$@ \
	  -outdir=$(BUILD)/sections sections/$@.tex
	@echo "Wrote build/sections/$@.pdf"

# --- Python: generated/ outputs are committed, so a fresh clone builds without
# Python. Rerun `make generated` after editing a script.
venv:
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -r homework/scripts/requirements.txt

generated:
	@for s in homework/scripts/*.py; do \
	  echo "$(PYTHON) $$s"; $(PYTHON) $$s || exit 1; \
	done

# --- lint: check 80-char line limits, figures, markers, labels, and git tree ---
lint:
	python3 scripts/lint.py

# --- full rebuild from scratch (reliable way to refresh stale figures) ---
rebuild:
	rm -f $(FIG_PDF)
	$(MAKE) figures
	cd homework && BIBINPUTS="$(CURDIR)/homework:$(BUILD)/main:$(BIBINPUTS)" \
	  $(LATEXMK) -g -auxdir=$(BUILD)/main -outdir=$(BUILD) solutions.tex

# --- rebuild on save ---
watch: figures
	cd homework && BIBINPUTS="$(CURDIR)/homework:$(BUILD)/main:$(BIBINPUTS)" \
	  $(LATEXMK) -pvc -auxdir=$(BUILD)/main -outdir=$(BUILD) solutions.tex

clean:
	rm -rf $(BUILD) $(FIG_PDF)

help:
	@echo "make            build build/solutions.pdf"
	@echo "make hw08       build one homework -> build/sections/hw08.pdf"
	@echo "make figures    build homework/figures/*.pdf (what changed)"
	@echo "make venv       create homework/scripts/.venv and install deps"
	@echo "make generated  rerun homework/scripts/*.py -> generated/"
	@echo "make lint       run repo lint checks (80-char limit, refs, markers)"
	@echo "make rebuild    delete figure PDFs and rebuild everything"
	@echo "make watch      rebuild on save (latexmk -pvc)"
	@echo "make clean      remove build/ and figure PDFs"
