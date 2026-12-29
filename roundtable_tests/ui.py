from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json, time, os, shutil
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
room={"id":"room-1","title":"Act IV: The Round Table","mode":"hangout","owner_name":"Architect","guest_name":"Cat","guest_joined":False,"pending":False,"messages":[]}
created=False; invite=False;calls=[]
def handle(route):
    global created,invite
    req=route.request; url=req.url; method=req.method
    def js(s): route.fulfill(status=200,content_type="application/javascript",body=s)
    if "unpkg.com" in url:return js("")
    if url.endswith("/js/app/auth.js"):
        return js("export const sb={auth:{getSession:async()=>({data:{session:{access_token:sessionStorage.getItem('fixture-user')}}}),onAuthStateChange:()=>{}}};")
    if url.endswith("/js/app/state.js"):return js("export const RAIL=location.origin;")
    if url.endswith("/js/app/waiver.js"):return js("export async function checkWaiver(){}")
    if "/roundtable/" not in url or url.endswith(('.js','.css','/roundtable/','index.html')):return route.continue_()
    if url==base+"/roundtable/":return route.continue_()
    token=req.headers.get("authorization","")
    user=token.replace("Bearer ","")
    body=req.post_data_json if req.post_data else {}
    path=url[len(base):]
    def result(data,code=200): route.fulfill(status=code,content_type="application/json",body=json.dumps(data))
    calls.append((user,method,path,body))
    if path=="/roundtable/rooms":
        if method=="POST":created=True;return result({"id":room["id"]})
        return result([{**room,"owner":user=="architect"}] if created and (user=="architect" or room["guest_joined"]) else [])
    if path.endswith("/invite"):invite=True;return result({"code":"sample-invite-code-for-the-test-fixture-only-123456"})
    if path.endswith("/join"):
        if user!="cat" or not invite:return result({"detail":"Wrong account"},403)
        room["guest_joined"]=True;return result({"id":room["id"]})
    if not created or user not in ("architect","cat"):return result({"detail":"Room not found"},404)
    if path.endswith("/mode"):room["mode"]=body["mode"];return result({"ok":True})
    if path.endswith("/send"):
        def message(speaker,kind,body):
            room["messages"].append({"id":len(room["messages"])+1,"speaker":speaker,"kind":kind,"body":body,"created_at":"2026-12-29T01:20:00Z"})
        message("Architect" if user=="architect" else "Cat","human",body["body"])
        if body["target"]!="none":message(body["target"].title(),"crew","HELLO CAT! (simulated reply)")
        return result({"accepted":True})
    if path=="/roundtable/rooms/room-1":return result({**room,"owner":user=="architect"})
    return result({"detail":"not found"},404)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("RT_CHROMIUM") or shutil.which("chromium"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    contexts=[]
    for user,viewport in [("architect",{"width":1280,"height":900}),("cat",{"width":390,"height":844})]:
        c=browser.new_context(viewport=viewport);c.add_init_script(f"sessionStorage.setItem('fixture-user',{json.dumps(user)})")
        c.route("**/*",handle);contexts.append(c)
    host=contexts[0].new_page();guest=contexts[1].new_page()
    for p in [host,guest]:p.goto(base+"/roundtable/");expect(p.locator("#lobby")).to_be_visible()
    host.get_by_role("button",name="Create private room").click();expect(host.locator("#table")).to_be_visible()
    host.locator("#inviteEmail").fill("cat@example.test");host.get_by_role("button",name="Create 24h code").click()
    expect(host.locator("#inviteOutput")).to_be_visible();code=host.locator("#inviteCode").input_value()
    guest.locator("#joinCode").fill(code);guest.get_by_role("button",name="Join room").click();expect(guest.locator("#table")).to_be_visible()
    expect(guest.locator("#inviteForm")).not_to_be_visible();expect(guest.locator("#mode")).to_be_disabled()
    guest.locator("#body").fill("Hello Architect <img src=x onerror=alert(1)>");guest.locator("#sendBtn").click()
    expect(guest.locator("#messages")).to_contain_text("Hello Architect");assert guest.locator("#messages img").count()==0
    expect(host.locator("#messages")).to_contain_text("Hello Architect",timeout=9000)
    host.locator("#mode").select_option("story");expect(guest.locator("#mode")).to_have_value("story",timeout=9000)
    host.get_by_role("button",name="Monday The Announcer").click();expect(host.locator("#target")).to_have_value("monday")
    host.locator("#body").fill("Welcome to the Round Table!");host.locator("#sendBtn").click()
    expect(host.locator("#messages")).to_contain_text("HELLO CAT!");expect(guest.locator("#messages")).to_contain_text("HELLO CAT!",timeout=9000)
    assert [x[3]["target"] for x in calls if x[2].endswith("/send")]==["none","monday"]
    assert guest.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # The preceding attack-shaped input was only a test of literal text rendering.
    room["messages"][0]["body"]="Hello Architect! Glad to be at the Table."
    host.wait_for_timeout(4000)
    for p in [host,guest]:p.evaluate("window.scrollTo(0,0)")
    host.screenshot(path=str(ROOT.parent/"desktop-preview.png"),full_page=True)
    guest.screenshot(path=str(ROOT.parent/"mobile-preview.png"),full_page=True)
    print("PASS: desktop host, mobile guest, invite, two-way polling, mode, explicit crew dispatch, safe text, no horizontal overflow (mock API).")
    browser.close()
server.shutdown()
