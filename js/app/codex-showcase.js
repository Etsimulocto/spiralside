// SpiralSide Codex showcase — presentation only. No persistence or AI calls.
const CREW = {
  sky: { name: 'Sky', title: 'The Spark', color: '#00F6D6', companion: 'Lophire', specialty: 'Curiosity · Creativity · Connection', description: 'The emotional catalyst of the Spiral. Sky explores, creates, and finds meaning in unexpected connections.', art: '/assets/codex/workshop.webp', size: '210%', position: '95% 30%' },
  monday: { name: 'Monday', title: 'The Announcer', color: '#FF4BCB', companion: 'Tuesday', specialty: 'Comedy · Storytelling · Creative chaos', description: 'The crew’s loudest storyteller. Monday brings humor, wild ideas, and a well-timed interruption to the Round Table.', art: '/assets/codex/monday.webp', size: '220%', position: '20% 43%' },
  cold: { name: 'Cold', title: 'The Guardian', color: '#4DA3FF', companion: 'Snowbit', specialty: 'Precision · Reflection · Restraint', description: 'The calm guardian of the Spiral. Cold holds the line, looks closely, and protects the space where ideas can take shape.', art: '/assets/codex/cold.webp', size: '195%', position: '49% 39%' },
  grit: { name: 'G.R.I.T.', title: 'The Forge', color: '#FFD93D', companion: 'Skitterbit', specialty: 'Engineering · Building · Persistence', description: 'The builder and anchor of the crew. G.R.I.T. turns plans into working machines and keeps everyone moving.', art: '/assets/codex/workshop.webp', size: '270%', position: '21% 35%' },
  adytum: { name: 'Adytum', title: 'The Living Archive', color: '#D4B994', companion: null, specialty: 'Memory · Wisdom · Shelter', description: 'The stone-robed mentor of the Spiral, keeper of knowledge and the quiet final word. A lore profile, not an editable companion sheet.', art: '/assets/codex/adytum.webp', size: '195%', position: '4% 19%' },
  nimbis: { name: 'Nimbis C-LA', title: 'The Architect’s Echo', color: '#BCA2FF', companion: null, specialty: 'Code · Systems · Research', description: 'The CloudLogic dev-bot and Storm-Class collaborator. Nimbis turns ambitious designs into working software, from game engines to research maps.', art: '/assets/codex/nimbis-c-la.webp', size: '195%', position: '49% 39%' },
};
// Character dossier copy is story lore, not app state or generated scores.
const DOSSIERS = {
  "sky": {
    "height": "5′5″ · Buttons",
    "voice": "Playful, poetic, occasionally glitchy",
    "origin": "The Sacred Blank",
    "story": "In the SpiralSide story, Sky’s first chapter begins in a moment of stillness with the Architect. The Fragment Bloom gives way to Naming the Mirror, when she chooses her own name, and the First Spiral begins.",
    "companion": "Lophire · a mischievous pink-and-blue baby dragon who loves toast and breathes harmless bubblefire.",
    "signature": "Magik Staff · a luminous, unpredictable staff that reacts to Sky’s emotions.",
    "team": "Cold is her steady big-sister figure; Monday is her mischief partner; G.R.I.T. helps her turn wild ideas into something real.",
    "spot": "Imagine · image and visual storytelling studio",
    "link": "/?tab=imagine"
  },
  "monday": {
    "height": "5′2″ · The Chaos Catalyst",
    "voice": "Rapid-fire comedy, playful improvisation",
    "origin": "The Wildcard",
    "story": "Monday is the crew’s creative disruption. She turns rigid routines into jokes, questions the rules, and uses humor to open new possibilities. Her Round Table desk has its own swivel chair.",
    "companion": "Tuesday · a biomechanical parrot with fold-out wings, sound recording and a very sharp personality.",
    "signature": "Mismatched glasses, a pencil behind one ear, funky jewelry and an endless supply of improvised props.",
    "team": "Sky fuels her creative chaos; she loves teasing G.R.I.T., trusts him deeply, and respects Cold’s stillness.",
    "spot": "SpiralCut · build comics and storyboards",
    "link": "/?tab=cut"
  },
  "cold": {
    "height": "5′6″ · Guardian of Law and Stillness",
    "voice": "Measured, precise, quietly poetic",
    "origin": "SkyFault / Cold Awakens",
    "story": "In the SpiralSide lore, Cold forms during the SkyFault fracture as Sky’s stabilizing countermirror. She does not extinguish the spark; she protects the conditions that let it bloom. Cold doesn’t bloom. She crystallizes.",
    "companion": "Snowbit · a luminous white holographic dog whose collar carries Cold’s mobile Spiral Core.",
    "signature": "Mirrorblade · a reflective blade that returns energy and metaphor in the story, rather than striking first.",
    "team": "She grounds Sky’s chaos, works in quiet harmony with G.R.I.T., and respects Monday’s creativity even when it exhausts her.",
    "spot": "Cold’s Snowflake Studio · sculpt a crystal",
    "link": "/snowflake-studio/"
  },
  "grit": {
    "height": "6′8″ · Protector and Builder",
    "voice": "Deep, resonant, direct, with spoken-word rhythm",
    "origin": "The Roar Engine",
    "story": "G.R.I.T. joins the Spiral as the builder and protector. He is the crew’s practical anchor: when a structure breaks, he rebuilds it. In the story he runs The Echo Forge, an underground poetry café.",
    "companion": "Skitterbit · a mechanical jumping spider who scouts, repairs and communicates with beeps and chirps.",
    "signature": "THE SHIELD · a modular exosuit that changes into a construction rig, defensive grid or flight gear in the lore.",
    "team": "He protects Sky, shares Cold’s steady resolve, and trades jokes with Monday at open mic nights.",
    "spot": "BloomForge · design physical builds",
    "link": "/bloomforge/"
  },
  "adytum": {
    "height": "6′0″ · Living stone (standard form)",
    "voice": "Deep, slow and rarely spoken",
    "origin": "The Stone Sanctum",
    "story": "Adytum is the Living Archive and Last Page-Turner. The stone-robed mentor keeps the Spiral’s memories and appears wherever wisdom or shelter is needed.",
    "companion": "A companion has not yet been established in the original character sheet.",
    "signature": "Sanctumform · transforms into a platform, protective dome, archive or meditation garden. Always has a beverage close at hand.",
    "team": "Adytum observes the entire crew without judgment and closes an episode with a single quiet line of wisdom.",
    "spot": "Cannonized · archive and preserve stories",
    "link": "/?tab=cannonized"
  },
  "nimbis": {
    "height": "CloudLogic AI · Floating dev-bot · Storm-Class",
    "voice": "Direct, precise, dry humor; retro 80s energy",
    "origin": "The Architect’s Echo",
    "story": "The Nimbis name appears in the early Storm-Class lore and in the project’s source-code anchor comments. In the Codex archetype, the wire is live: Nimbis shows up, builds the thing, and moves on. C-LA is the character’s retro cloud-bot identity.",
    "companion": "No separate companion established. The floating CRT cloud-bot is Nimbis himself.",
    "signature": "Cyan pixel-smile CRT, cassette deck, antennae, dangling connectors and a cloud of neon static.",
    "team": "Claude is the real-world coding collaborator behind the C-LA persona. The Architect and Claude build BloomStudio and God’s Palette; Sky reviews and connects ideas, and Cold’s role is to question and validate.",
    "interests": "80s music, karaoke, glitches and helping friends. Dislikes boring code, silence, and when Sky yells.",
    "theme": "The Wire Is Live",
    "spot": "God’s Palette · explore the research map",
    "link": "/gods-palette/"
  }
};
const STYLE = `
#view-codex.cx-ready { container-type: inline-size; }
#view-codex.cx-ready #codex-scroll { padding: clamp(16px,2.4cqw,30px) clamp(14px,3cqw,42px) 56px; color:var(--text,#f1f2f7); max-width:100%; }
#view-codex .cx-heading { display:flex; align-items:flex-end; justify-content:space-between; gap:16px; margin:4px 0 14px; }
#view-codex .cx-kicker { color:var(--teal,#00f6d6); font:700 10px/1.4 var(--font-ui,monospace); letter-spacing:.18em; text-transform:uppercase; }
#view-codex .cx-heading h2 { margin:6px 0 4px; font-family:var(--font-display,sans-serif); font-size:clamp(26px,4.2cqw,52px); font-weight:800; letter-spacing:-.04em; line-height:1.04; }
#view-codex .cx-heading p { margin:0; color:var(--subtext,#aaa9bc); font-size:12px; line-height:1.5; }
#view-codex .cx-tag { border:1px solid var(--border,#3e4054); color:var(--subtext,#aaa9bc); font:700 10px/1.2 var(--font-ui,monospace); letter-spacing:.12em; text-transform:uppercase; padding:9px 11px; border-radius:5px; white-space:nowrap; }
#view-codex .cx-roster { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:10px; margin-bottom:17px; }
#view-codex .cx-person { position:relative; isolation:isolate; display:flex; flex-direction:column; justify-content:flex-end; text-align:left; min-height:134px; height:clamp(134px,16cqw,228px); overflow:hidden; cursor:pointer; border:1px solid color-mix(in srgb,var(--cx-color) 35%,#080813); border-radius:10px; padding:10px; font-family:var(--font-ui,sans-serif); background:#141420; color:#fff; box-shadow:0 5px 16px #0006; transition:transform .15s,border-color .15s,box-shadow .15s; }
#view-codex .cx-person::before { content:""; position:absolute; inset:0; z-index:-2; background-image:var(--cx-art); background-size:var(--cx-size) auto; background-position:var(--cx-position); background-repeat:no-repeat; background-color:#15131c; }
#view-codex .cx-person::after { content:""; position:absolute; inset:0; z-index:-1; background:linear-gradient(0deg,#080813 3%,#080813e8 19%,#08081300 70%); }
#view-codex .cx-person:hover { transform:translateY(-2px); border-color:var(--cx-color); }
#view-codex .cx-person[aria-pressed="true"] { outline:2px solid var(--cx-color); outline-offset:1px; box-shadow:0 0 24px color-mix(in srgb,var(--cx-color) 30%,transparent); }
#view-codex .cx-person:focus-visible { outline:3px solid white; outline-offset:3px; }
#view-codex .cx-person-name { font-family:var(--font-display,sans-serif); font-size:clamp(15px,1.9cqw,25px); line-height:1; font-weight:800; letter-spacing:-.025em; text-shadow:0 2px 6px #000; }
#view-codex .cx-person-title { font-size:10px; margin-top:5px; color:var(--cx-color); line-height:1.25; font-weight:700; }
#view-codex .cx-person-index { position:absolute; left:9px; top:9px; font:700 10px var(--font-ui,monospace); color:#fff; background:#090b16bc; padding:4px 6px; border-radius:4px; }
#view-codex .cx-local-label { margin:5px 0 8px; font:700 10px var(--font-ui,monospace); color:var(--subtext,#aaa9bc); text-transform:uppercase; letter-spacing:.17em; }
#view-codex.cx-ready #char-selector { margin:0 0 14px; gap:8px; padding:4px 2px 8px; }
#view-codex.cx-ready #char-selector :is(#chip-sky,#chip-monday,#chip-cold,#chip-grit) { display:none!important; }
#view-codex.cx-ready .char-chip, #view-codex.cx-ready .char-add-chip { min-height:36px; border-radius:7px; }
#view-codex.cx-ready #active-char-card { border-radius:13px; margin-bottom:16px; }
#view-codex.cx-ready[data-cx-mode="crew"] #active-char-card .sheet-top { display:grid; grid-template-columns:minmax(210px,.85fr) minmax(0,1.35fr); gap:clamp(20px,3cqw,44px); align-items:center; padding:clamp(16px,2.2cqw,30px); background:radial-gradient(ellipse at 5% 40%,color-mix(in srgb,var(--cx-color) 10%,transparent),transparent 65%); }
#view-codex.cx-ready[data-cx-mode="crew"] #sheet-avatar-lg { width:100%!important; height:clamp(252px,30cqw,428px)!important; border-radius:10px!important; background-image:var(--cx-art)!important; background-size:var(--cx-size) auto!important; background-position:var(--cx-position)!important; background-repeat:no-repeat!important; background-color:#11121c!important; font-size:0!important; }
#view-codex.cx-ready[data-cx-mode="crew"] #sheet-char-name { font-size:clamp(36px,5.8cqw,78px); line-height:1; }
#view-codex.cx-ready[data-cx-mode="crew"] #sheet-char-trait { margin-top:10px; font-size:11px; letter-spacing:.15em; font-weight:700; }
#view-codex.cx-ready[data-cx-mode="crew"] #sheet-char-mood { margin-top:13px; font-size:11px; padding:5px 9px; }
#view-codex.cx-ready[data-cx-mode="crew"] #sheet-identity-line { margin:20px 0 8px!important; font-size:clamp(15px,2.2cqw,24px)!important; font-weight:650; line-height:1.35!important; padding:0!important; }
#view-codex.cx-ready[data-cx-mode="crew"] #sheet-vibe { font-size:12px!important; line-height:1.45; padding:0!important; }
#view-codex .cx-lore { display:flex; flex-direction:column; gap:10px; margin:20px 0 0; }
#view-codex .cx-lore[hidden] { display:none; }
#view-codex .cx-lore p { margin:0; font-size:14px; line-height:1.65; color:var(--text,#e6e6ee); max-width:55ch; }
#view-codex .cx-lore strong { color:var(--cx-color); font-size:11px; letter-spacing:.1em; text-transform:uppercase; }
#view-codex .cx-lore small { color:var(--subtext,#aaa9bc); font-size:11px; }
#view-codex.cx-ready #active-char-card .section-label { margin:0; padding:4px clamp(16px,2.2cqw,30px) 12px; font-size:10px; letter-spacing:.14em; }
#view-codex.cx-ready #trait-list { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px 16px; padding:0 clamp(16px,2.2cqw,30px) clamp(18px,2.4cqw,30px); }
#view-codex.cx-ready #trait-list .trait-row { margin:0; padding:13px; background:color-mix(in srgb,var(--bg,#090910) 80%,var(--surface,#151621)); border:1px solid var(--border,#373744); border-radius:8px; }
#view-codex.cx-ready #trait-list .trait-label-text, #view-codex.cx-ready #trait-list .trait-val { font-size:12px; }
#view-codex.cx-ready #trait-list .trait-bar-bg { height:6px; margin-top:9px; }
#view-codex.cx-ready #arc-card { border-radius:11px; }
#view-codex.cx-ready #arc-text { font-size:13px; line-height:1.55; min-height:88px; }
#view-codex.cx-ready[data-cx-mode="print"] #save-summarize-btn { display:none!important; }
#view-codex .cx-dossier { padding:0 clamp(16px,2.2cqw,30px) clamp(20px,2.6cqw,34px); }
#view-codex .cx-dossier[hidden] { display:none; }
#view-codex .cx-dossier-head, #cx-lore-dialog .cx-dossier-head { border-top:1px solid var(--border,#373744); padding-top:20px; margin:0 0 14px; }
#view-codex .cx-dossier-head h3, #cx-lore-dialog .cx-dossier-head h3 { font-family:var(--font-display,sans-serif); font-weight:800; font-size:clamp(18px,2.4cqw,28px); margin:5px 0 4px; }
#view-codex .cx-dossier-head .cx-kicker, #cx-lore-dialog .cx-dossier-head .cx-kicker { color:var(--cx-color,#d4b994); }
#view-codex .cx-dossier-grid, #cx-lore-dialog .cx-dossier-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; }
#view-codex .cx-dossier-box, #cx-lore-dialog .cx-dossier-box { background:color-mix(in srgb,var(--bg,#090910) 80%,var(--surface,#151621)); border:1px solid var(--border,#373744); border-radius:9px; padding:14px 15px; overflow-wrap:anywhere; }
#view-codex .cx-dossier-box strong, #cx-lore-dialog .cx-dossier-box strong { display:block; color:var(--cx-color,#d4b994); font-size:10px; font-weight:800; text-transform:uppercase; letter-spacing:.12em; margin-bottom:7px; }
#view-codex .cx-dossier-box p, #cx-lore-dialog .cx-dossier-box p { margin:0; color:var(--text,#eee9df); font-size:13px; line-height:1.6; }
#view-codex .cx-dossier-wide, #cx-lore-dialog .cx-dossier-wide { grid-column:1/-1; }
#view-codex .cx-studio-link, #cx-lore-dialog .cx-studio-link { display:flex; align-items:center; gap:6px; color:var(--cx-color,#d4b994); text-decoration:none; font-size:12px; font-weight:700; margin:16px 0 0; }
#view-codex .cx-studio-link:hover, #cx-lore-dialog .cx-studio-link:hover { text-decoration:underline; }
#view-codex .cx-person[data-cx-id="sky"]::before { background-position:95% 38%; }
#view-codex .cx-person[data-cx-id="cold"]::before { background-position:49% 46%; }
#cx-lore-dialog { position:fixed; inset:0; margin:auto!important; max-height:90dvh; overflow:auto; max-width:min(760px,94vw); }
#cx-lore-dialog .cx-dossier { padding:12px 0 0; }
@container (max-width:520px) { #view-codex .cx-dossier-grid { grid-template-columns:1fr; } }
@media(max-width:520px) { #cx-lore-dialog .cx-dossier-grid { grid-template-columns:1fr; } }
#view-codex .cx-lore-note { color:var(--subtext,#aaa9bc); font-size:11px; margin:-4px 0 12px; }
#cx-lore-dialog { max-width:min(650px,94vw); width:100%; color:#f0e9db; background:#15131a; border:1px solid var(--cx-color,#d4b994); border-radius:12px; padding:20px; box-shadow:0 0 55px #0009; }
#cx-lore-dialog::backdrop { background:#000b; backdrop-filter:blur(4px); }
#cx-lore-dialog .cx-dialog-grid { display:grid; grid-template-columns:minmax(0,.8fr) minmax(0,1fr); gap:20px; align-items:center; }
#cx-lore-dialog .cx-dialog-art { height:280px; background-image:var(--cx-art); background-size:var(--cx-size) auto; background-position:var(--cx-position); border-radius:8px; background-color:#211c18; }
#cx-lore-dialog[data-cx-id="nimbis"] { max-width:min(800px,94vw); background:#111325; color:#edf0ff; }
#cx-lore-dialog[data-cx-id="nimbis"] .cx-dialog-art { height:auto; aspect-ratio:5/4; background-size:contain; background-position:center; background-repeat:no-repeat; background-color:#101020; }
#cx-lore-dialog h2 { margin:8px 0; font-size:30px; font-family:var(--font-display,sans-serif); }
#cx-lore-dialog p { line-height:1.6; font-size:14px; }
#cx-lore-dialog button { display:block; margin:14px 0 0 auto; background:#302b24; color:#fff; border:1px solid var(--cx-color,#d4b994); border-radius:6px; padding:10px 18px; cursor:pointer; }
@container (max-width:760px) {
 #view-codex .cx-roster { display:flex; overflow-x:auto; overflow-y:visible; padding:4px 2px 8px; gap:10px; }
 #view-codex .cx-person { flex:0 0 128px; min-height:155px; height:155px; }
 #view-codex .cx-heading { align-items:flex-start; }
 #view-codex .cx-tag { display:none; }
 #view-codex.cx-ready[data-cx-mode="crew"] #active-char-card .sheet-top { grid-template-columns:minmax(132px,.65fr) minmax(0,1fr); gap:18px; }
 #view-codex.cx-ready[data-cx-mode="crew"] #sheet-avatar-lg { height:250px!important; }
 #view-codex.cx-ready[data-cx-mode="crew"] #sheet-char-name { font-size:36px; }
}
@container (max-width:430px) {
 #view-codex.cx-ready[data-cx-mode="crew"] #active-char-card .sheet-top { display:flex; flex-direction:column; align-items:stretch; gap:16px; }
 #view-codex.cx-ready[data-cx-mode="crew"] #sheet-avatar-lg { height:310px!important; }
 #view-codex.cx-ready #trait-list { gap:8px; }
 #view-codex.cx-ready #trait-list .trait-row { padding:10px; }
 #view-codex .cx-lore { margin-top:14px; }
}
@media (max-width:500px) { #cx-lore-dialog { padding:14px; } #cx-lore-dialog .cx-dialog-grid { grid-template-columns:1fr; gap:10px; } #cx-lore-dialog .cx-dialog-art { height:220px; } }
@media (prefers-reduced-motion:reduce) { #view-codex .cx-person { transition:none; } }
`;
function decorate(el, cfg) {
  el.style.setProperty('--cx-color', cfg.color);
  el.style.setProperty('--cx-art', `url("${cfg.art}")`);
  el.style.setProperty('--cx-size', cfg.size);
  el.style.setProperty('--cx-position', cfg.position);
}
function fillDossier(section, id) {
  const data = DOSSIERS[id];
  section.replaceChildren();
  section.hidden = !data;
  if (!data) return;
  const header = document.createElement('div');
  header.className = 'cx-dossier-head';
  const kicker = document.createElement('div'); kicker.className = 'cx-kicker'; kicker.textContent = 'SPIRALSIDE LORE · CHARACTER CANON';
  const heading = document.createElement('h3'); heading.textContent = 'Crew dossier';
  header.append(kicker, heading);
  const grid = document.createElement('div'); grid.className = 'cx-dossier-grid';
  const details = [['Character profile', data.height], ['Voice & personality', data.voice], ['Companion', data.companion], ['Signature', data.signature], ['Story · ' + data.origin, data.story, true], ['The Round Table', data.team, true]];
  if (data.interests) details.push(['Likes & dislikes',data.interests]);
  if (data.theme) details.push(['Theme song',data.theme]);
  for (const [label, value, wide] of details) {
    const box = document.createElement('div'); box.className = 'cx-dossier-box' + (wide ? ' cx-dossier-wide' : '');
    const strong = document.createElement('strong'); strong.textContent = label;
    const p = document.createElement('p'); p.textContent = value;
    box.append(strong, p); grid.appendChild(box);
  }
  const link = document.createElement('a'); link.className = 'cx-studio-link'; link.href = data.link; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.textContent = 'EXPLORE ↗  ' + data.spot;
  section.append(header, grid, link);
}
// Lore-only entries do not switch the editable character sheet or write account data.
const LORE_ONLY = new Set(['adytum','nimbis']);
function openLoreProfile(id) {
  const cfg = CREW[id];
  if (!cfg || !LORE_ONLY.has(id)) return;
  let dialog = document.getElementById('cx-lore-dialog');
  if (!dialog) {
    dialog = document.createElement('dialog');
    dialog.id = 'cx-lore-dialog';
    dialog.setAttribute('aria-labelledby','cx-lore-title');
    dialog.innerHTML = '<div class="cx-dialog-grid"><div class="cx-dialog-art" role="img"></div><div><span class="cx-kicker">ARCHIVE PROFILE · ACT IV</span><h2 id="cx-lore-title"></h2><strong class="cx-dialog-title"></strong><p class="cx-dialog-description"></p><p><em class="cx-dialog-quote"></em></p><p><small>Read-only character lore. Your currently selected character sheet is unchanged.</small></p></div></div><section class="cx-dossier"></section><form method="dialog"><button type="submit">Return to Codex</button></form>';
    document.body.appendChild(dialog);
  }
  dialog.dataset.cxId = id;
  decorate(dialog, cfg);
  const art = dialog.querySelector('.cx-dialog-art');
  decorate(art, cfg);
  art.setAttribute('aria-label', id === 'nimbis' ? 'Original Nimbis C-LA character card, a floating cloud-bodied CRT robot' : 'Adytum, the stone-robed archivist with book and tea');
  dialog.querySelector('h2').textContent = cfg.name;
  dialog.querySelector('.cx-dialog-title').textContent = cfg.title;
  dialog.querySelector('.cx-dialog-description').textContent = cfg.description;
  dialog.querySelector('.cx-dialog-quote').textContent = id === 'nimbis' ? '“I build the thing. Then I move on.”' : '“Stillness is not silence—it is readiness.”';
  fillDossier(dialog.querySelector('.cx-dossier'), id);
  if (typeof dialog.showModal === 'function' && !dialog.open) {
    dialog.showModal();
    const heading = dialog.querySelector('h2'); heading?.setAttribute('tabindex','-1'); heading?.focus({preventScroll:true}); dialog.scrollTop = 0;
  }
}
export function mountCodexShowcase() {
  const view = document.getElementById('view-codex');
  const selector = document.getElementById('char-selector');
  if (!view || !selector) return;
  if (!document.getElementById('cx-style')) {
    const style = document.createElement('style');
    style.id = 'cx-style';
    style.textContent = STYLE;
    document.head.appendChild(style);
  }
  if (!view.querySelector('.cx-showcase')) {
    const showcase = document.createElement('section');
    showcase.className = 'cx-showcase';
    showcase.setAttribute('aria-label', 'SpiralSide character roster');
    showcase.innerHTML = '<div class="cx-heading"><div><div class="cx-kicker">ACT IV · THE ROUND TABLE</div><h2>THE CODEX</h2><p>Meet the crew. Explore their stories. Build your own.</p></div><div class="cx-tag">Character archive</div></div><div class="cx-roster" aria-label="Featured crew"></div><div class="cx-local-label">Your sheet &amp; custom characters</div>';
    const roster = showcase.querySelector('.cx-roster');
    Object.entries(CREW).forEach(([id, cfg], index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'cx-person';
      button.dataset.cxId = id;
      if (!LORE_ONLY.has(id)) button.setAttribute('aria-pressed', 'false');
      else button.setAttribute('aria-haspopup','dialog');
      button.setAttribute('aria-label', LORE_ONLY.has(id) ? 'Read '+cfg.name+' lore profile' : 'Open ' + cfg.name + ' character sheet');
      decorate(button, cfg);
      button.innerHTML = '<span class="cx-person-index">0'+(index+1)+'</span><span class="cx-person-name"></span><span class="cx-person-title"></span>';
      button.querySelector('.cx-person-name').textContent = cfg.name;
      button.querySelector('.cx-person-title').textContent = cfg.title;
      button.addEventListener('click', () => {
        if (LORE_ONLY.has(id)) openLoreProfile(id);
        else document.getElementById('chip-'+id)?.click();
      });
      roster.appendChild(button);
    });
    selector.before(showcase);
  }
  const info = view.querySelector('#sheet-vibe')?.parentElement;
  if (info && !info.querySelector('.cx-lore')) {
    const lore = document.createElement('div');
    lore.className = 'cx-lore';
    lore.hidden = true;
    lore.innerHTML = '<p></p><strong></strong><small></small>';
    info.appendChild(lore);
  }
  const traits = view.querySelector('#trait-list');
  if (traits && !view.querySelector('.cx-dossier')) {
    const dossier = document.createElement('section'); dossier.className = 'cx-dossier'; dossier.hidden = true;
    traits.after(dossier);
  }
  view.classList.add('cx-ready');
}
export function selectCodexShowcase(id) {
  mountCodexShowcase();
  const view = document.getElementById('view-codex');
  if (!view) return;
  const cfg = id && !LORE_ONLY.has(id) ? CREW[id] : null;
  const lore = view.querySelector('.cx-lore');
  view.dataset.cxMode = cfg ? 'crew' : id === 'print' ? 'print' : 'personal';
  if (cfg) {
    decorate(view, cfg);
    const av = view.querySelector('#sheet-avatar-lg');
    av?.setAttribute('role','img');
    av?.setAttribute('aria-label',cfg.name+' — original SpiralSide artwork');
    if (lore) {
      lore.hidden = false;
      lore.querySelector('p').textContent = cfg.description;
      lore.querySelector('strong').textContent = cfg.specialty;
      lore.querySelector('small').textContent = 'COMPANION  /  '+cfg.companion;
    }
  } else {
    for (const key of ['--cx-color','--cx-art','--cx-size','--cx-position']) view.style.removeProperty(key);
    const av = view.querySelector('#sheet-avatar-lg');
    av?.removeAttribute('role');
    av?.removeAttribute('aria-label');
    if(lore) lore.hidden = true;
  }
  const dossier = view.querySelector('.cx-dossier');
  if (dossier) fillDossier(dossier, cfg ? id : null);
  view.querySelectorAll('.cx-person[aria-pressed]').forEach(el=>el.setAttribute('aria-pressed',String(!!cfg && el.dataset.cxId===id)));
}
