"""Patch the spiralside.com BloomStudio bundle from build 141 to build 142: collectible cards in the
game, a CARDS panel in the pause menu, and a CARD LOOK editor for the Character Sheets.

  CARDS IN THE GAME
  * Cards made in Actor -> CHARACTER SHEETS & CARDS are copied into the project (gameCards, art
    shrunk to 128px), so the game, backups and exports have them. They re-sync when you save a
    card in the sheets, close the sheets, or press SYNC in the Card brush.
  * Map -> ENTITIES -> Card: pick which card from your roster and click the map to place it.
  * Walking over a Card collects it (remembered like coins; saved with CONTINUE). A NEW CARD!
    reveal shows it big; any key, click or pad A/B closes it.
  * STATS shows "Cards  got / total" (total = different cards placed in the game).
    HUD / Logic get two names: cards and cardsTotal.
  * Pause menu: a CARDS panel (under MAP by default) with every card in the game. Collected ones
    show their art; click one to see it full size and FLIP it to read the back.

  CHARACTER SHEETS SCREEN
  * Fills the viewport (no 1280px cap), roomier fields, taller text boxes.
  * Inspector -> SHEETS & CARD LOOK (shown while the sheets are open): TEXT SIZE for the whole
    screen, and the card's look - width, height, corners, border, frame, background, glow,
    title font / colour / size, kind and text colours, art height, pixel art. The same look is
    used for the cards in the game.

  * Four new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build142_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.33", "2.10.34"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "141", "142"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The run-time pickup lists are built in three places (start, room enter, respawn); cards follow potions.
POTION_LINE = "    this.runPotions = ents.filter(e => e.type === 'potion').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, got: false }));"
CARD_LINE = POTION_LINE + "\n    this.runCards = ents.filter(e => e.type === 'card').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, cardId: e.cardId || '', got: false }));"

PATCHES = [
    # ---------------- saving ----------------
    ("'petName','petAutoCollect','petCfg',", "'petName','petAutoCollect','petCfg','gameCards','cardLook',"),
    ("      petCfg: this.state.petCfg || null,\n",
     "      petCfg: this.state.petCfg || null,\n      gameCards: this.state.gameCards || [],\n      cardLook: this.state.cardLook || null,\n"),
    ("          if (d.petCfg && typeof d.petCfg === 'object') next.petCfg = d.petCfg;",
     "          if (d.petCfg && typeof d.petCfg === 'object') next.petCfg = d.petCfg;\n"
     "          if (Array.isArray(d.gameCards)) next.gameCards = d.gameCards.filter(c => c && c.id);\n"
     "          if (d.cardLook && typeof d.cardLook === 'object') next.cardLook = d.cardLook;"),

    # ---------------- run-time: collected, pickup, drawing, freeze while a reveal is up ----------------
    ("    (this.runPotions || []).forEach(o => { if (C[k('potion', o)]) o.got = true; });",
     "    (this.runPotions || []).forEach(o => { if (C[k('potion', o)]) o.got = true; });\n"
     "    (this.runCards || []).forEach(o => { if (C[k('card', o)]) o.got = true; });"),
    ("  checkItemPickups(t) {\n", "  checkItemPickups(t) {\n    this.bsCardPickup(t);\n"),
    ("      this.potionEls = [];",
     "      this.cardEls = [];\n"
     "      (this.runCards || []).forEach((cd, idx) => {\n"
     "        layers.push(React.createElement('div', { key: 'card' + (this._runGen || 0) + '_' + idx, ref: (el) => { if (el) this.cardEls[idx] = el; },\n"
     "          style: { position: 'absolute', left: 0, top: 0, transform: 'translate(' + (cd.cx * 32) + 'px,' + (cd.cy * 32) + 'px)', width: '32px', height: '32px', display: cd.got ? 'none' : 'flex', alignItems: 'center', justifyContent: 'center', filter: 'drop-shadow(0 0 4px ' + this.bsCardLook().glowCol + ')' } },\n"
     "          this.bsCardGlyph(24, cd.cardId)));\n"
     "      });\n"
     "      this.potionEls = [];"),
    ("    if (this.state.paused) { return; }",
     "    if (this.state.paused) { return; }\n"
     "    if (this.state.bsCardReveal) {\n"
     "      // A NEW CARD reveal is up: the game waits; pad A or B closes it.\n"
     "      const gR = this.padSlot(0), ab2 = !!(gR && ((gR.buttons[0] && gR.buttons[0].pressed) || (gR.buttons[1] && gR.buttons[1].pressed)));\n"
     "      if (ab2 && !this._bsRevealPad && performance.now() > (this._bsRevealAt || 0) + 350) this.bsCardRevealClose();\n"
     "      this._bsRevealPad = ab2;\n"
     "      return;\n"
     "    }"),
    ("      case 'roomTime': return Math.floor(this._elapsed || 0);",
     "      case 'roomTime': return Math.floor(this._elapsed || 0);\n"
     "      case 'cards': return this.bsCardsGotIds().size;\n"
     "      case 'cardsTotal': return this.bsCardsTotal();"),

    # ---------------- Map: Card brush, placing, editor glyph ----------------
    ("['chest', '\u25a3 Chest', '#b9863f'], ", "['chest', '\u25a3 Chest', '#b9863f'], ['card', '\u2756 Card', '#e7c6ff'], "),
    ("    if (type === 'powerup') extra = { power: this.state.brushPower || 'wallJump' };",
     "    if (type === 'powerup') extra = { power: this.state.brushPower || 'wallJump' };\n"
     "    if (type === 'card') {\n"
     "      const cid = (this.bsCardById(this.state.bsCardBrush) || this.bsCards()[0] || {}).id || '';\n"
     "      extra = { cardId: cid };\n"
     "      if (!cid) this.log('\\u26a0 No cards yet \\u2014 make one in Actor \\u2192 CHARACTER SHEETS & CARDS, save it, then SYNC.', '#ff9d5c');\n"
     "    }"),
    ("        const glyph = e.type === 'firebar' ? this.fireBarGlyph(30, e) : ",
     "        const glyph = e.type === 'card' ? this.bsCardGlyph(26, e.cardId) : e.type === 'firebar' ? this.fireBarGlyph(30, e) : "),
    ("      showQuestItem: mode === 'map' && s.brushKind === 'questitem',",
     "      showQuestItem: mode === 'map' && s.brushKind === 'questitem',\n"
     "      showCardBrush: mode === 'map' && s.brushKind === 'card',\n"
     "      bsCardBrushUI: mode === 'map' && s.brushKind === 'card' ? this.bsMenuSafe('cards', () => this.bsCardBrushUI()) : null,\n"
     "      bsCardReveal: s.bsCardReveal ? this.bsMenuSafe('card reveal', () => this.bsCardRevealEl()) : null,"),

    # ---------------- Pause menu: CARDS panel ----------------
    ("      panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }],",
     "      panels: [{ id: 'map', on: true }, { id: 'cards', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }],"),
    ("      panels: (Array.isArray(d.panels) && d.panels.filter(x => x && x.id).length) ? (() => { const ps = d.panels.filter(x => x && x.id); return ps.some(x => x.id === 'stats') ? ps : ps.concat([{ id: 'stats', on: true }]); })() : def.panels,",
     "      panels: (Array.isArray(d.panels) && d.panels.filter(x => x && x.id).length) ? this.bsMenuPanelsFix(d.panels) : def.panels,"),
    ("      if (!cur.panels.some(x => x.id === 'stats')) cur.panels.push({ id: 'stats', on: true });",
     "      cur.panels = this.bsMenuPanelsFix(cur.panels);"),
    ("      stats: () => this.bsMenuStats(d, preview, panelStyle, h2, textSt)\n    };",
     "      stats: () => this.bsMenuStats(d, preview, panelStyle, h2, textSt),\n"
     "      cards: () => this.bsMenuCardsPanel(d, preview, panelStyle, h2, textSt)\n    };"),
    ("    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id]);\n    // Side by side: STATS joins",
     "    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id] && (x.id !== 'cards' || preview || this.bsCardsTotal() > 0));\n    // Side by side: STATS joins"),
    ("    shown.forEach(x => { if (d.layout !== 'stack' && x.id === 'stats' && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });",
     "    shown.forEach(x => { if (d.layout !== 'stack' && (x.id === 'stats' || x.id === 'cards') && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });"),
    ("    shown.forEach(x => { if (x.id === 'stats' && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });",
     "    shown.forEach(x => { if ((x.id === 'stats' || x.id === 'cards') && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });"),
    ("    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT', stats: 'STATS (under the panel above)' };",
     "    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT', stats: 'STATS (under the panel above)', cards: 'CARDS (under the panel above)' };"),
    ("      style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, content);",
     "      style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, content, s.bsCardOpen ? this.bsCardModal() : null);"),
    ("    return out;\n  }\n  bsMenuStats(",
     "    // Cards collected (build 142): shown whenever the game has cards placed.\n"
     "    if (this.bsCardsTotal() > 0 && !out.some(r => r.id === 'cards')) out.push({ id: 'cards', icon: '\\u2756', color: this.bsCardLook().kindColor, label: 'Cards', value: (preview ? 0 : this.bsCardsGotIds().size) + ' / ' + this.bsCardsTotal() });\n"
     "    return out;\n  }\n  bsMenuStats("),

    # ---------------- Character Sheets: look, fit, sync ----------------
    ("      srcDoc:window.BLOOM_SHEETS_HTML,", "      srcDoc:this.bsSheetsDoc(),"),
    ("      frame.contentWindow.postMessage({ type:'ashshaph.actor-context', context }, '*');",
     "      frame.contentWindow.postMessage({ type:'ashshaph.actor-context', context }, '*');\n"
     "      frame.contentWindow.postMessage({ type:'bloomstudio.sheet-look', css: this.bsCardLookCss() }, '*');"),
    ("    const signature = JSON.stringify(context);",
     "    const signature = JSON.stringify(context) + this.bsCardLookCss();\n    this.bsSheetsListen();"),
    ("      bsActorCloseSheets: () => { this._bsActorSheets = false; this.forceUpdate(); },",
     "      bsActorCloseSheets: () => { this._bsActorSheets = false; this.forceUpdate(); this.bsCardsSync(true); },\n"
     "      bsSheetLookUI: mode === 'actor' && this._bsActorSheets ? this.bsMenuSafe('card look', () => this.bsSheetLookUI()) : null,"),
]

# Markup: the Card brush panel (Map), the reveal over the game, the look editor (Actor).
MARKUP_PATCHES = [
    ('            <sc-if value="{{ showQuestItem }}" hint-placeholder-val="{{ false }}">',
     '            <sc-if value="{{ showCardBrush }}" hint-placeholder-val="{{ false }}">\n'
     '              <div style="margin-top:14px">{{ bsCardBrushUI }}</div>\n'
     '            </sc-if>\n'
     '            <sc-if value="{{ showQuestItem }}" hint-placeholder-val="{{ false }}">'),
    ('{{ bsPauseScreen }}\n</sc-if>', '{{ bsPauseScreen }}\n</sc-if>\n{{ bsCardReveal }}'),
    ('CHARACTER SHEETS &amp; CARDS</button>', 'CHARACTER SHEETS &amp; CARDS</button>\n            <div>{{ bsSheetLookUI }}</div>'),
]

HELPERS = r"""  // ---- Collectible cards in the game + card look (build 142) ----
  BS_CARD_LOOK = { textSize: 16, w: 320, h: 285, radius: 10, border: '#ae875f', borderW: 2, frame: '#20243b', bg: '#0d1020', glow: 0, glowCol: '#f8d66d',
    titleFont: "Georgia,'Times New Roman',serif", titleColor: '#f8d66d', titleSize: 24, kindColor: '#d85cff', textColor: '#f7f3ff', artH: 140, artPixel: 1 };
  bsCardLook() { return Object.assign({}, this.BS_CARD_LOOK, (this.state && this.state.cardLook) || {}); }
  bsCardLookSet(k, v) {
    this.setState(s => { const c = Object.assign({}, s.cardLook || {}); if (v == null) delete c[k]; else c[k] = v; return { cardLook: c }; });
    setTimeout(() => this.saveState(), 0);
  }
  bsCardLookCss() {
    // CSS for the Character Sheets page: fill the viewport, roomier fields, and the card look.
    const L = this.bsCardLook(), glow = Number(L.glow) > 0 ? ',0 0 ' + L.glow + 'px ' + L.glowCol : '';
    return 'html,body{font-size:' + L.textSize + 'px}'
      + '.workspace{max-width:none;padding:1rem 1.25rem;grid-template-columns:minmax(200px,250px) minmax(0,1fr)}header{padding:.8rem 1.25rem}'
      + 'input,textarea,select{padding:.6rem .7rem}textarea{min-height:7em}button{padding:.5rem .8rem}'
      + '.collectible{width:min(100%,' + L.w + 'px);min-height:' + L.h + 'px;border:' + L.borderW + 'px solid ' + L.border + ';border-radius:' + L.radius + 'px;background:' + L.bg + ';box-shadow:inset 0 0 0 4px ' + L.frame + glow + '}'
      + '.collectible-front h3{font-family:' + L.titleFont + ';color:' + L.titleColor + ';font-size:' + L.titleSize + 'px}'
      + '.collectible-kind{color:' + L.kindColor + '}#card-caption,.collectible-back{color:' + L.textColor + '}'
      + '.collectible-front img{height:' + L.artH + 'px;image-rendering:' + (Number(L.artPixel) ? 'pixelated' : 'auto') + '}';
  }
  bsSheetsDoc() {
    // The sheets page plus a tiny bridge: take the look from the studio; tell the studio when a card is saved.
    const base = window.BLOOM_SHEETS_HTML || '';
    if (this._bsSheetsDocBase === base && this._bsSheetsDoc) return this._bsSheetsDoc;
    const bridge = '<style id="bs-look"></style><script>(function(){'
      + 'window.addEventListener("message",function(e){if(e.source!==window.parent)return;var d=e.data||{};if(d.type==="bloomstudio.sheet-look"){var s=document.getElementById("bs-look");if(s)s.textContent=d.css||"";}});'
      + 'var b=document.getElementById("save");if(b)b.addEventListener("click",function(){setTimeout(function(){try{window.parent.postMessage({type:"bloomstudio.sheets-saved"},"*");}catch(x){}},500);});'
      + '})();<\/script>';
    const i = base.lastIndexOf('</body>');
    this._bsSheetsDocBase = base;
    this._bsSheetsDoc = i >= 0 ? base.slice(0, i) + bridge + base.slice(i) : base + bridge;
    return this._bsSheetsDoc;
  }
  bsSheetsListen() {
    // Once: a card saved in the sheets re-syncs the game's cards.
    if (this._bsSheetsListening) return;
    this._bsSheetsListening = true;
    window.addEventListener('message', ev => { if (ev && ev.data && ev.data.type === 'bloomstudio.sheets-saved') this.bsCardsSync(true); });
  }
  bsCards() { return Array.isArray(this.state.gameCards) ? this.state.gameCards.filter(c => c && c.id) : []; }
  bsCardById(id) { return id ? this.bsCards().find(c => c.id === id) || null : null; }
  bsShrinkArt(src, max) {
    // Scale a portrait down so the project file stays small.
    return new Promise(res => {
      if (!src || typeof src !== 'string' || src.indexOf('data:image') !== 0) { res(''); return; }
      const img = new Image();
      img.onload = () => {
        const k = Math.min(1, max / Math.max(img.width || 1, img.height || 1));
        if (k >= 1 && src.length < 60000) { res(src); return; }
        const cv = document.createElement('canvas');
        cv.width = Math.max(1, Math.round(img.width * k)); cv.height = Math.max(1, Math.round(img.height * k));
        const g = cv.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(img, 0, 0, cv.width, cv.height);
        try { res(cv.toDataURL('image/png')); } catch (e) { res(''); }
      };
      img.onerror = () => res('');
      img.src = src;
    });
  }
  bsCardsSync(quiet) {
    // Copy the roster from the Character Sheets (this browser) into the project's gameCards.
    return new Promise(done => {
      if (!window.indexedDB) { done(0); return; }
      let req;
      try { req = indexedDB.open('bloomstudio-character-sheets', 1); } catch (e) { done(0); return; }
      req.onupgradeneeded = () => { try { req.result.createObjectStore('characters', { keyPath: 'id' }); } catch (e) {} };
      req.onerror = () => done(0);
      req.onsuccess = () => {
        const db = req.result;
        let q;
        try { q = db.transaction('characters').objectStore('characters').getAll(); } catch (e) { db.close(); done(0); return; }
        q.onerror = () => { db.close(); done(0); };
        q.onsuccess = async () => {
          const recs = (q.result || []).filter(r => r && r.id && String(r.name || '').trim());
          const old = new Map(this.bsCards().map(c => [c.id, c]));
          const out = [];
          for (const r of recs) {
            const src = String(r.portrait || ''), sig = src.length + ':' + src.slice(-40);
            const prev = old.get(r.id);
            const art = prev && prev.artSig === sig ? prev.art : await this.bsShrinkArt(src, 128);
            const back = [['Description', r.description], ['Use or effect', r.effect], ['Brief history', r.history]]
              .filter(x => String(x[1] || '').trim()).map(x => x[0] + '\n' + String(x[1]).trim()).join('\n\n');
            out.push({ id: r.id, kind: r.kind || 'character', name: String(r.name).trim(), subtitle: String(r.role || '').trim(), front: String(r.front || '').trim(), back, art, artSig: sig });
          }
          // Cards already placed in the game stay even if this browser's roster no longer has them.
          const placed = new Set(this.bsCardsPlaced().map(p => p.cardId));
          old.forEach((c, id) => { if (!out.some(x => x.id === id) && placed.has(id)) out.push(c); });
          db.close();
          this.setState({ gameCards: out });
          setTimeout(() => this.saveState(), 0);
          if (!quiet) this.log('Cards synced from the Character Sheets \u00b7 ' + out.length + ' card' + (out.length === 1 ? '' : 's'), '#e7c6ff');
          done(out.length);
        };
      };
    });
  }
  bsCardsPlaced() {
    // Every Card entity in every room: [{ ri, cx, cy, cardId }].
    const s = this.state, out = [];
    (s.rooms || []).forEach((r, ri) => {
      const ents = ri === s.roomIndex ? (s.entities || []) : ((r && r.entities) || []);
      ents.forEach(e => { if (e && e.type === 'card') out.push({ ri, cx: e.cx, cy: e.cy, cardId: e.cardId || '' }); });
    });
    if (!(s.rooms || []).length) (s.entities || []).forEach(e => { if (e && e.type === 'card') out.push({ ri: s.roomIndex || 0, cx: e.cx, cy: e.cy, cardId: e.cardId || '' }); });
    return out;
  }
  bsCardsTotal() { return new Set(this.bsCardsPlaced().map(p => p.cardId).filter(Boolean)).size; }
  bsCardsGotIds() {
    // Card ids the player has collected (from the same record that remembers coins).
    const C = this._collected || {}, out = new Set();
    const keys = Object.keys(C).filter(k => C[k] && /:card$/.test(k));
    if (!keys.length) return out;
    const placed = this.bsCardsPlaced();
    keys.forEach(k => {
      const m = /^(\d+):(-?\d+),(-?\d+):card$/.exec(k); if (!m) return;
      const p = placed.find(q => q.ri === +m[1] && q.cx === +m[2] && q.cy === +m[3]);
      if (p && p.cardId) out.add(p.cardId);
    });
    return out;
  }
  bsCardPickup(t) {
    // Walk over a card: collect it, hide it, show the NEW CARD reveal.
    if (!this.player || !(this.runCards || []).length) return;
    (this.runCards || []).forEach((cd, idx) => {
      if (cd.got) return;
      if (Math.hypot((cd.cx * 32 + 16) - (this.player.px + 16), (cd.cy * 32 + 16) - (this.player.py + 16)) >= 22) return;
      cd.got = true;
      this.markCollected('card', cd.cx, cd.cy);
      const el = this.cardEls && this.cardEls[idx]; if (el) el.style.display = 'none';
      this.sfx('chest');
      const card = this.bsCardById(cd.cardId);
      this.log('New card: ' + ((card && card.name) || 'card') + ' \u2756 ' + this.bsCardsGotIds().size + ' / ' + this.bsCardsTotal(), '#e7c6ff');
      this.fireEvent('collect_card');
      this.updateHud && this.updateHud();
      if (card) {
        this.keys && this.keys.clear && this.keys.clear();
        this._bsRevealAt = performance.now();
        this.setState({ bsCardReveal: card.id, bsCardFlip: false });
        if (this._bsRevealKh) window.removeEventListener('keydown', this._bsRevealKh, true);
        this._bsRevealKh = ev => {
          if (performance.now() < (this._bsRevealAt || 0) + 350) return;
          ev.preventDefault(); ev.stopPropagation(); this.bsCardRevealClose();
        };
        window.addEventListener('keydown', this._bsRevealKh, true);
      }
    });
  }
  bsCardRevealClose() {
    if (this._bsRevealKh) { window.removeEventListener('keydown', this._bsRevealKh, true); this._bsRevealKh = null; }
    this.keys && this.keys.clear && this.keys.clear();
    this.setState({ bsCardReveal: null });
  }
  bsCardGlyph(size, cardId) {
    // A small card for the map and the world: frame + art (or a mark when there is no art yet).
    const h = React.createElement, L = this.bsCardLook(), c = this.bsCardById(cardId);
    const w = Math.round(size * 0.78);
    return h('div', { style: { width: w + 'px', height: size + 'px', boxSizing: 'border-box', borderRadius: Math.max(2, Math.round(L.radius * size / L.h)) + 'px', border: '2px solid ' + L.border, background: L.bg,
      boxShadow: 'inset 0 0 0 1px ' + L.frame, display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' } },
      c && c.art ? h('div', { style: { width: '86%', height: '80%', background: 'url("' + c.art + '") center/contain no-repeat', imageRendering: 'pixelated' } })
        : h('span', { style: { color: L.kindColor, fontSize: Math.round(size * 0.5) + 'px', lineHeight: 1 } }, c ? '\u2756' : '?'));
  }
  bsCardEl(card, width, opts) {
    // One card at any width, using the CARD LOOK. opts: { back, locked, mini }.
    const h = React.createElement, L = this.bsCardLook(), o = opts || {};
    const k = width / L.w, H = Math.round(L.h * k);
    const box = { width: width + 'px', minHeight: H + 'px', boxSizing: 'border-box', border: Math.max(1, Math.round(L.borderW * Math.max(k, 0.5))) + 'px solid ' + L.border, borderRadius: Math.max(2, Math.round(L.radius * k)) + 'px',
      background: L.bg, boxShadow: 'inset 0 0 0 ' + Math.max(1, Math.round(4 * k)) + 'px ' + L.frame + (Number(L.glow) > 0 ? ',0 0 ' + Math.round(L.glow * Math.max(k, 0.4)) + 'px ' + L.glowCol : ''),
      padding: Math.max(3, Math.round(16 * k)) + 'px', textAlign: 'center', color: L.textColor, overflow: 'hidden', display: 'flex', flexDirection: 'column', gap: Math.max(2, Math.round(6 * k)) + 'px' };
    if (o.locked) return h('div', { style: Object.assign(box, { justifyContent: 'center', alignItems: 'center', opacity: 0.55 }) }, h('span', { style: { fontSize: Math.max(12, Math.round(54 * k)) + 'px', color: L.kindColor } }, '?'));
    if (!card) return h('div', { style: box });
    if (o.back) return h('div', { style: Object.assign(box, { textAlign: 'left', whiteSpace: 'pre-wrap', overflowY: 'auto', fontSize: Math.max(8, Math.round(L.textSize * k)) + 'px', lineHeight: 1.45 }) },
      card.back || 'Nothing on the back yet.');
    const kind = card.subtitle || ({ character: 'Character', weapon: 'Weapon', item: 'Item' })[card.kind] || '';
    return h('div', { style: box },
      o.mini ? null : h('div', { style: { fontSize: Math.max(7, Math.round(12 * k)) + 'px', letterSpacing: '0.12em', textTransform: 'uppercase', color: L.kindColor } }, kind),
      h('div', { style: { fontFamily: L.titleFont, color: L.titleColor, fontSize: Math.max(7, Math.round(L.titleSize * k)) + 'px', lineHeight: 1.15, overflowWrap: 'anywhere' } }, card.name),
      card.art ? h('div', { style: { height: Math.max(16, Math.round(L.artH * k)) + 'px', background: 'url("' + card.art + '") center/contain no-repeat', imageRendering: Number(L.artPixel) ? 'pixelated' : 'auto' } }) : null,
      (!o.mini && card.front) ? h('div', { style: { fontSize: Math.max(8, Math.round(L.textSize * k)) + 'px', overflowWrap: 'anywhere' } }, card.front) : null);
  }
  bsMenuPanelsFix(list) {
    // Clean a saved panel list; older menus gain STATS (end) and CARDS (after MAP).
    const ps = (Array.isArray(list) ? list : []).filter(x => x && x.id);
    if (!ps.some(x => x.id === 'stats')) ps.push({ id: 'stats', on: true });
    if (!ps.some(x => x.id === 'cards')) { const mi = ps.findIndex(x => x.id === 'map'); ps.splice(mi >= 0 ? mi + 1 : 0, 0, { id: 'cards', on: true }); }
    return ps;
  }
  bsMenuCardsPanel(d, preview, panelStyle, h2, textSt) {
    // CARDS panel: every card in the game; collected ones open full size.
    const h = React.createElement, s = this.state;
    const ids = [...new Set(this.bsCardsPlaced().map(p => p.cardId).filter(Boolean))];
    const got = this.bsCardsGotIds();
    const order = this.bsCards().map(c => c.id);
    ids.sort((a, b) => order.indexOf(a) - order.indexOf(b));
    const items = ids.map(id => {
      const c = this.bsCardById(id), have = preview || got.has(id);
      return h('button', { key: 'c-' + id, title: have && c ? c.name : 'Not found yet', onClick: () => { if (have && c) this.setState({ bsCardOpen: id, bsCardFlip: false }); },
        style: { padding: 0, margin: 0, border: 0, background: 'transparent', cursor: have ? 'pointer' : 'default', display: 'flex', justifyContent: 'center', width: '100%' } },
        this.bsCardEl(c, 60, { mini: true, locked: !have || !c }));
    });
    const count = (preview ? ids.length : ids.filter(id => got.has(id)).length) + ' / ' + ids.length;
    return h('section', { key: 'cards', style: panelStyle }, h2('CARDS'),
      h('div', { style: Object.assign({}, textSt, { margin: '0 0 8px', opacity: 0.75 }) }, 'Collected ' + count),
      ids.length ? h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(64px, 1fr))', gap: '8px' } }, items)
        : h('div', { style: Object.assign({}, textSt, { opacity: 0.5 }) }, 'Place Card pickups on the map (Map \u2192 ENTITIES \u2192 Card).'));
  }
  bsCardModal() {
    // A collected card, full size, with FLIP and CLOSE (inside the pause screen).
    const h = React.createElement, s = this.state, c = this.bsCardById(s.bsCardOpen), L = this.bsCardLook();
    if (!c) return null;
    const btn = (label, fn) => h('button', { key: label, onClick: e => { e.stopPropagation(); fn(); }, style: { padding: '8px 16px', margin: '0 4px', border: '1px solid ' + L.border, borderRadius: '4px', background: 'rgba(0,0,0,0.5)', color: L.textColor, cursor: 'pointer', fontFamily: 'inherit', letterSpacing: '1px' } }, label);
    return h('div', { key: 'cardmodal', onClick: () => this.setState({ bsCardOpen: null }), style: { position: 'absolute', inset: 0, zIndex: 50, background: 'rgba(5,6,12,0.72)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '14px' } },
      h('div', { onClick: e => e.stopPropagation() }, this.bsCardEl(c, Math.min(L.w, 420), { back: !!s.bsCardFlip })),
      h('div', null, btn(s.bsCardFlip ? 'FRONT' : 'FLIP', () => this.setState({ bsCardFlip: !s.bsCardFlip })), btn('CLOSE', () => this.setState({ bsCardOpen: null }))));
  }
  bsCardRevealEl() {
    // NEW CARD! over the game after a pickup.
    const h = React.createElement, s = this.state, c = this.bsCardById(s.bsCardReveal), L = this.bsCardLook();
    if (!c) return null;
    return h('div', { onClick: () => this.bsCardRevealClose(), 'data-nozoom': '1', 'data-nosec': '1',
      style: { position: 'absolute', inset: 0, zIndex: 60, background: 'rgba(5,6,12,0.7)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '12px', cursor: 'pointer' } },
      h('div', { style: { fontFamily: L.titleFont, color: L.titleColor, fontSize: '22px', letterSpacing: '3px', textShadow: '0 0 12px ' + L.glowCol } }, 'NEW CARD!'),
      h('div', { style: { animation: 'bloomDlgPop 0.35s ease-out both' } }, this.bsCardEl(c, Math.min(L.w, 320))),
      h('div', { style: { color: L.textColor, opacity: 0.7, fontSize: '11px', letterSpacing: '1px' } }, this.bsCardsGotIds().size + ' / ' + this.bsCardsTotal() + ' collected \u00b7 any key or click to continue'));
  }
  bsCardBrushUI() {
    // Map -> Card brush: pick which card to place; SYNC from the sheets.
    const h = React.createElement, s = this.state, cards = this.bsCards();
    const sel = (this.bsCardById(s.bsCardBrush) || cards[0] || {}).id;
    const placed = this.bsCardsPlaced();
    return h('div', { style: { padding: '11px', border: '1px solid #4a2f5a', borderRadius: '4px', background: 'rgba(231,198,255,0.05)' } },
      h('div', { style: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: '#e7c6ff' } }, 'CARD'),
        h('button', { onClick: () => this.bsCardsSync(false), title: 'Copy the cards you saved in Actor \u2192 CHARACTER SHEETS & CARDS into this game',
          style: { padding: '4px 8px', border: '1px solid #59e391', borderRadius: '3px', background: 'rgba(89,227,145,0.08)', color: '#59e391', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21bb SYNC')),
      cards.length ? h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '6px', maxHeight: '260px', overflowY: 'auto' } },
        cards.map(c => h('button', { key: c.id, onClick: () => this.setState({ bsCardBrush: c.id }), title: c.name + (c.subtitle ? ' \u00b7 ' + c.subtitle : ''),
          style: { padding: '5px 3px', border: '1px solid ' + (c.id === sel ? '#e7c6ff' : '#2b3150'), borderRadius: '3px', background: c.id === sel ? 'rgba(231,198,255,0.14)' : '#141829', cursor: 'pointer', fontFamily: 'inherit', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px' } },
          this.bsCardGlyph(30, c.id),
          h('span', { style: { fontSize: '7px', color: c.id === sel ? '#f7f3ff' : '#8f93af', maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' } }, c.name),
          h('span', { style: { fontSize: '7px', color: '#5b6079' } }, placed.filter(p => p.cardId === c.id).length + ' placed'))))
        : h('div', { style: { fontSize: '9px', color: '#8f93af', lineHeight: 1.5 } }, 'No cards yet. Make one in Actor \u2192 CHARACTER SHEETS & CARDS, press Save, then \u21bb SYNC.'),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginTop: '8px' } },
        'Click the map to place the picked card. Walking over it collects it \u2014 STATS shows Cards ' + this.bsCardsTotal() + ' total, and the pause menu\u2019s CARDS panel shows the collection.'));
  }
  bsSheetLookUI() {
    // Inspector while the Character Sheets are open: text size + the card's look (also used in game).
    const h = React.createElement, L = this.bsCardLook(), own = this.state.cardLook || {};
    const set = (k, v) => this.bsCardLookSet(k, v);
    const lab = { fontSize: '9px', color: '#8f93af', letterSpacing: '1px', minWidth: '70px' };
    const head = (txt, color) => h('div', { key: 'h-' + txt, style: { fontSize: '12px', letterSpacing: '1px', color, margin: '14px 0 8px' } }, txt);
    const rev = k => h('button', { onClick: () => set(k, null), title: 'Back to default', disabled: own[k] == null,
      style: { padding: '2px 5px', border: '1px solid #2b3150', borderRadius: '3px', background: 'transparent', color: own[k] != null ? '#f8d66d' : '#2b3150', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba');
    const row = (label, ctl, k, tip) => h('div', { key: 'r-' + label, title: tip || '', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' } },
      h('span', { style: lab }, label), h('div', { style: { flex: 1, display: 'flex', alignItems: 'center', gap: '5px', minWidth: 0 } }, ctl), rev(k));
    const slider = (k, label, min, max, step, fmt, tip) => row(label, [
      h('input', { key: 'r', type: 'range', min, max, step, value: Number(L[k]) || 0, onChange: e => set(k, Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
      h('span', { key: 'v', style: { fontSize: '9px', color: '#e7c6ff', minWidth: '36px', textAlign: 'right' } }, fmt ? fmt(Number(L[k]) || 0) : String(L[k]))], k, tip);
    const colour = (k, label) => row(label, h('label', { style: { position: 'relative', width: '30px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: L[k], overflow: 'hidden', cursor: 'pointer' } },
      h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(L[k] || '') ? L[k] : '#000000', onChange: e => set(k, e.target.value), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })), k);
    const px = v => v + 'px';
    const fonts = this.HUD_FONTS.some(f => f.value === L.titleFont) ? this.HUD_FONTS : [{ value: L.titleFont, label: 'Current' }].concat(this.HUD_FONTS);
    return h('div', { style: { margin: '0 0 14px', padding: '10px', border: '1px solid #5b2a7d', borderRadius: '4px', background: 'rgba(216,92,255,0.05)' } },
      h('div', { style: { fontSize: '12px', letterSpacing: '1px', color: '#d85cff' } }, 'SHEETS & CARD LOOK'),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, margin: '4px 0 0' } }, 'Changes show in the sheets now, and on the cards in your game.'),
      head('SHEETS', '#78a9ff'),
      slider('textSize', 'TEXT SIZE', 12, 24, 1, px, 'Size of everything on the sheets screen \u2014 fields, labels, buttons'),
      head('CARD', '#e7c6ff'),
      slider('w', 'WIDTH', 200, 480, 4, px), slider('h', 'HEIGHT', 240, 640, 4, px), slider('radius', 'CORNERS', 0, 40, 1, px),
      colour('border', 'BORDER'), slider('borderW', 'BORDER W', 0, 10, 1, px), colour('frame', 'FRAME'), colour('bg', 'BACKGROUND'),
      slider('glow', 'GLOW', 0, 40, 1, px), colour('glowCol', 'GLOW COL'),
      head('TEXT', '#f8d66d'),
      row('TITLE FONT', h('select', { value: L.titleFont, onChange: e => set('titleFont', e.target.value), onKeyDown: e => e.stopPropagation(),
        style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
        fonts.map(f => h('option', { key: f.value, value: f.value, style: { background: '#151a30' } }, f.label))), 'titleFont'),
      colour('titleColor', 'TITLE'), slider('titleSize', 'TITLE SIZE', 10, 48, 1, px), colour('kindColor', 'KIND'), colour('textColor', 'TEXT'),
      head('ART', '#59e391'),
      slider('artH', 'ART HEIGHT', 40, 320, 4, px),
      row('PIXEL ART', [[1, 'ON'], [0, 'OFF']].map(o => h('button', { key: o[0], onClick: () => set('artPixel', o[0]),
        style: { padding: '4px 8px', border: '1px solid ' + (Number(L.artPixel) === o[0] ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: Number(L.artPixel) === o[0] ? 'rgba(216,92,255,0.16)' : '#20243b', color: '#f7f3ff', fontSize: '8px', cursor: 'pointer', fontFamily: 'inherit' } }, o[1])), 'artPixel', 'Sharp pixels for pixel art; OFF for painted art'),
      h('button', { onClick: () => { this.setState({ cardLook: null }); setTimeout(() => this.saveState(), 0); }, style: { marginTop: '8px', width: '100%', padding: '6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#ff6f91', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, 'RESET LOOK'));
  }
  bsBuildActorFrame(context) {"""

# Four checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Cards (2.10.34): placed cards count, collected cards are remembered, menu gains CARDS, look CSS.
      {
        const keep = { gc: this.state.gameCards, ents: this.state.entities, col: this._collected, md: this.state.menuDesign };
        this.state.gameCards = [{ id: 'c1', name: 'One' }, { id: 'c2', name: 'Two' }];
        this.state.entities = (keep.ents || []).concat([{ type: 'card', cx: 1, cy: 1, cardId: 'c1' }, { type: 'card', cx: 2, cy: 1, cardId: 'c2' }, { type: 'card', cx: 3, cy: 1, cardId: 'c2' }]);
        ok('cards: total counts different placed cards', this.bsCardsTotal() === 2, this.bsCardsTotal());
        this._collected = {}; this._collected[(this.state.roomIndex || 0) + ':2,1:card'] = true;
        ok('cards: a collected card is counted once', this.bsCardsGotIds().size === 1 && this.bsCardsGotIds().has('c2'), [...this.bsCardsGotIds()]);
        this.state.menuDesign = { panels: [{ id: 'map', on: true }, { id: 'menu', on: true }] };
        ok('cards: older menus gain a CARDS panel after MAP', this.bsMenuDesign().panels[1].id === 'cards', this.bsMenuDesign().panels.map(p => p.id));
        ok('cards: the look reaches the sheets CSS', /\.collectible\{/.test(this.bsCardLookCss()), this.bsCardLookCss().slice(0, 40));
        this.state.gameCards = keep.gc; this.state.entities = keep.ents; this._collected = keep.col; this.state.menuDesign = keep.md;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.34', color: '#e7c6ff', rows: [
          ['Collectible cards', 'Map \u2192 ENTITIES \u2192 Card places a card from your Character Sheets. Walk over it to collect it (NEW CARD! reveal); STATS shows Cards got / total; the pause menu\u2019s CARDS panel shows your collection \u2014 click a card to see it and flip it.'],
          ['Sheets & card look', 'The Character Sheets fill the viewport; Inspector \u2192 SHEETS & CARD LOOK sets the text size and the cards\u2019 look (size, colours, frame, glow, title font, art).']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 142 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # The potion line exists three times (start, enter room, respawn): add cards to all three.
    if app.count(POTION_LINE) != 3:
        raise ValueError("Expected the potion run-list line three times, found " + str(app.count(POTION_LINE)))
    app = app.replace(POTION_LINE, CARD_LINE)
    for old, new in PATCHES:
        patch(old, new)
    for old, new in MARKUP_PATCHES:
        patch(old, new)
    patch("  bsBuildActorFrame(context) {", HELPERS)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.33'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.33'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 141 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 142 bundle")
    args = parser.parse_args()

    # Read with utf-8-sig so a Windows BOM can't break the hooks; normalise CRLF line endings.
    bundle = args.engine.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    match = BUNDLE_TEMPLATE.search(bundle)
    if not match or 'const BLOOM_BUILD = "' + OLD_BUILD + '";' not in bundle:
        parser.error("Expected a bundled BloomStudio build " + OLD_BUILD + " HTML file.")

    # Decode the app document, patch it, re-encode the way the bundler does ("<" escaped).
    app = patch_app(json.loads(match[2]))
    template = json.dumps(app, ensure_ascii=True).replace("<", "\\u003c")
    output = bundle[:match.start(2)] + template + bundle[match.end(2):]

    # Outer bundle identity: page title, meta tags, and the scannable ENGINE/BUILD constants.
    output = replace_once(output, "<title>BloomStudio v" + OLD_ENGINE + " \u00b7 build " + OLD_BUILD + "</title>",
                          "<title>BloomStudio v" + NEW_ENGINE + " \u00b7 build " + NEW_BUILD + "</title>")
    output = replace_once(output, '<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
                          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    output = replace_once(output, '<meta name="bloomstudio-build" content="' + OLD_BUILD + '">',
                          '<meta name="bloomstudio-build" content="' + NEW_BUILD + '">')
    output = replace_once(output, 'const ENGINE = "' + OLD_ENGINE + '";', 'const ENGINE = "' + NEW_ENGINE + '";')
    output = replace_once(output, 'const BLOOM_BUILD = "' + OLD_BUILD + '";', 'const BLOOM_BUILD = "' + NEW_BUILD + '";')

    # Write the patched bundle (may be the same path as the input).
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8", newline="\n")
    print(args.output, len(output), "bytes")


if __name__ == "__main__":
    main()
