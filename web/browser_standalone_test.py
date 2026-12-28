"""Browser checks against a loopback server, using fictional data only."""
import os, tempfile, threading
from pathlib import Path
from cryptography.fernet import Fernet
with tempfile.TemporaryDirectory(prefix="collage-browser-") as folder:
    os.environ.update(OFFICE_KEY="test-"+"x"*70, VAULT_KEY=Fernet.generate_key().decode(),
                      COLLAGE_DATA_DIR=folder, DJANGO_SETTINGS_MODULE="office.standalone_settings",
                      COLLAGE_SETUP_TOKEN="test-browser-only-setup-token")
    import django
    django.setup()

    from django.core.management import call_command
    from django.core.wsgi import get_wsgi_application
    from django.db import connection
    from django.contrib.auth.models import User
    from records.models import Student, Entry, Offering, localdate
    from waitress import create_server
    from playwright.sync_api import sync_playwright
    call_command("migrate",verbosity=0,interactive=False)
    connection.cursor().execute("PRAGMA journal_mode=WAL")
    server = create_server(get_wsgi_application(),host="127.0.0.1",port=0,threads=4)
    t=threading.Thread(target=server.run,daemon=True);t.start()
    url=f"http://127.0.0.1:{server.effective_port}"
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get("COLLAGE_CHROMIUM", "/usr/bin/chromium"),headless=True,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1280,"height":800},accept_downloads=True)
            page.set_default_timeout(7000)
            js_errors=[]; failed=[]
            page.on("pageerror", lambda e: js_errors.append(str(e)))
            page.on("response", lambda r: failed.append((r.status,r.url)) if r.status>=500 else None)
            page.goto(url+"/first-setup/?token=test-browser-only-setup-token")
            page.locator("#id_username").fill("fictional-admin")
            page.locator("#id_password").fill("Blue-Moon!8472-Zebra")
            page.locator("#id_repeat_password").fill("Blue-Moon!8472-Zebra")
            page.get_by_role("button",name="Create administrator").click()
            page.wait_for_url("**/login/")
            page.locator("#id_username").fill("fictional-admin")
            page.locator("#id_password").fill("Blue-Moon!8472-Zebra")
            page.locator("form button").click()
            page.wait_for_url(url+"/")
            from concurrent.futures import ThreadPoolExecutor
            def fixture():
                try:
                    assert User.objects.filter(username="fictional-admin",is_superuser=True).exists()
                    a=Student.objects.create(code="TEST1",name="Fictional Student",phone="9123456789")
                    b=Student.objects.create(code="TEST2",name="Fictional Student",phone="9123456789")
                    course=Offering.objects.create(course="Test Course",batch="A",start=localdate(),end=localdate(),fee=0)
                    for student in (a,b):
                        Entry.objects.create(student=student,offering=course,fee=0,threshold=40)
                    User.objects.create_user("sampleteacher", first_name="Anita", last_name="Sharma")
                    return a.pk,b.pk
                finally:
                    connection.close()
            with ThreadPoolExecutor(max_workers=1) as pool:
                a,b=pool.submit(fixture).result()
            page.goto(url+"/")
            if os.getenv("HYBRID_CAPTURE"):
                page.screenshot(path=os.environ["HYBRID_CAPTURE"])
            assert not page.locator(".brand strong").is_visible()
            page.locator("#reveal").hover()
            assert page.locator(".brand strong").is_visible()
            page.locator("main h1").hover()
            page.locator(".brand strong").wait_for(state="hidden")
            page.locator("#reveal").focus()
            assert page.locator(".brand strong").is_visible()
            page.keyboard.press("Escape")
            page.locator("#workspace").click()
            page.locator("[name=compact]").check()
            page.locator("[name=w2]").fill("245")
            page.locator("[name=hide4]").check()
            page.locator("#prefs button").first.click()
            page.wait_for_selector("body.compact")
            page.goto(url+"/register/")
            assert page.locator("#applications th").nth(4).is_hidden()
            page.goto(url+"/faculty/")
            page.get_by_role("link", name="Photo",exact=True).click()
            from PIL import Image
            from io import BytesIO
            image=BytesIO()
            Image.new("RGB",(150,180),"teal").save(image,"PNG")
            page.locator("#photo").set_input_files({"name":"test.png","mimeType":"image/png","buffer":image.getvalue()})
            page.wait_for_selector("#portraitPreview")
            page.get_by_role("button", name="Save photo").click()
            page.wait_for_selector("table img.avatar")
            page.goto(url+"/appearance/")
            page.locator("#portal").fill("Unsaved example")
            dialogs=[]
            def discard(dialog):
                dialogs.append(dialog.type)
                dialog.accept()
            page.once("dialog",discard)
            page.locator('#side a[href="/"]').click()
            page.wait_for_url(url+"/")
            assert dialogs==["beforeunload"],dialogs
            print("PASS: title hover and keyboard, layout persistence, photo upload, unsaved warning")
            for width in (1280,1024,768,390,320):
                page.set_viewport_size({"width":width,"height":800})
                for route in ("/","/register/","/reports/","/faculty/","/faculty/2/photo/","/calendar/","/record/1/","/manage/1/","/log/","/appearance/","/courses/","/duplicates/","/duplicates/compare/%s/%s/"%(a,b),"/system/","/system/updates/","/?status=Completed","/settings/","/import/","/recovery/","/guide/"):
                    response=page.goto(url+route)
                    assert response.status==200,(route,response.status)
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(width,route,"horizontal overflow")
                print(f"PASS: 20 pages at {width}px, no document-wide horizontal overflow")
            page.set_viewport_size({"width":1280,"height":800})
            page.goto(url+"/duplicates/")
            with page.expect_download() as dl:
                page.get_by_role("link",name="Download Excel report").click()
            assert dl.value.suggested_filename.endswith(".xlsx")
            print("PASS: Excel report download")
            page.goto(url+"/system/")
            assert page.get_by_text("Connect a faculty device").count()==0
            page.get_by_role("button",name="Back up now").click()
            page.get_by_text("Encrypted backup created and verified.").wait_for()
            page.get_by_role("button",name="Verify restore").click()
            page.get_by_text("Isolated restore verified:",exact=False).wait_for()
            page.goto(url+"/register/")
            page.locator("#selectPending").check()
            page.get_by_role("button",name="Accept selected (2)").click()
            page.get_by_text("REG-1 needs duplicate review.").wait_for()
            page.goto(url+"/system/updates/")
            page.get_by_label("Include preview releases").check()
            page.get_by_role("button",name="Save preferences").click()
            page.get_by_text("Update preferences saved.").wait_for()
            assert page.get_by_label("Include preview releases").is_checked()
            print("PASS: select pending, duplicate holds and update preferences")
            assert not js_errors,js_errors
            assert not failed,failed
            print("PASS: manual backup, restore drill and no browser JavaScript errors or server 5xx")
            if os.getenv("COLLAGE_PREVIEW_SCREENSHOT"):
                page.goto(url+"/")
                page.screenshot(path=os.environ["COLLAGE_PREVIEW_SCREENSHOT"],full_page=True)
            browser.close()
    finally:
        server.accepting=False;server.task_dispatcher.shutdown(timeout=5);server.close();connection.close()
print("ALL BROWSER CHECKS PASSED")
