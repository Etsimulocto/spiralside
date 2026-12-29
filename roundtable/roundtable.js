// Act IV: Round Table v0.1 -- same origin auth, private API.
const $=id=>document.getElementById(id);
const CREW=[["sky","Sky","The Companion","#00f6d6"],["cold","Cold","The Guardian","#4da3ff"],["monday","Monday","The Announcer","#ff4bcb"],["grit","G.R.I.T.","The Forge","#ffd93d"],["adytum","Adytum","The Stone Monk","#9bb5a9"],["roundtable","Round Table","One crew response","#9b88ff"]];
let roomId=null,room=null,session=null,active=false,epoch=0,reading=false,sending=false,errorTimer,lastRendered="",lastFailedRequest=null;
const apiRoot="/roundtable";
let backend;
function show(id){for(const v of ["login","lobby","table"])$(v).hidden=v!==id;document.body.classList.toggle("in-room",id==="table")}
function err(message){$("error").textContent=message;$("error").hidden=false;clearTimeout(errorTimer);errorTimer=setTimeout(()=>$("error").hidden=true,12000)}
function txt(tag,value,cls){const e=document.createElement(tag);e.textContent=value;if(cls)e.className=cls;return e}
async function api(path,method="GET",data){
 const token=await backend.token();if(!token){reset();throw Error("Sign in again.")}
 let r;try{r=await fetch(backend.base+apiRoot+path,{method,headers:{Authorization:"Bearer "+token,...(data?{"Content-Type":"application/json"}:{})},body:data?JSON.stringify(data):undefined,cache:"no-store",credentials:"omit"})}catch{throw Error("Connection interrupted. Check your room before trying again.")}
 const result=await r.json().catch(()=>({detail:"Round Table service unavailable."}));if(r.status===401){reset();throw Error("Sign in again.")}
 if(r.status===404&&roomId&&path==="/rooms/"+roomId){epoch++;roomId=null;room=null;$("messages").replaceChildren();show("lobby");loadRooms().catch(()=>{});}
 if(!r.ok)throw Error(typeof result.detail==="string"?result.detail:"Request failed.");return result;
}
function reset(){active=false;roomId=null;room=null;epoch++;lastRendered="";lastFailedRequest=null;$("messages").replaceChildren();$("inviteCode").value="";$("body").value="";$("inviteOutput").hidden=true;$("connection").textContent="Not signed in";show("login")}
function buildCrew(){
 for(const [id,name,desc,color] of CREW){const b=txt("button","","crewseat");b.type="button";b.style.setProperty("--seat",color);b.dataset.target=id;const o=txt("span",name[0],"orb");const d=txt("span","");d.append(txt("strong",name),txt("small",desc));b.append(o,d);b.addEventListener("click",()=>{$("target").value=id;highlight();$("body").focus()});$("crew").append(b)}
}
function highlight(){for(const e of $("crew").children)e.classList.toggle("selected",e.dataset.target===$("target").value);$("cost").textContent=$("target").value==="none"?"Human messages use no AI credits.":"One Luna reply uses the caller's credits (17.55) or free allowance."}
async function loadRooms(){
 const list=await api("/rooms");$("rooms").replaceChildren();for(const r of list){const box=txt("div","","roomcard");const label=txt("div","");label.append(txt("strong",r.title),txt("small",(r.owner?"HOST":"GUEST")+" • "+(r.guest_joined?"TWO SEATS":"WAITING")));const b=txt("button","Enter →","ghost");b.addEventListener("click",()=>enter(r.id).catch(e=>err(e.message)));box.append(label,b);$("rooms").append(box)}
 if(!list.length)$("rooms").append(txt("p","No tables yet. Create yours or join with a private code.","empty"));
}
async function enter(id){epoch++;roomId=id;room=null;lastRendered="";lastFailedRequest=null;$("messages").replaceChildren();$("note").value="";$("inviteCode").value="";$("inviteOutput").hidden=true;await refreshRoom(true);if(room)show("table")}
async function leave(){epoch++;roomId=null;room=null;lastFailedRequest=null;$("messages").replaceChildren();$("body").value="";$("inviteCode").value="";$("inviteOutput").hidden=true;show("lobby");await loadRooms()}
function render(r){
 const oldNote=room?.room_note??""; if(document.activeElement!==$("note")&&$("note").value===oldNote)$("note").value=r.room_note??"";$("note").readOnly=!r.owner;$("saveNote").hidden=!r.owner;
 room=r;$("roomTitle").textContent=r.title;$("hostLabel").textContent=r.owner_name;$("guestLabel").textContent=r.guest_name;$("guestStatus").textContent=r.guest_joined?"JOINED":"OPEN INVITATION SEAT";
 $("roomState").textContent=r.guest_joined?"Invite-only · two seats joined":"Invite-only · waiting for guest";
 $("inviteForm").hidden=!r.owner||r.guest_joined;$("closeRoom").textContent=r.owner?"Close room":"Leave room";$("mode").disabled=!r.owner;$("mode").value=r.mode;$("busy").textContent=r.pending?"CREW SPEAKING…":"READY";
 $("sendBtn").disabled=sending||(r.pending&&$("target").value!=="none");
 const version=JSON.stringify(r.messages);
 if(version===lastRendered)return;lastRendered=version;const box=$("messages"),atBottom=box.scrollHeight-box.scrollTop-box.clientHeight<90;box.replaceChildren();
 if(!r.messages.length)box.append(txt("p","The table is quiet. Say hello to begin.","empty"));
 for(const m of r.messages){const e=txt("div","","msg "+m.kind),time=txt("time",new Date(m.created_at).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"}));const meta=txt("div","","msgmeta");meta.append(txt("strong",m.speaker),time);e.append(meta,txt("p",m.body));box.append(e)}
 if(atBottom||r.messages.length===1)box.scrollTop=box.scrollHeight;
}
async function refreshRoom(force=false){if(!roomId||!active||reading&&!force)return;const id=roomId,stamp=epoch;reading=true;try{const r=await api("/rooms/"+id);if(id===roomId&&stamp===epoch){render(r);$("connection").textContent="Connected · private"}}finally{reading=false}}
function listenForm(id,fn){$(id).addEventListener("submit",async e=>{e.preventDefault();const b=e.currentTarget.querySelector("button[type=submit],button:not([type])");if(b?.disabled)return;if(b)b.disabled=true;try{await fn()}catch(x){err(x.message)}finally{if(b)b.disabled=false}})}
listenForm("create",async()=>{const r=await api("/rooms","POST",{owner_name:$("ownerName").value,guest_name:$("guestName").value});await enter(r.id)});
listenForm("join",async()=>{const r=await api("/join","POST",{code:$("joinCode").value.trim()});$("joinCode").value="";await enter(r.id)});
listenForm("noteForm",async()=>{await api("/rooms/"+roomId+"/note","POST",{note:$("note").value});await refreshRoom(true)});
listenForm("inviteForm",async()=>{const r=await api("/rooms/"+roomId+"/invite","POST",{email:$("inviteEmail").value});$("inviteCode").value=r.code;$("inviteOutput").hidden=false;$("inviteEmail").value="";await refreshRoom(true)});
$("revoke").onclick=async()=>{try{await api("/rooms/"+roomId+"/revoke-invite","POST");$("inviteOutput").hidden=true;$("inviteCode").value="";await refreshRoom(true)}catch(e){err(e.message)}};
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("inviteCode").value);$("copy").textContent="Copied"}catch{$("inviteCode").select();err("Copy the selected code manually.")}};
$("closeRoom").onclick=async()=>{if(!room||!confirm("Close the shared room for both seats? Its transcript will be retained but neither seat will be able to reopen it."))return;try{await api("/rooms/"+roomId+(room.owner?"/close":"/leave"),"POST");await leave()}catch(e){err(e.message)}};
$("back").onclick=()=>leave().catch(e=>err(e.message));$("refresh").onclick=()=>loadRooms().catch(e=>err(e.message));
$("mode").onchange=async()=>{try{await api("/rooms/"+roomId+"/mode","POST",{mode:$("mode").value});await refreshRoom(true)}catch(e){err(e.message);if(room)$("mode").value=room.mode}};
$("target").onchange=()=>{highlight();if(room)$("sendBtn").disabled=sending||(room.pending&&$("target").value!=="none")};
$("send").addEventListener("submit",async e=>{
 e.preventDefault();if(sending||!roomId)return;
 let body=$("body").value.trim(),target=$("target").value;
 const direct=body.match(/^@(sky|cold|monday|grit|adytum|roundtable)\b/i);if(direct)target=direct[1].toLowerCase();
 if(!body||room?.pending&&target!=="none"){err("Wait for the crew's current reply.");return}
 const current=roomId,stamp=epoch,request_id=lastFailedRequest?.body===body&&lastFailedRequest?.target===target?lastFailedRequest.id:crypto.randomUUID();
 sending=true;$("sendBtn").disabled=true;$("busy").textContent=target==="none"?"SENDING…":"CREW SPEAKING…";
 try{await api("/rooms/"+current+"/send","POST",{body,target,request_id});if(stamp===epoch){$("body").value="";lastFailedRequest=null;await refreshRoom(true)}}
 catch(e){if(stamp===epoch){lastFailedRequest={body,target,id:request_id};err(e.message);await refreshRoom(true).catch(()=>{})}}
 finally{sending=false;if(stamp===epoch){$("sendBtn").disabled=!!room?.pending&&$("target").value!=="none"}}
});
buildCrew();highlight();
async function boot(){
 try{
   {const [{sb},{RAIL},{checkWaiver}]=await Promise.all([import("/js/app/auth.js"),import("/js/app/state.js"),import("/js/app/waiver.js")]);
     backend={base:RAIL,token:async()=>{const {data}=await sb.auth.getSession();return data.session?.access_token}};
     const {data}=await sb.auth.getSession();if(!data.session){reset();return}
     await checkWaiver();sb.auth.onAuthStateChange((event)=>{if(event==="SIGNED_OUT")reset()});
   }
   if(!await backend.token()){reset();return}active=true;$("connection").textContent="Connected · private";show("lobby");await loadRooms();
 }catch(e){$("connection").textContent="Service unavailable";err(e.message)}
}
boot();setInterval(()=>{if(active&&roomId&&!document.hidden)refreshRoom().catch(()=>{$("connection").textContent="Reconnecting…"})},3500);
