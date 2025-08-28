# Make commands for development
# 
# `make run-back` runs the server, listening on port 8080.

PIP=pip
PYTHON=python

run-dev: setup-back
	npm run dev

setup-back: requirements.flag

requirements.flag: requirements.txt
	$(PIP) install -r requirements.txt
	touch requirements.flag

requirements.txt: requirements.in
	$(PIP) install -r requirements.in
	echo "# GENERATED FROM requirements.in.  DO NOT EDIT DIRECTLY." > requirements.txt
	$(PIP) freeze >> requirements.txt

run-back-prod: requirements.flag
	DEMO_MODE=1 gunicorn --reload --bind 0.0.0.0:8080 backend.app:app

tomorrow.zip:
	zip -r tomorrow.zip . -x "./venv/*" "*/.env" "*/node_modules/*" "./node_modules/*" "*/__pycache__/*" "*/credentials/*" "./.git/*"
