.PHONY: help figures

# cwd for these targets is products/gallery/.
# The notebook writes the gallery PNGs into this same folder.

NOTEBOOK = prepare_figures.ipynb
PYTHON ?= python3
KERNEL ?= mvroc-py312
EXECUTED = .prepare_figures.executed.ipynb

help:
	@echo "MVROC gallery figures"
	@echo ""
	@echo "  make figures  - Run prepare_figures.ipynb and rewrite the gallery PNGs"
	@echo ""
	@echo "  KERNEL selects the Jupyter kernel. The default is mvroc-py312."
	@echo ""

figures:
	MPLBACKEND=Agg $(PYTHON) -m nbconvert \
		--to notebook \
		--execute $(NOTEBOOK) \
		--output $(EXECUTED) \
		--ExecutePreprocessor.kernel_name=$(KERNEL) \
		--ExecutePreprocessor.timeout=-1
	rm -f $(EXECUTED)
	@echo "gallery figures rewritten from $(NOTEBOOK)"
