# Record Book | RC6.3.1 Hybrid Standalone | Private test build
28 December 2026 · Windows x64 target · unsigned · fictional records only

## Scope and limits
All execution tests below ran on Linux using Python 3.12 and local Chromium. The Windows NSIS executable and .NET desktop host were built and inspected, but neither was executed on Windows. No production records were accessed. No repository or release was changed.

The custom desktop window needs .NET Framework 4.6.2+ and WebView2 Evergreen. These prerequisites are separate. Browser fallback may show browser branding and cannot provide the same window restoration. Confirm the shortcuts, icon, single-instance focus, startup race, taskbar, tray close and exit, session timeout, multiple monitors, DPI, keyboard, printing, file dialogs, reboot and recovery using disposable Windows 10 and Windows 11 x64 profiles before deployment. Check the same form remains open when restoring an authenticated session. Verify a separate backup and keep its recovery key separately before any real upgrade.

Update checks use the standalone GitHub repository. The private build lacks a production public signing key. Only manual installation is enabled. Signed update verification was exercised with generated temporary keys and simulated assets. No live signed download, installation or restart was performed.

## Results
99 tests passed and 12 skipped. System checks clean. No new schema migration required. Browser tests covered 20 routes at five widths. The window reuse unit test substitutes a child process. Windows activation, native rendering and installer behavior still require a Windows run.

Both old payloads seeded separate temporary data folders. The extracted RC6.3.1 application migrated each folder and matched ordered row values, IDs and relationships for 16 original tables from RC6.2.4 and 17 from RC6.3 including a workspace with sample portrait data and layout preferences. Each had 500 students, 500 registrations, 200 exam attempts, 500 assignments and 50 history snapshots. Checks included SQLite integrity and foreign keys, installation credentials, encrypted archive contents, independent restore, restart and role access. Sessions, browser approvals and transient duplicate reviews were excluded. The installer's preflight Python backup command also ran independently against both baselines. The Windows command-line quoting and installation process remain untested.
All 5,474 extracted application payload files matched the corresponding packaged files byte for byte. A separate 7,500-record capacity check also passed.

## Local test transcripts
### full
~~~
Creating test database for alias 'default'...
............................................................ssssssssssss.......................................
----------------------------------------------------------------------
Ran 111 tests in 6.265s

OK (skipped=12)
Destroying test database for alias 'default'...
Found 111 test(s).
System check identified no issues (0 silenced).
~~~
### browser_standalone_test
~~~
PASS: title hover and keyboard, layout persistence, photo upload, unsaved warning
PASS: 20 pages at 1280px, no document-wide horizontal overflow
PASS: 20 pages at 1024px, no document-wide horizontal overflow
PASS: 20 pages at 768px, no document-wide horizontal overflow
PASS: 20 pages at 390px, no document-wide horizontal overflow
PASS: 20 pages at 320px, no document-wide horizontal overflow
PASS: Excel report download
PASS: select pending, duplicate holds and update preferences
PASS: manual backup, restore drill and no browser JavaScript errors or server 5xx
ALL BROWSER CHECKS PASSED
0
~~~
### integration_standalone
~~~
PASS: clean SQLite install, all migrations
PASS: failed backup blocks removal
PASS: real verified encrypted backup before duplicate removal
PASS: isolated restore, old data intact, wrong key/corruption/overwrite refused
PASS: real backup before merge and undo
PASS: administrator backup/drill controls and sharing removed
PASS: real loopback-only WSGI server, login page, invalid Host rejected
ALL STANDALONE INTEGRATION CHECKS PASSED
0
~~~
### upgrade_standalone_test
~~~
PASS: blocked upgrade on backup failure, verified prior archive, retained records, assignments, settings, and backed up new workspace
0
~~~
### capacity_standalone_test
~~~
PASS: register loaded with 7,500 fictional registrations in 0.38s (Linux test environment only)
PASS: backup and restore verification with 7,500 students in 0.13s
0
~~~
### uphandoff
~~~
pilot/old
seed Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS created fictional baseline {'auth_user': 2, 'records_attempt': 200, 'records_entry': 500, 'records_entry_assigned': 500, 'records_event': 50, 'records_importrun': 5, 'records_mapping': 1, 'records_offering': 5, 'records_offering_faculty': 5, 'records_officecontrol': 1, 'records_policy': 1, 'records_student': 500, 'records_version': 50}
upgrade Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS matched 16 original tables including IDs, settings and relationships
restart Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS matched 16 original tables including IDs, settings and relationships
PASS independent recovery and restart
PASS administrator and faculty requests
fresh Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS empty database and setup page
verified
seed Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS created fictional baseline {'auth_user': 2, 'records_attempt': 200, 'records_entry': 500, 'records_entry_assigned': 500, 'records_event': 50, 'records_importrun': 5, 'records_mapping': 1, 'records_offering': 5, 'records_offering_faculty': 5, 'records_officecontrol': 1, 'records_policy': 1, 'records_student': 500, 'records_version': 50, 'records_workspace': 1}
upgrade Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS matched 17 original tables including IDs, settings and relationships
restart Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS matched 17 original tables including IDs, settings and relationships
PASS independent recovery and restart
PASS administrator and faculty requests
fresh Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS empty database and setup page
~~~
### preflightlog
~~~
seed Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS created fictional baseline {'auth_user': 2, 'records_attempt': 200, 'records_entry': 500, 'records_entry_assigned': 500, 'records_event': 50, 'records_importrun': 5, 'records_mapping': 1, 'records_offering': 5, 'records_offering_faculty': 5, 'records_officecontrol': 1, 'records_policy': 1, 'records_student': 500, 'records_version': 50}
PASS preflight archive
upgrade Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS matched 16 original tables including IDs, settings and relationships
seed Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS created fictional baseline {'auth_user': 2, 'records_attempt': 200, 'records_entry': 500, 'records_entry_assigned': 500, 'records_event': 50, 'records_importrun': 5, 'records_mapping': 1, 'records_offering': 5, 'records_offering_faculty': 5, 'records_officecontrol': 1, 'records_policy': 1, 'records_student': 500, 'records_version': 50, 'records_workspace': 1}
PASS preflight archive
upgrade Linux 6.18.64 #1 SMP Fri Nov 20 00:21:14 UTC 2026 x86_64 3.12.16
System check identified no issues (0 silenced).
PASS matched 17 original tables including IDs, settings and relationships
~~~
