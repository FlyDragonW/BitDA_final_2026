.PHONY: demo sample ingest transform export evidence dashboard static api test report clean

PYTHON ?= python3
DB ?= data/processed/chainpulse.duckdb
STUDENT_ID ?= student_id
export PYTHONPATH := src:$(PYTHONPATH)

demo: sample ingest transform export

sample:
	$(PYTHON) scripts/generate_sample_onchain.py --out data/sample/raw_blocks.jsonl

ingest:
	$(PYTHON) -m chainpulse.ingest --sample data/sample/raw_blocks.jsonl --db $(DB)

transform:
	$(PYTHON) -m chainpulse.transform --db $(DB)

export:
	$(PYTHON) -m chainpulse.export_static --db $(DB) --out docs/assets/demo-data.json

evidence:
	$(PYTHON) scripts/collect_demand_evidence.py

dashboard:
	streamlit run app/streamlit_app.py

static:
	$(PYTHON) -m http.server 8080 -d docs

api:
	uvicorn app.api:app --reload --host 127.0.0.1 --port 8000

test:
	pytest -q

report:
	pandoc reports/final_report.md -o reports/$(STUDENT_ID).pdf \
		--pdf-engine=pdflatex \
		-V geometry:margin=0.8in \
		-V fontsize=11pt

clean:
	rm -f $(DB) docs/assets/demo-data.json
