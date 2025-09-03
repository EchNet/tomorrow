# Make commands for development

PIP=pip
PYTHON=python

run-dev: setup-back
	npx concurrently -k -n "WEB,API,WORKER" -c "cyan.bold,magenta.bold,green.bold" \
	   "npm --prefix frontend run dev" \
	   "cd backend && export FLASK_APP=app:app FLASK_DEBUG=1 && flask run --port 8000" \
	   "PYTHONPATH=backend celery -A celery_app.celery worker -Q search -P solo -l INFO"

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
