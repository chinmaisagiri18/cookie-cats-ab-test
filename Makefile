.PHONY: setup data analyze report sql bigquery all test

DATASET ?=

setup:
	python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

data:       ## fetch the CSV to data/raw/
	python -m abtest.data

analyze:    ## stats -> results/results.json
	python -m abtest.analysis

report:     ## figures, docs/findings.md, memo/decision_memo.md
	python -m abtest.report

sql:        ## run the BigQuery SQL locally on DuckDB (transpiled with sqlglot)
	python -m abtest.sql_runner

bigquery:   ## load to BigQuery and create the views: make bigquery DATASET=project.dataset
	pip install -q google-cloud-bigquery
	python -m abtest.sql_runner --bigquery --dataset $(DATASET)

all: data analyze report

test:
	pytest -q
