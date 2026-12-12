# Build the submission report:  make        (-> report.pdf, copied to ../Timing_Analysis_on_MIPS32_Combined_Report.pdf)
#                               make clean
MAIN   := report
OUTPDF := ../Timing_Analysis_on_MIPS32_Combined_Report.pdf

all: $(OUTPDF)

$(MAIN).pdf: $(MAIN).tex $(wildcard sections/*.tex) rankings-expanded.tex $(wildcard figures/*)
	latexmk -pdf -interaction=nonstopmode -halt-on-error $(MAIN).tex

$(OUTPDF): $(MAIN).pdf
	cp $(MAIN).pdf "$@"

clean:
	latexmk -C $(MAIN).tex

.PHONY: all clean
