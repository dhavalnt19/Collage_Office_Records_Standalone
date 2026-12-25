# RC6.2.4 Standalone — preview verification
Date: 2026-12-25 (India). Built from the user-supplied RC6.2.4 ZIP, SHA-256 b683391fb10366eaa1ed8478908e9ebfc72577ddaeeb3dafe06172b8347aabf1.
The original ZIP and existing GitHub repository were not changed; no branch, commit or release was published.

## Completed independently in Linux
- Python 3.12 application checks and migration consistency passed.
- Django test runner: 97 collected, 85 passed, 12 intentionally skipped (10 remote-pairing/network and 2 Kubernetes monitoring tests). The original suite's 83 applicable tests and 2 new standalone tests passed.
- Fresh file-backed SQLite schema, empty register, one-time setup, administrator authentication and CSRF validation.
- Real SQLite online backup with authenticated Fernet encryption, verified SQLite integrity/foreign-key checks, record counts, and no session/review approvals in restored archive.
- Real backup before duplicate removal, profile merge and undo. Simulated backup storage failure prevented removal; no record changed.
- Wrong recovery key, corrupted archive and attempts to overwrite an existing drill destination were rejected.
- Manual backup and restore-drill controls exercised; network pairing endpoints return 404, non-loopback requests/invalid Host are rejected.
- Browser automation in headless Chromium: first-time administrator setup and sign-in, nine key pages at 1280px and 390px (no document-wide horizontal overflow), Excel report download, manual backup and restore drill passed. No browser JavaScript errors or HTTP 5xx. A CSRF Origin issue caused by the original no-referrer setting was found during browser testing and corrected without weakening Origin checks; the full browser suite passed afterward. A server shutdown ordering warning seen in an intermediate integration run was fixed and the integration and browser checks passed again. The included UI screenshot is from this Linux browser test with fictional data, not a Windows screenshot.
- Waitress locally bound on 127.0.0.1; live health and login route succeeded.
- 7,500 synthetic students and registrations: register loaded in 1.57s and verified encrypted backup + restore verification in 0.39s in this Linux environment; not Windows performance measurements.
- Final NSIS 3.11 preview installer compiled. 7-Zip verified the NSIS archive and extracted its contents. All 5,455 staged payload files matched the extracted payload byte-for-byte. Includes Windows x64 CPython 3.13.17 embeddable runtime and matching pinned wheels, launcher, original templates, samples, recovery utility and shortcuts.
- Python source compiled successfully; no live credentials or student database were packaged. Test-only fixtures are present in the source archive.

## Remaining / limitations
- The native Windows installer, notification-area icon, Edge/Chrome app window, startup, Windows file permissions, restart/shutdown, full recovery utility and uninstall have NOT been executed on Windows in this environment. Windows CPython 3.13 payload was inspected but not executed; Linux tests used Python 3.12.
- Installer is unsigned. Have IT validate the included SHA-256 and approve it; do not bypass security warnings or change security policy.
- Printing on a real printer, physical screen scaling, full Windows offline operation and real office data use require supervised testing on the intended workstation.
- Fresh installation only; no Docker/PostgreSQL-to-SQLite migration utility. SQLite file is not encrypted at rest; encrypted backups and protected Windows account/disk are required. The backup scheduler runs only while the app process is active.
- UI is preserved by using a dedicated local Edge/Chrome app window rather than recreating the HTML interface in a native toolkit.
- No public deployment or GitHub publication performed. This is a pilot preview, not certified production software.
