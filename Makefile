.PHONY: install ingest ask eval compare serve test

install:
	python3 -m venv .venv
	. .venv/bin/activate && pip install -e ".[dev]"

ingest:
	harbor-rag ingest

ask:
	harbor-rag ask "Who owns the Payments API?"

eval:
	harbor-rag eval

compare:
	harbor-rag eval --compare config/default.yaml config/vector-only.yaml

serve:
	harbor-rag serve

test:
	pytest
