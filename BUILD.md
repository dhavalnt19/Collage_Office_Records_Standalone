# Standalone source build instructions

This is a self-contained source snapshot from the uploaded RC6.2.4 release; no repository has been changed.

## Windows offline preview installer
Install build-time Python and NSIS 3.11 (or compatible). Install Pillow on the build machine.
Download the official Python 3.13.17 x64 embeddable ZIP from https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip.
Download the exact pinned Windows wheels using:
```
python -m pip download --dest wheels --platform win_amd64 --python-version 313 --implementation cp --abi cp313 --only-binary=:all: --no-deps -r requirements-standalone.lock.txt
```
Verify the hashes in BUILD_INPUT_SHA256.txt. These are the hashes of the build inputs acquired for this preview, not independently authenticated publisher signatures. Build:
```
python build_windows.py --python-embed python-3.13.17-embed-amd64.zip --wheels wheels --makensis makensis
```
The packaging script verifies all inputs before creating the payload and installer. The resulting .exe has all application runtime dependencies. The installer itself is unsigned. Third-party component notices are carried inside the Python distribution and package metadata.

## Tests
In an isolated virtual environment install the requirements-standalone.txt (native platform wheels). Set OFFICE_KEY to a test-only secret, COLLAGE_DATA_DIR to a temporary directory, and DJANGO_SETTINGS_MODULE to office.standalone_settings. In web run:
- python manage.py check
- python manage.py makemigrations --check --dry-run
- python manage.py test records --noinput
- python integration_standalone.py
- python capacity_standalone_test.py
- python browser_standalone_test.py (requires Playwright and compatible Chromium binary specified by COLLAGE_CHROMIUM)

Never run tests against an office database. The integration and capacity tests provision temporary fictional records and dispose of them. The existing test files for remote pairing and Kubernetes are skipped only under the standalone profile.
