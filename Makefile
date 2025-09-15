# Make commands for development

PIP=pip
PYTHON=python

run-dev: setup-back
	npx concurrently -k -n "WEB,API,WORKER" -c "cyan.bold,magenta.bold,green.bold" \
	   "npm --prefix frontend run dev" \
	   "watchmedo auto-restart --directory=backend --pattern="*.py" --recursive -- \
	       $(PYTHON) -m backend.runserver" \
	   "celery -A backend.celery_app.celery worker -Q tomorrow -c 4 -O fair -l INFO"

setup-back: requirements.flag

requirements.flag: requirements.txt
	$(PIP) install -r requirements.txt
	touch requirements.flag

requirements.txt: requirements.in
	$(PIP) install -r requirements.in
	echo "# GENERATED FROM requirements.in.  DO NOT EDIT DIRECTLY." > requirements.txt
	$(PIP) freeze >> requirements.txt

run-back-prod: requirements.flag
	gunicorn -k eventlet -w 1 'backend.runserver:app'

tomorrow.zip:
	zip -r tomorrow.zip . -x "./venv/*" "*/.env" "*/node_modules/*" "./node_modules/*" "*/__pycache__/*" "*/credentials/*" "./.git/*"
