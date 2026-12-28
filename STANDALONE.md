# Collage Office Records · RC6.3.1 Hybrid Standalone
Windows 10/11 64-bit (x86-64), for pilot use.

## Install
1. Review the supplied SHA-256 checksums with your IT operator. This preview is unsigned and has not been run on a real Windows workstation. Do not disable SmartScreen, antivirus, or office policies.
2. Run Collage_Office_Records_Standalone_Windows_Setup.exe on your test Windows PC. It installs per Windows user in %LOCALAPPDATA%\CollageOfficeStandalone\App. It does not require Docker, PostgreSQL, a Python installation, administrator rights, or a network connection. The custom desktop window needs .NET Framework 4.6.2 or later and the Microsoft Edge WebView2 Evergreen Runtime. For offline computers, provision these separately before setup. Browser fallback has limited window and restore features.
3. Open the **Collage Office Records (Standalone)** desktop shortcut. On a fresh installation, the first launch creates an empty local database and opens the one-time administrator setup. Create a unique username and strong password. No default account exists.
4. Open Settings, set the college name, logo, certificate signer and daily backup hour. Use fictional records for the initial pilot. Sample import CSVs are installed under App\Samples; open them with the Start menu Samples shortcut.
5. Sign out after work. To stop the background service, right-click the Collage Office notification-area icon and choose **Exit application**. Closing the app window alone keeps the local backup service available. Reopen the window using the desktop shortcut or tray icon. Sign out before leaving your desk. Hiding the window does not sign you out. Do not turn off the machine during writes or recovery.

## Local data and privacy
The source application retains the original RC6.2.4 business features. Faculty accounts work on the same PC, subject to their original assigned-record permissions. The service listens only on 127.0.0.1 on an unused port; network sharing and remote device pairing are unavailable. This is a separate installation, not a synchronized copy of the Docker edition.

All data is stored in %LOCALAPPDATA%\CollageOfficeStandalone\Data, separate from program files. This is tied to the Windows user who installed the app. Do not share this Windows account with unauthorized users. The SQLite database itself is not encrypted: ask IT to enforce disk encryption, user-profile permissions, endpoint security and secure disposal. The local data and application logs must never be placed in a public repository. Encrypted backups are protected by a key, not a password; protect the key as carefully as the records.

## Backup / test recovery
- Open System, select **Back up now**. The local service also makes automatic backups after the configured India-time hour if the app is running. Keep it running until the verified timestamp appears.
- The encrypted .enc archive is authenticated, decrypted into an isolated in-memory SQLite database, and checked for integrity, foreign keys and record counts. Live data is not changed.
- Automatic duplicate review backups are mandatory before archiving, merging or undoing. If a backup fails, the destructive action stays blocked. Fix the storage error and start a new review.
- Select an archive under **Verify restore** in System to test it. Make an independent copy of the encrypted archive on approved external storage. Copy Data\recovery.key to a different protected location. Do not put the key with the backups or share installation.json.
- Backups do not contain active sessions, remote browser approvals or pending duplicate reviews. A full restore therefore requires a new login.

## Full restore
Close the app using the tray and select **Collage Office Recovery** in Start. Enter the full path of the standalone .enc archive. On a new Windows profile with no installation configuration the utility asks for the original recovery.key path. When replacing an existing installation with accounts, the utility also requires its active administrator credentials. It authenticates the archive, displays record counts, stages a new database, and requires typing RESTORE. If an existing database is present, it makes a verified encrypted backup before replacing it. It refuses to overwrite if the existing backup cannot be made. In that case preserve the original database and key; ask IT to recover in an isolated profile. Do not delete the original files first. Restoring is not a migration from Docker/PostgreSQL.

## New desktop controls
Close hides the WebView2 window. The tray Exit command ends the session. If the runtime is missing, use your IT administrator's approved offline runtime installer.
The student register lets administrators select up to 25 pending applications per page. Review the names, then confirm. A changed or duplicate registration is held for review. Recycle Bin selection is a separate mode. Alumni follows Completed registrations, one row per course.
## Updates and uninstall
System → Manage updates can check the public standalone repository daily or on demand. GitHub receives a normal network request without student data. Preview releases are opt-in. This unsigned private build has no pinned signing key and supports manual installation only. The Windows installer attempts a verified backup before replacing an existing installation. Keep an independent verified backup and recovery key.

Exit the app before installing a newer preview. Installer changes program files only; on a future schema migration the launcher takes a verified backup first. Uninstalling removes program files and shortcuts, but **keeps Data and the separate Browser profile**. To remove those, arrange authorized secure disposal only after backups and recovery keys are protected. No automatic publishing or updates are configured.

## Pilot checklist (actual Windows PC)
- Installer opens in intended user account; open app while disconnected from network.
- Create admin, log out, sign back in; check correct portal name and no sharing UI.
- Test courses, students, faculty permissions, imports, fees, results, certificates, printing and exports.
- Duplicate archive/merge/undo works with actual verified backup; bad password and failed backup block actions.
- Resize app at office screen resolutions and display scaling. Try print preview and save Excel/Word exports.
- Check manual and scheduled backups, external copy and recovery key, restore drill, full restore in an isolated Windows account.
- Close/reopen, restart Windows, verify data persists; try uninstall/reinstall on a fictional dataset.
- Do not use real student records before these checks and IT approval.

## RC6.3 layout

Use Dashboard for monthly totals and Student register for the table. Select Layout to save sidebar, density, column width, optional column visibility and title settings for your own account. Leave widths blank for automatic sizing. Hover, focus or tap Portal title to show it. Escape closes it. Reports is available to administrators. Changes to data entry forms trigger a browser warning when you leave without saving. This warning cannot recover changes after a crash or session expiry.

An administrator can open Faculty and select Photo after creating an account. Use an authorized JPEG or PNG (2 MB and 6 megapixels maximum). Saving keeps only a cropped 256 by 256 JPEG in SQLite. The image is included in new encrypted archives. Removing it does not erase older backups. Photo access follows the account and administrator permissions. Use disk encryption and protect the Windows login because the local database is not encrypted.

## Upgrade from RC6.2.4 or RC6.3 Standalone

Start with an isolated Windows test profile and fictional records. In System create and verify an encrypted backup, retain a separate copy of the recovery key and exit from the tray. Use the same Windows account and install to the default location. Launch once and allow automatic pre-migration backup and schema upgrade to finish. If first-time setup appears unexpectedly on an existing installation, stop and check the Windows account and data directory. Verify prior registrations, users, assignments and settings. Run a fresh backup and restore drill. Do not downgrade an upgraded database. Keep the prior release and its matching archive for recovery on an isolated profile.
