"""Two independent browsers using actual tab shell and room UI, mocked login/API; no live calls."""
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from threading import Thread
import json, os, shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(ROOT)))
Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
room={"id":"room-1","title":"Act IV: The Round Table","mode":"hangout","owner_name":"Architect","guest_name":"Cat","guest_joined":False,"pending":False,"messages":[],"room_note":""}
created=False; invite=False; calls=[]
CODE="J"*43
BETA=os.getenv("RT_CREW_BETA")=="1"
# Fixture uses the real new module, real switchView, real tab ID and real iframe.
# The rest of SpiralSide (auth, cloud hydration, unrelated tabs) is mocked.
SHELL="""<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{margin:0;width:100%;height:100vh}#screen-app{display:flex;flex-direction:column;height:100vh} .view{display:none;flex:1;min-height:0}.view.active{display:flex}#view-roundtable{min-width:0;overflow:hidden}</style>
<div id="screen-app"><div id="header-glow"></div><div id="tab-bar"><button class="tab-btn active" id="tab-chat" onclick="switchView('chat')">chat</button><button class="tab-btn" id="tab-roundtable" onclick="switchView('roundtable')">◎ round table</button></div>
<div id="view-chat" class="view active">Existing chat</div><div id="view-roundtable" class="view"></div></div>
<button id="signin" hidden>Sign in fixture</button><button id="signout">Sign out fixture</button>
<script type="module">
import {sb,fixtureLogin,fixtureLogout} from '/js/app/auth.js';
import {switchView} from '/js/app/ui.js';
import {initRoundtableView,hasRoundtableInvite} from '/js/app/roundtable-shell.js';
window.switchView=switchView;window.initRoundtableView=initRoundtableView;
async function ready(){const {data}=await sb.auth.getSession();if(!data.session){fixtureLogout();document.getElementById("signin").hidden=false;return}
 if(hasRoundtableInvite()||new URLSearchParams(location.search).get('tab')==='roundtable'){switchView('roundtable');history.replaceState({},'',location.pathname);}
}
document.getElementById('signin').onclick=()=>{fixtureLogin('cat');document.getElementById('signin').hidden=true;ready()};
document.getElementById('signout').onclick=()=>{fixtureLogout();switchView('chat')};
ready();
</script>"""
AUTH="""let callbacks=[];
function sess(){const user=sessionStorage.getItem('fixture-user');return user?{access_token:user,user:{id:user}}:null}
export const sb={auth:{getSession:async()=>({data:{session:sess()}}),onAuthStateChange:cb=>{callbacks.push(cb);queueMicrotask(()=>cb('INITIAL_SESSION',sess()));return {data:{subscription:{unsubscribe:()=>{callbacks=callbacks.filter(x=>x!==cb)}}}}}}};
export function getToken(){return sess()?.access_token}
export function fixtureLogin(user){sessionStorage.setItem('fixture-user',user);callbacks.forEach(cb=>cb('SIGNED_IN',sess()))}
export function fixtureLogout(){sessionStorage.removeItem('fixture-user');callbacks.forEach(cb=>cb('SIGNED_OUT',null))}
"""
def handle(route):
    global created,invite
    req=route.request; url=req.url; method=req.method; parsed=urlsplit(url); path=parsed.path
    def js(s): route.fulfill(status=200,content_type="application/javascript",body=s)
    if parsed.netloc!=urlsplit(base).netloc:return route.abort()
    if path=="/":return route.fulfill(status=200,content_type="text/html",body=SHELL)
    if path=="/js/app/auth.js":return js(AUTH)
    if path=="/js/app/state.js":return js("export const state={activeView:'chat'};export const FAB_TABS=[];export const RAIL=location.origin;")
    if path=="/js/app/db.js":return js("export async function dbGet(){};export async function dbSet(){};")
    if path.endswith((".js",".css")) or path=="/roundtable/":return route.continue_()
    if not path.startswith("/roundtable/"):return route.continue_()
    user=req.headers.get("authorization","").removeprefix("Bearer ")
    body=req.post_data_json if req.post_data else {}
    def result(data,code=200): route.fulfill(status=code,content_type="application/json",body=json.dumps(data))
    calls.append((user,method,path,body))
    if user not in ("architect","cat","wrong"):return result({"detail":"Not authenticated"},401)
    if path=="/roundtable/config":return result({"can_host":user=="architect","ai_enabled":BETA})
    if path=="/roundtable/rooms":
        if method=="POST":
            if user!="architect":return result({"detail":"Forbidden"},403)
            created=True;return result({"id":room["id"]})
        return result([{**room,"owner":user=="architect"}] if created and (user=="architect" or user=="cat" and room["guest_joined"]) else [])
    if path.endswith("/invite"):
        if user!="architect":return result({"detail":"Forbidden"},403)
        invite=True;return result({"code":CODE})
    if path.endswith("/join"):
        if user!="cat" or not invite or body.get("code")!=CODE:return result({"detail":"Wrong account"},403)
        invite=False;room["guest_joined"]=True;return result({"id":room["id"]})
    if not created or user=="wrong" or user=="cat" and not room["guest_joined"]:return result({"detail":"Room not found"},404)
    if path.endswith("/mode"):room["mode"]=body["mode"];return result({"ok":True})
    if path.endswith("/send"):
        if body["target"]!="none" and (not BETA or not body.get("consent")):return result({"detail":"Crew disabled or not consented"},403)
        room["messages"].append({"id":len(room["messages"])+1,"speaker":"Architect" if user=="architect" else "Cat","kind":"human","body":body["body"],"created_at":"2026-12-29T01:20:00Z"})
        if body["target"]!="none":
            room["messages"].append({"id":len(room["messages"])+1,"speaker":body["target"],"kind":"crew","body":"Mock crew reply","created_at":"2026-12-29T01:20:01Z"})
        return result({"accepted":True,"ai":body["target"]!="none"})
    if path=="/roundtable/rooms/room-1":return result({**room,"owner":user=="architect","ai_enabled":BETA,"ai_remaining":10-sum(x[3].get("target") not in ("none",None) for x in calls if x[2].endswith("/send"))})
    return result({"detail":"not found"},404)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get("RT_CHROMIUM") or shutil.which("chromium"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    def ctx(user,viewport):
        c=browser.new_context(viewport=viewport)
        if user:c.add_init_script("if(window.top===window&&!sessionStorage.getItem('fixture-user'))sessionStorage.setItem('fixture-user',"+json.dumps(user)+")")
        c.route("**/*",handle)
        return c
    host=ctx("architect",{"width":1280,"height":900}).new_page()
    guest=ctx(None,{"width":390,"height":844}).new_page()
    wrong=ctx("wrong",{"width":390,"height":844}).new_page()
    frame=lambda p:p.frame_locator('iframe[title="ACT IV: The Round Table"]')
    host.goto(base);host.locator('#tab-roundtable').click()
    h=frame(host);expect(h.locator("#lobby")).to_be_visible()
    h.get_by_role("button",name="Create private room").click();expect(h.locator("#table")).to_be_visible()
    expect(h.locator("#dropOrder summary")).to_contain_text("The Order of the Drop")
    h.locator("#dropOrder summary").click()
    expect(h.locator("#dropOrder .drop-seat")).to_have_count(12)
    expect(h.locator("#dropOrder .drop-seat").first).to_contain_text("Aurelion Vark")
    expect(h.locator("#dropOrder .drop-seat").last).to_contain_text("Eidol Maris")
    h.locator("#dropOrder summary").click()
    h.locator("#inviteEmail").fill("cat@example.test");h.get_by_role("button",name="Create 24h invite link").click()
    expect(h.locator("#inviteOutput")).to_be_visible();link=h.locator("#inviteCode").input_value()
    assert link==base+"/?tab=roundtable#rtinvite="+CODE
    # Wrong-account link cannot join; code stays out of transmitted URL and is scrubbed.
    wrong.goto(link);w=frame(wrong);expect(w.locator("#pendingInvite")).to_be_visible()
    assert CODE not in wrong.url
    expect(w.locator("#create")).not_to_be_visible()
    w.locator("#acceptInvite").click();expect(w.locator("#error")).to_contain_text("Wrong account")
    expect(w.locator("#table")).not_to_be_visible()
    # Logged-out visitor retains invite through regular auth's empty-session signout.
    guest.goto(link);expect(guest.locator("#signin")).to_be_visible();assert CODE not in guest.url
    guest.reload();expect(guest.locator("#signin")).to_be_visible()
    guest.locator("#signin").click();g=frame(guest);expect(g.locator("#pendingInvite")).to_be_visible()
    g.locator("#acceptInvite").click();expect(g.locator("#table")).to_be_visible()
    assert not guest.evaluate("sessionStorage.getItem('ss_roundtable_invite_v1')")
    expect(g.locator("#inviteForm")).not_to_be_visible();expect(g.locator("#mode")).to_be_disabled()
    if BETA:expect(g.locator('button[data-target="monday"]')).to_be_enabled()
    else:expect(g.locator('button[data-target="monday"]')).to_be_disabled()
    g.locator("#body").fill("Hello Architect <img src=x onerror=alert(1)>");g.locator("#sendBtn").click()
    expect(g.locator("#messages")).to_contain_text("Hello Architect");assert g.locator("#messages img").count()==0
    expect(h.locator("#messages")).to_contain_text("Hello Architect",timeout=9000)
    h.locator("#body").fill("Hello Cat!");h.locator("#sendBtn").click()
    expect(g.locator("#messages")).to_contain_text("Hello Cat",timeout=9000)
    assert [x[3]["target"] for x in calls if x[2].endswith("/send")]==["none","none"]
    if BETA:
        g.locator('button[data-target="monday"]').click();g.locator("#body").fill("Hello Monday")
        expect(g.locator("#sendBtn")).to_be_disabled()
        g.locator("#consentCrew").check();expect(g.locator("#sendBtn")).to_be_enabled();g.locator("#sendBtn").click()
        expect(g.locator("#messages")).to_contain_text("Mock crew reply");expect(h.locator("#messages")).to_contain_text("Mock crew reply",timeout=9000)
        expect(g.locator("#target")).to_have_value("none")
        g.locator("#dropOrder summary").click();g.locator('button[data-target="aurelion"]').click()
        expect(g.locator("#target")).to_have_value("aurelion")
        expect(g.locator("#sendBtn")).to_be_disabled();g.locator("#target").select_option("none")
        g.locator("#dropOrder summary").click()
        assert [x[3]["target"] for x in calls if x[2].endswith("/send")]==["none","none","monday"]
        assert [x[3]["consent"] for x in calls if x[2].endswith("/send")]==[False,False,True]

    g.locator("#dropOrder summary").click()
    expect(g.locator("#dropOrder .drop-seat")).to_have_count(12)
    assert g.locator("html").evaluate("(e)=>e.scrollWidth<=e.clientWidth")
    g.locator("#dropOrder summary").click()
    # Auth/session reuse: no more login, close/reopen, no cached private DOM after signout.
    guest.locator("#tab-chat").click();expect(guest.locator('iframe')).to_have_count(0)
    guest.locator("#tab-roundtable").click();expect(g.locator("#lobby")).to_be_visible()
    g.get_by_role("button",name="Enter →").click();expect(g.locator("#messages")).to_contain_text("Hello Cat")
    guest.locator("#signout").click();expect(guest.locator("iframe")).to_have_count(0)
    print("PASS: actual tab switch + session bridge, fragment scrub, wrong account denied, signed-out return, invite acceptance, two-way chat, safe text, AI consent/gate, narrow phone width and signout clears private DOM.")
    browser.close()
server.shutdown()
