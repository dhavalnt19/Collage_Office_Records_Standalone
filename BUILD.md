# Standalone source build instructions

RC6.3.1 Hybrid Standalone is a private test build based on the RC6.3 standalone preview.
The private source package includes desktop/bin so the packaging step can be repeated. To recompile the desktop host on Linux with Mono mcs and unzip, set SDK to the absolute path to Microsoft.Web.WebView2 1.0.2903.40 from NuGet and run sh desktop/build.sh after payload/office.ico has been generated. Then rerun the packaging step. The helper verifies the SDK checksum.

## Signing future updates
The pilot build deliberately omits a production trust key. Before building a release that can install signed updates, put the base64-encoded raw Ed25519 public key in web/records/release-public.key. Keep the matching private PEM outside this tree, on a protected signing machine. For each new release use a higher vX.Y.Z-standalone or vX.Y.Z-standalone-preview tag. Run python sign_release.py TAG PATH_TO_PRIVATE_PEM in an isolated directory with RecordBook-Setup.exe and the signing script. The expected assets are RecordBook-Setup.exe, record-book.json and record-book.sig. Never upload a private key. Verify end-to-end on Windows before enabling. The daily check reads the first 100 releases from the public standalone repository.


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
The packaging script verifies all inputs before creating the payload and installer. The desktop host requires Windows .NET Framework 4.6.2+ and an independently installed WebView2 Evergreen runtime. The installer itself is unsigned. Third-party component notices are carried inside the Python distribution and package metadata.

## Tests
In an isolated virtual environment install the requirements-standalone.txt (native platform wheels). Set OFFICE_KEY to a test-only secret, COLLAGE_DATA_DIR to a temporary directory, and DJANGO_SETTINGS_MODULE to office.standalone_settings. In web run:
- python manage.py check
- python manage.py makemigrations --check --dry-run
- python manage.py test records --noinput
- python integration_standalone.py
- python upgrade_standalone_test.py
- python capacity_standalone_test.py
- python browser_standalone_test.py (requires Playwright and compatible Chromium binary specified by COLLAGE_CHROMIUM)

Never run tests against an office database. The integration and capacity tests provision temporary fictional records and dispose of them. The existing test files for remote pairing and Kubernetes are skipped only under the standalone profile.
