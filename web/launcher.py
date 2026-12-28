"""Windows local desktop launcher and offline recovery tooling."""
import contextlib
import json
import logging
import os
import secrets
import subprocess
import sys
import threading
from pathlib import Path

APP = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local" / "share"))) / "CollageOfficeStandalone"
DATA = ROOT / "Data"
CONFIG = DATA / "installation.json"

def notice(text, error=False):
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, str(text), "Collage Office Records", 0x10 if error else 0x40)
    else:
        print(text, file=sys.stderr if error else sys.stdout)

@contextlib.contextmanager
def exclusive():
    DATA.mkdir(parents=True, exist_ok=True)
    # OS-managed lock releases on process exit, including an unexpected shutdown.
    stream = (DATA / "office.lock").open("a+b")
    try:
        stream.seek(0)
        if os.name == "nt":
            import msvcrt
            if not stream.read(1):
                stream.write(b"0"); stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stream.close()
        raise RuntimeError("Collage Office is already running. Open it from the notification area or exit it before recovery.")
    try:
        yield
    finally:
        stream.close()

def private_write(path, content):
    temp = path.with_suffix(path.suffix + ".tmp")
    with open(temp, "w", encoding="utf-8") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temp, path)

def configure(recovery_key=None):
    from cryptography.fernet import Fernet
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "backups").mkdir(exist_ok=True)
    if not CONFIG.exists():
        if (DATA / "office.sqlite3").exists():
            raise RuntimeError("Installation credentials missing. Do not reset or reinstall over this database.")
        info = {"office_key": secrets.token_urlsafe(64),
                "vault_key": recovery_key or Fernet.generate_key().decode()}
        Fernet(info["vault_key"].encode())
        private_write(CONFIG, json.dumps(info))
    info = json.loads(CONFIG.read_text(encoding="utf-8"))
    if recovery_key and recovery_key != info["vault_key"]:
        raise RuntimeError("Recovery key differs from this installation. Use an isolated installation instead.")
    Fernet(info["vault_key"].encode())
    keyfile = DATA / "recovery.key"
    if not keyfile.exists():
        private_write(keyfile, info["vault_key"] + "\n")
    os.environ.update(OFFICE_KEY=info["office_key"], VAULT_KEY=info["vault_key"],
                      COLLAGE_DATA_DIR=str(DATA), DJANGO_SETTINGS_MODULE="office.standalone_settings")
    return info

def django_start():
    import django
    django.setup()

def migrate():
    from django.core.management import call_command
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    from records.sqlite_vault import create_archive
    # Save a verified archive before changing any existing schema.
    executor = MigrationExecutor(connection)
    plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
    existing = "records_student" in connection.introspection.table_names()
    marker = DATA / "last-build"
    build = "6.3.1"
    if existing and (plan or not marker.exists() or marker.read_text() != build):
        create_archive(DATA / "office.sqlite3", DATA / "backups", os.environ["VAULT_KEY"].encode())
    call_command("migrate", interactive=False, verbosity=0)
    private_write(marker, build)
    # WAL allows short readers and background snapshots without blocking each other.
    connection.cursor().execute("PRAGMA journal_mode=WAL")
    connection.close()

def open_window(url):
    candidates = []
    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        if root:
            candidates.extend([Path(root) / "Microsoft/Edge/Application/msedge.exe",
                               Path(root) / "Google/Chrome/Application/chrome.exe"])
    exe = next((p for p in candidates if p.is_file()), None)
    if exe:
        subprocess.Popen([str(exe), "--app=" + url, "--user-data-dir=" + str(ROOT / "Browser"),
                          "--no-first-run", "--disable-background-mode", "--disable-sync",
                          "--no-default-browser-check"], close_fds=True)
    else:
        import webbrowser
        webbrowser.open(url)
        notice("Edge or Chrome was not found. Opened the application in your default browser.")

def launch(activation=None):
    from django.contrib.auth.models import User
    from django.core.wsgi import get_wsgi_application
    from django.db import connections
    from waitress import create_server
    from records.local_scheduler import run
    migrate()
    if not User.objects.exists():
        os.environ["COLLAGE_SETUP_TOKEN"] = secrets.token_urlsafe(48)
    else:
        os.environ.pop("COLLAGE_SETUP_TOKEN", None)
    connections.close_all()
    # Request an unused loopback port. Never use an existing service on that port.
    server = create_server(get_wsgi_application(), host="127.0.0.1", port=0,
                           threads=4, clear_untrusted_proxy_headers=True,
                           max_request_body_size=32 * 1024 * 1024)
    address = f"http://127.0.0.1:{server.effective_port}"
    from desktop_host import Window
    from records import updates
    window = Window(open_window, notice)
    def open_app():
        token = os.environ.get("COLLAGE_SETUP_TOKEN")
        window.show(address + ("/first-setup/?token=" + token if token else "/"))
    # Setup endpoint becomes unavailable after an account exists, so later
    # tray opens go straight to the main portal.
    def reopen(*_args):
        try:
            if User.objects.exists():
                os.environ.pop("COLLAGE_SETUP_TOKEN", None)
            open_app()
        finally:
            connections.close_all()
    stop = threading.Event()
    web = threading.Thread(target=server.run, name="local-web", daemon=True)
    worker = threading.Thread(target=run, args=(stop,), name="local-backup", daemon=True)
    web.start()
    worker.start()
    try:
        if os.name != "nt":
            print(address, flush=True)
            stop.wait()
            return
        import pystray
        from PIL import Image
        image = Image.open(APP.parent / "office.ico").convert("RGBA")
        def quit_app(icon, item):
            import ctypes
            if ctypes.windll.user32.MessageBoxW(None, "Exit Record Book? Unsaved changes will be lost.", "Record Book", 0x24) == 6:
                icon.stop()
        def folder(*_):
            os.startfile(str(DATA / "backups"))
        icon = pystray.Icon("CollageOfficeStandalone", image, "Collage Office Records",
                           menu=pystray.Menu(pystray.MenuItem("Open application", reopen, default=True),
                            pystray.MenuItem("Open backups folder", folder),
                            pystray.MenuItem("Exit application", quit_app)))
        def watch():
            while not stop.is_set():
                try:
                    if activation.wait():
                        reopen()
                        activation.confirm()
                    window.monitor()
                except Exception:
                    logging.exception("Window activation failed")
                if updates.PENDING.is_set():
                    icon.stop()
                    return
        def on_ready(icon):
            icon.visible = True
            open_app()
            threading.Thread(target=watch,daemon=True).start()
            threading.Thread(target=updates.periodic,args=(stop,),daemon=True).start()
        icon.run(setup=on_ready)
    finally:
        stop.set()
        if activation:
            activation.stopping = True
        window.close()
        server.accepting = False
        server.task_dispatcher.shutdown(timeout=35)
        server.close()
        worker.join(timeout=35)
        from django.contrib.sessions.models import Session
        Session.objects.all().delete()
        connections.close_all()
    if updates.PENDING.is_set():
        import hashlib
        from records.sqlite_vault import create_archive
        installer, expected = updates.staged
        if hashlib.sha256(installer.read_bytes()).hexdigest()!=expected:
            raise RuntimeError("Installer changed. Update cancelled.")
        create_archive(DATA / "office.sqlite3", DATA / "backups", os.environ["VAULT_KEY"].encode())
        return installer

def recovery():
    """Interactive offline restore. Data is accessible only to the Windows account running this utility."""
    from cryptography.fernet import Fernet
    print("Collage Office Records - Recovery\nClose the application from the notification area first.")
    print("This utility restores a Standalone .enc backup. It cannot import a Docker/PostgreSQL backup.")
    archive = Path(input("Full path to the encrypted archive: ").strip().strip('"'))
    if not archive.is_file():
        raise RuntimeError("Archive was not found.")
    if CONFIG.exists():
        info = configure()
    else:
        keyfile = Path(input("Full path to the separately stored recovery.key: ").strip().strip('"'))
        key = keyfile.read_text(encoding="utf-8").strip()
        Fernet(key.encode())
        # Do not write a configuration before verifying the archive.
        info = {"vault_key": key}
        os.environ.update(OFFICE_KEY=secrets.token_urlsafe(64), COLLAGE_DATA_DIR=str(DATA),
                          DJANGO_SETTINGS_MODULE="office.standalone_settings", VAULT_KEY=key)
    django_start()
    from records.sqlite_vault import create_archive, restore_to_new, verify
    # When replacing a functioning installation, require its administrator.
    # A missing database (replacement computer) instead requires possession of the recovery key.
    if (DATA / "office.sqlite3").exists():
        from django.contrib.auth.models import User
        from getpass import getpass
        from django.db import connections
        if User.objects.exists():
            username = input("Current administrator username: ").strip()
            password = getpass("Current administrator password: ")
            user = User.objects.filter(username=username, is_superuser=True, is_active=True).first()
            if not user or not user.check_password(password):
                raise RuntimeError("Administrator confirmation failed. No records changed.")
        connections.close_all()
    key = info["vault_key"].encode()
    counts = verify(archive, key)
    print("Archive verified:", counts)
    print("Existing local records, if any, will be replaced. A verified backup is made before replacing them.")
    if input("Type RESTORE to continue, or press Enter to cancel: ") != "RESTORE":
        return
    db = DATA / "office.sqlite3"
    stage = DATA / ("restore-" + secrets.token_hex(8) + ".sqlite3")
    try:
        restore_to_new(archive, key, stage)
        if db.exists():
            create_archive(db, DATA / "backups", key)
            import sqlite3
            with contextlib.closing(sqlite3.connect(db)) as current:
                result = current.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
                if result and result[0]:
                    raise RuntimeError("Database still in use. Restore cancelled.")
            for suffix in ("-wal", "-shm"):
                Path(str(db) + suffix).unlink(missing_ok=True)
        if not CONFIG.exists():
            configure(recovery_key=key.decode())
        os.replace(stage, db)
        print("Restore complete. Launch the application and sign in using the restored account.")
    finally:
        stage.unlink(missing_ok=True)

def main():
    mutex = activation = installer = None
    if os.name == "nt":
        from desktop_host import Activation
        activation = Activation() if "--recover" not in sys.argv else None
        if activation and activation.existing:
            try:
                activation.signal()
                return
            finally:
                activation.close()
        import ctypes
        kernel32 = ctypes.windll.kernel32
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        mutex = kernel32.CreateMutexW(None, False, "Local\\CollageOfficeStandaloneRunning")
        if not mutex:
            raise RuntimeError("Could not acquire application mutex.")
    try:
        with exclusive():
            if "--recover" in sys.argv:
                recovery()
            else:
                configure()
                django_start()
                installer = launch(activation)
    finally:
        if mutex:
            kernel32.CloseHandle(mutex)
        if activation:
            activation.close()
    if installer:
        subprocess.Popen([str(installer),"/RESTARTBOOK"],close_fds=True,
            env={k:v for k,v in os.environ.items() if k not in {"VAULT_KEY","OFFICE_KEY","COLLAGE_SETUP_TOKEN"}})

if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    if "--recover" not in sys.argv:
        stream = (DATA / "application.log").open("a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stderr = stream
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        main()
    except Exception as exc:
        logging.exception("Application operation failed")
        notice(str(exc), error=True)
        sys.exit(1)
