# Make commands for development

PIP=pip
PYTHON=python
BACKEND_DIR=backend

run-dev: setup-back
	npx concurrently -k -n "WEB,API,WORKER" -c "cyan.bold,magenta.bold,green.bold" \
		"npm --prefix frontend run dev" \
		"cd $(BACKEND_DIR) && watchmedo auto-restart --directory=. --pattern=*.py --recursive -- \
			$(PYTHON) -u server.py" \
		"PYTHONPATH=$(BACKEND_DIR) celery -A celery_app.celery worker -Q tomorrow -c 4 -O fair -l INFO"

setup-back: $(BACKEND_DIR)/requirements.flag

$(BACKEND_DIR)/requirements.flag: $(BACKEND_DIR)/requirements.txt
	cd $(BACKEND_DIR) && $(PIP) install -r requirements.txt
	touch $(BACKEND_DIR)/requirements.flag

$(BACKEND_DIR)/requirements.txt: $(BACKEND_DIR)/requirements.in
	cd $(BACKEND_DIR) && $(PIP) install -r requirements.in
	echo "# GENERATED FROM requirements.in. DO NOT EDIT DIRECTLY." > $(BACKEND_DIR)/requirements.txt
	cd $(BACKEND_DIR) && $(PIP) freeze >> requirements.txt

run-back-prod: $(BACKEND_DIR)/requirements.flag
	cd $(BACKEND_DIR) && gunicorn -k eventlet -w 1 'server:app'

f:
	PYTHONPATH=$(BACKEND_DIR) flask --app backend/run.py $(ARGS)

tomorrow.zip:
	zip -r tomorrow.zip frontend backend data -x "./venv/*" "*/.env" "*/node_modules/*" "*/__pycache__/*" "*/credentials/*" "./.git/*"

devlogin:
	open http://localhost:8000/api/auth/me?dev_user=dev@example.com

clean:
	rm -f tomorrow.zip
