# RC6.3 Hybrid Standalone | 27 December 2026

Private Windows x64 test build from dhavalnt19/Collage_Office_Records_Standalone at 14c2049b3b838afc6b242ed9bfce68251d6ff947. No server release is included.

## Automated verification on Linux

- Django system checks and migration consistency passed. Of 100 tests collected, 88 passed and 12 network pairing / Kubernetes tests were skipped by the standalone profile.
- On-disk SQLite integration passed for installation, backup failure handling, encrypted archives, isolated restore, corrupted archives and incorrect keys, merge and undo, and local-only access.
- The launcher upgraded a database seeded at migration 0010. Backup failure prevented migration. The prior archive was verified, and assignments, records and office settings survived. A new backup included the workspace table.
- Chromium tested 18 routes at 320, 390, 768, 1024 and 1280 CSS pixels. No document-wide horizontal overflow, JavaScript exceptions or server 5xx responses were detected in this run. Wide tables can scroll inside their panels. Tested hover and keyboard title reveal, saved column layout, compact mode, photo selection and saving, unsaved-form warnings, Excel report download and the backup drill.
- The capacity test used 7,500 fictional registrations. Timings depend on hardware.
- The installer was built with NSIS 3.11 and the existing pinned Python 3.13.17 x64 embed and 20 Windows wheels. The build verified all input hashes.

## Windows checks remaining

This unsigned installer has not run on Windows. Use a separate Windows test profile and fictional data. Check fresh setup, tray launch and exit, reopening and restart, Windows scaling at 100%, 125% and 150%, printed certificates and exports. Check a separate RC6.2.4 pilot upgrade and an isolated recovery with its matching key. Verify that the new backup includes an actual test photo and preferences. Check permissions with a faculty login. Record failures before production use. Follow STANDALONE.md for backup and upgrade instructions.

Installer SHA-256: 7a1c9874f595db1b61da654f5a34f195fff983b88f0b2891334120ad78138d90
