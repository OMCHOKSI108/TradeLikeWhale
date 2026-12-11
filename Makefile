PYTHON ?= python3
COMPOSE ?= docker compose
S ?=
ARGS ?=

.PHONY: test backtest fetch up config

test:
	$(PYTHON) -m pytest -q

backtest:
	$(PYTHON) -m backtester backtest $(S) $(ARGS)

fetch:
	$(PYTHON) -m backtester data fetch $(ARGS)

up:
	$(COMPOSE) up --build

config:
	$(COMPOSE) config --quiet
