.PHONY: install-py test-py run-bff test-flutter build-web

install-py:
	python3 -m pip install -r services/bff/requirements.txt

test-py:
	PYTHONPATH=.:packages:services python3 -m pytest -v

run-bff:
	PYTHONPATH=.:packages:services uvicorn services.bff.app.main:app --host 0.0.0.0 --port 8080 --reload

test-flutter:
	cd apps/mobile && flutter pub get && flutter analyze && flutter test

build-web:
	cd apps/mobile && flutter build web --release
