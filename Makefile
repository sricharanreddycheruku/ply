PYTHON ?= python

test:
	cd test && $(PYTHON) testlex.py
	cd test && $(PYTHON) testyacc.py

build:
	$(PYTHON) -m build

.PHONY: test build
