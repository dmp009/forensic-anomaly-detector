PYTHON ?= python3.13
PY ?= .venv/bin/python

.PHONY: install test lint data inputs llm validate backtest app deck

install:
	$(PYTHON) -m venv .venv
	$(PY) -m pip install -e ".[dev]"

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check .

data:        ## SEC facts, prices and filings (network; needs SEC_CONTACT), then the ratio panel
	$(PY) -m fsad.sec
	$(PY) -m fsad.panel
	$(PY) -m fsad.prices
	$(PY) -c "import pandas as pd; from fsad import ratios, prices; ratios.build(pd.read_csv('data/panel.csv'), prices.load('as_traded')).to_csv('data/ratios.csv', index=False)"
	$(PY) -m fsad.mdna

inputs:      ## the prompt inputs, one per company, and the Wirecard case
	$(PY) -m fsad.inputs
	$(PY) -m fsad.wirecard

llm:         ## run the prompt through the Anthropic API (needs ANTHROPIC_API_KEY and the llm extra)
	$(PY) -m fsad.llm

validate:    ## schema, ranges and verbatim quotes for every answer
	$(PY) -m fsad.validate

backtest:
	$(PY) -m fsad.backtest

app:
	$(PY) -m streamlit run app/Home.py

deck:        ## results deck (needs Node)
	$(PY) -m deck.export_data
	cd deck && npm ci --silent && node build_deck.js
