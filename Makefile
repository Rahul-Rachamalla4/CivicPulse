.PHONY: run ingest validate dashboard test

## run  — full pipeline (ingest all → validate → build tables → metrics)
run:
	python run_pipeline.py

## ingest FILE=data/raw/<file>  — load one monthly file (safe to repeat)
ingest:
	python -m pipeline.ingest $(FILE)

## validate  — run validation checks against loaded data
validate:
	python -m pipeline.validate

## dashboard  — start the Streamlit dashboard on http://localhost:8501
dashboard:
	streamlit run dashboard/app.py

## test  — run the full pytest suite (uses only synthetic data)
test:
	python -m pytest -q
