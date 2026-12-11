# Build the report:  make        (-> report.pdf)
#                    make clean
PYTHON  ?= python3
MAIN    := report
RESULTS := ../results
CSVS    := $(RESULTS)/t11_blind_K0_rankings_simple.csv \
           $(RESULTS)/t11_blind_K0_rankings_expanded.csv \
           $(RESULTS)/rank_vs_traces.csv

all: $(MAIN).pdf

# Tables are generated from the CSVs written by ../rankings.py (stdlib only, no dataset needed)
generated/.stamp: scripts/make_tables.py $(CSVS)
	mkdir -p generated
	$(PYTHON) scripts/make_tables.py $(RESULTS) generated
	touch $@

$(MAIN).pdf: $(MAIN).tex $(wildcard sections/*.tex) generated/.stamp $(wildcard $(RESULTS)/figures/*.png)
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

clean:
	latexmk -C $(MAIN).tex
	rm -rf generated

.PHONY: all clean
