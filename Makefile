# Make commands for development
# 
# `make run-back` runs the server, listening on port 8000.

PIP=pip
PYTHON=python

setup: requirements.flag

requirements.flag: requirements.txt
	$(PIP) install -r requirements.txt
	touch requirements.flag

requirements.txt: requirements.in
	$(PIP) install -r requirements.in
	echo "# GENERATED FROM requirements.in.  DO NOT EDIT DIRECTLY." > requirements.txt
	$(PIP) freeze >> requirements.txt

run-back: requirements.flag
	( cd backend; $(PYTHON) app.py )

run-front:
	( cd frontend; npm run dev )

tomorrow.zip:
	zip -r tomorrow.zip . -x "./venv/*" "*/node_modules/*" "*/__pycache__/*" "*/credentials/*" "./.git/*"
