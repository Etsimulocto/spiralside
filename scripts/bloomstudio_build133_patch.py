"""Patch the spiralside.com BloomStudio bundle from build 132 to build 133: the Menu editor gets the
Dialogue editor's styling tools.

Tool 13 (Menu) already edits buttons, panels and a quick colour theme. This build adds a STYLE
section with element tabs, the same vocabulary as the Dialogue editor, every control with a revert:

  LAYOUT    place on screen (middle / top / bottom / left / right), panel width, gap, padding,
            nudge on screen, entrance (cut / rise / pop / fade / slam), show cursor / hint / headings
  PANEL     fill colour + opacity, border colour + width, corners, shadow glow + colour, opacity,
            a tiled sprite as the panel texture (+ tile scale)
  TITLE     the panel headings: font, colour, size, align, fade, spacing, glow, outline,
            panel behind, corners, nudge
  BUTTONS   font, colour, size, align, fade, spacing, height, glow, outline, fill, border, corners,
            and the SELECTED look (colour + text colour)
  TEXT      the map / equipment lines: font, colour, size, align, fade, glow, outline
  BACKDROP  colour + opacity, an image (project sprite or upload) with fit / dim / entrance / drift
  PICTURE   a character picture beside the menu (sprite or upload): width, side, align, fade,
            entrance + time, idle motion (bob / breathe / sway), facing flip
  SOUND     cursor-move and select sounds from the game's sound list, with a TEST button

Also:
  * Bug fix: the pause screen's stylesheet forced its font with !important, so build 132's FONT
    picker did nothing. The designed menu now really uses the chosen fonts and sizes.
  * The preview has a REPLAY button for the entrance animations, and shows the selected-button
    look on the button you're editing (or the first one).
  * Deleting a sprite shifts menu image references, like every other sprite reference.
  * Four new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build133_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.24", "2.10.25"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "132", "133"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Build 132's menu block runs from this marker up to togglePause(); build 133 replaces all of it.
BLOCK_START = "  // ---- Tool 13: Menu editor (build 132) ----"
BLOCK_END = "  togglePause() {"

MENU_METHODS = r"""  // ---- Tool 13: Menu editor (build 132, styling tools build 133) ----
  // Every action a menu button can run; 'arg' says what extra choice it needs.
  BS_MENU_ACTIONS = {
    resume: { label: 'RESUME', tip: 'Close the menu and keep playing' },
    dog: { label: 'SWITCH CHARACTER', tip: 'Swap between the hero and the dog' },
    fullscreen: { label: 'FULLSCREEN', tip: 'Toggle browser fullscreen' },
    restart: { label: 'RESTART ROOM', tip: 'Start this room over (asks to confirm)' },
    room: { label: 'GO TO ROOM', tip: 'Travel to a room', arg: 'room' },
    dialogue: { label: 'OPEN DIALOGUE', tip: 'Show a dialogue (a hint, a journal, lore\u2026)', arg: 'dialogue' },
    title: { label: 'QUIT TO TITLE', tip: 'Back to the title screen (asks to confirm)' },
    'hud-edit': { label: 'EDIT HUD', tip: 'Editor only: edit the HUD while playing' },
    quit: { label: 'BACK TO EDITOR', tip: 'Editor only: stop playing (asks to confirm)' }
  };
  // Build 132 saved the font as a short key; build 133 stores any HUD font value.
  BS_MENU_FONTS = { pixel: "'Silkscreen',monospace", mono: "'JetBrains Mono',monospace", serif: "Georgia,'Times New Roman',serif" };
  // Style elements (tabs in the inspector), in order.
  BS_MENU_ELS = [['box', 'LAYOUT'], ['panel', 'PANEL'], ['title', 'TITLE'], ['button', 'BUTTONS'], ['text', 'TEXT'], ['backdrop', 'BACKDROP'], ['picture', 'PICTURE'], ['sound', 'SOUND']];
  bsMenuDefault() {
    // The menu every project starts with (matches what play showed before this tool existed).
    return { v: 2, title: '', layout: 'row', font: 'pixel',
      colors: { accent: '#d85cff', panel: '#151a30', text: '#f7f3ff', border: '#2b3150', backdrop: '#090b17' },
      panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }],
      items: [
        { id: 'm1', label: 'RESUME', action: 'resume', on: true },
        { id: 'm2', label: 'SWITCH CHARACTER', action: 'dog', on: true },
        { id: 'm3', label: 'FULLSCREEN', action: 'fullscreen', on: true },
        { id: 'm4', label: 'EDIT HUD', action: 'hud-edit', on: true },
        { id: 'm5', label: 'BACK TO EDITOR', action: 'quit', on: true }
      ],
      style: {} };
  }
  bsMenuDesign() {
    // The project's design merged over the default (older saves and partial designs still work).
    const d = this.state.menuDesign, def = this.bsMenuDefault();
    if (!d || typeof d !== 'object') return def;
    return Object.assign({}, def, d, { colors: Object.assign({}, def.colors, d.colors || {}),
      panels: Array.isArray(d.panels) && d.panels.length ? d.panels : def.panels,
      items: Array.isArray(d.items) ? d.items : def.items,
      style: (d.style && typeof d.style === 'object') ? d.style : {} });
  }
  bsMenuFont(d) {
    // Theme font: a build 132 key or a full font-family value.
    const f = (d || this.bsMenuDesign()).font;
    return this.BS_MENU_FONTS[f] || f || this.BS_MENU_FONTS.pixel;
  }
  bsMenuDefaults(d) {
    // Every style value's default, derived from the quick theme (colours + font).
    const C = d.colors, F = this.bsMenuFont(d);
    return {
      box: { place: 'center', width: 280, gap: 10, pad: 12, ox: 0, oy: 0, enter: 'none', cursor: 1, hint: 0, heads: 1 },
      panel: { fillColor: C.panel, fillOpacity: 1, borderColor: C.border, borderWidth: 1, radius: 4, glow: 0, glowCol: C.accent, fade: 1, tile: null, tileScale: 2 },
      title: { font: F, color: C.accent, size: 13, align: 'left', opacity: 1, spacing: 1, strokeColor: '#101014', strokeWidth: 0, glowSize: 0, glowColor: '', fillColor: '#000000', fillOpacity: 0, radius: 3, ox: 0, oy: 0 },
      button: { font: F, color: C.text, size: 12, align: 'left', opacity: 1, spacing: 0, padY: 8, strokeColor: '#101014', strokeWidth: 0, glowSize: 0, glowColor: '',
        fillColor: '#000000', fillOpacity: 0.18, borderColor: C.border, borderWidth: 1, radius: 3, selColor: C.accent, selText: C.text },
      text: { font: F, color: C.text, size: 13, align: 'left', opacity: 0.8, spacing: 0, strokeColor: '#101014', strokeWidth: 0, glowSize: 0, glowColor: '' },
      backdrop: { color: C.backdrop, opacity: 0.82, imgS: null, imgU: null, fit: 'fill', dim: 0, enter: 'none', dur: 0.6, drift: 0 },
      picture: { imgS: null, imgU: null, width: 120, side: 'left', align: 'center', fade: 1, enter: 'none', dur: 0.35, idle: 'none', flip: 0 },
      sound: { move: 'none', select: 'none' }
    };
  }
  bsMenuVal(el, key, d) {
    // One resolved style value: the project's own setting, else the theme-derived default.
    d = d || this.bsMenuDesign();
    const own = (d.style || {})[el] || {};
    if (own[key] != null) return own[key];
    const def = this.bsMenuDefaults(d)[el] || {};
    return def[key] == null ? null : def[key];
  }
  bsMenuIsSet(el, key) { const st = (this.bsMenuDesign().style || {})[el] || {}; return st[key] != null; }
  bsMenuSet(el, key, val) {
    // Set (or with null, revert) one style value and save.
    this.bsMenuEdit(dd => {
      dd.style = Object.assign({}, dd.style || {});
      const e = Object.assign({}, dd.style[el] || {});
      if (val == null) delete e[key]; else e[key] = val;
      if (Object.keys(e).length) dd.style[el] = e; else delete dd.style[el];
    });
  }
  get PAUSE_MENU() {
    // Buttons the game shows, in order: { label, action } with 'room:2' / 'dialogue:id' style actions.
    const d = this.bsMenuDesign();
    const out = d.items.filter(i => i && i.on !== false && this.BS_MENU_ACTIONS[i.action]).map(i => ({
      label: String(i.label || this.BS_MENU_ACTIONS[i.action].label),
      action: i.action + ((i.action === 'room' || i.action === 'dialogue') ? ':' + (i.arg == null ? '' : i.arg) : '') }));
    return out.length ? out : [{ label: 'RESUME', action: 'resume' }];
  }
  bsMenuEdit(fn) {
    // Change the design through a function on a copy, then save.
    this.setState(s => {
      const cur = JSON.parse(JSON.stringify(s.menuDesign && typeof s.menuDesign === 'object' ? Object.assign(this.bsMenuDefault(), s.menuDesign) : this.bsMenuDefault()));
      const next = fn(cur) || cur;
      return { menuDesign: next };
    });
    setTimeout(() => this.saveState(), 0);
  }
  bsMenuSound(kind) {
    // Play the designed cursor-move / select sound (respects the game's sound setting).
    const t = this.bsMenuVal('sound', kind);
    if (t && t !== 'none' && this.SFX_P[t]) this.sfx(t);
  }
  bsMenuLabel(m) {
    // Live label: the switch button says where it goes; fullscreen says on/off.
    if (m.action === 'dog' && m.label === 'SWITCH CHARACTER') return this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO DOG';
    if (m.action === 'fullscreen' && m.label === 'FULLSCREEN') return document.fullscreenElement ? 'EXIT FULLSCREEN' : 'FULLSCREEN';
    return m.label;
  }
  bsMenuImg(el, d) {
    // An image slot's URL: an upload, else a project sprite (frame 0), else null.
    const u = this.bsMenuVal(el, 'imgU', d);
    if (u) return { url: u, pixel: false };
    const si = this.bsMenuVal(el, 'imgS', d);
    if (si == null || !this.state.sprites[si] || !this.spriteHasArt(si)) return null;
    return { url: this.spriteDataURL(si, 0), pixel: true };
  }
  bsMenuTextStyle(el, d) {
    // Shared text look for title / button / text elements (font, colour, glow, outline, fill, nudge).
    const V = k => this.bsMenuVal(el, k, d);
    const st = { fontFamily: V('font'), color: V('color'), fontSize: Math.max(6, Number(V('size')) || 12) + 'px', textAlign: V('align'),
      opacity: Math.max(0.05, Math.min(1, Number(V('opacity')))), letterSpacing: (Number(V('spacing')) || 0) + 'px', lineHeight: 1.4 };
    const g = Number(V('glowSize')) || 0;
    if (g > 0) st.textShadow = '0 0 ' + g + 'px ' + (V('glowColor') || V('color'));
    const sw = Number(V('strokeWidth')) || 0;
    if (sw > 0) { st.WebkitTextStroke = sw + 'px ' + V('strokeColor'); st.paintOrder = 'stroke fill'; }
    if (el === 'title') {
      const fo = Number(V('fillOpacity')) || 0;
      if (fo > 0) { st.background = this.bsMenuTint(V('fillColor'), fo); st.padding = '3px 6px'; }
      st.borderRadius = (Number(V('radius')) || 0) + 'px';
      const ox = Number(V('ox')) || 0, oy = Number(V('oy')) || 0;
      if (ox || oy) { st.position = 'relative'; st.left = ox + 'px'; st.top = oy + 'px'; }
    }
    return st;
  }
  bsPauseScreen(preview) {
    // The pause screen, drawn from the design. preview = editor tool (buttons select instead of run).
    const h = React.createElement, s = this.state, d = this.bsMenuDesign();
    const B = k => this.bsMenuVal('box', k, d), P = k => this.bsMenuVal('panel', k, d), BT = k => this.bsMenuVal('button', k, d), BD = k => this.bsMenuVal('backdrop', k, d), PI = k => this.bsMenuVal('picture', k, d);
    const turn = this._bsMenuTurn || 0, ab = turn % 2 ? 'B' : 'A';
    // Panel look (fill, border, corners, glow, texture).
    const panelStyle = { background: this.bsMenuTint(P('fillColor'), Number(P('fillOpacity'))), border: (Number(P('borderWidth')) || 0) + 'px solid ' + P('borderColor'),
      borderRadius: (Number(P('radius')) || 0) + 'px', padding: (Number(B('pad')) || 0) + 'px', boxSizing: 'border-box', minWidth: 0, opacity: Number(P('fade')) };
    if (Number(P('glow'))) panelStyle.boxShadow = '0 0 ' + Number(P('glow')) + 'px ' + P('glowCol');
    const tile = P('tile');
    if (tile != null && this.state.sprites[tile] && this.spriteHasArt(tile)) {
      const n = this.pxN(this.state.sprites[tile].pixels);
      panelStyle.backgroundImage = 'url("' + this.spriteDataURL(tile, 0) + '")';
      panelStyle.backgroundSize = (n * Math.max(1, Number(P('tileScale')) || 1)) + 'px';
      panelStyle.backgroundColor = this.bsMenuTint(P('fillColor'), Number(P('fillOpacity')));
      panelStyle.imageRendering = 'pixelated';
    }
    const titleSt = Object.assign({ margin: '0 0 10px' }, this.bsMenuTextStyle('title', d));
    const textSt = Object.assign({ margin: '8px 0 0' }, this.bsMenuTextStyle('text', d));
    const h2 = txt => B('heads') ? h('h2', { style: titleSt }, txt) : null;
    const p = txt => h('p', { style: textSt }, txt);
    // Buttons.
    const items = this.PAUSE_MENU;
    const designItems = d.items.filter(i => i && i.on !== false && this.BS_MENU_ACTIONS[i.action]);
    const selPrev = Math.max(0, designItems.findIndex(i => i.id === s.bsMenuSel));
    const btnBase = this.bsMenuTextStyle('button', d);
    const buttons = items.map((m, i) => {
      const sel = preview ? i === selPrev : i === (s.menuIndex || 0);
      const confirming = !preview && sel && this._confirmAct === m.action && performance.now() < (this._confirmAt || 0);
      const st = Object.assign({}, btnBase, { display: 'block', width: '100%', margin: '0 0 4px', padding: (Number(BT('padY')) || 0) + 'px 12px', boxSizing: 'border-box', cursor: 'pointer',
        borderRadius: (Number(BT('radius')) || 0) + 'px', background: this.bsMenuTint(BT('fillColor'), Number(BT('fillOpacity'))),
        border: (Number(BT('borderWidth')) || 0) + 'px solid ' + BT('borderColor') });
      if (sel) { st.background = this.bsMenuTint(BT('selColor'), 0.22); st.borderColor = BT('selColor'); st.color = BT('selText'); }
      return h('button', { key: 'b' + i, 'data-selected': String(!!sel), style: st,
        onClick: () => { if (preview) { if (designItems[i]) this.setState({ bsMenuSel: designItems[i].id }); return; } this.setState({ menuIndex: i }); this.bsMenuSound('select'); this.activateAction(m.action); } },
        (sel && B('cursor') ? '\u25b6 ' : '') + (confirming ? 'SURE? PRESS AGAIN \u26a0' : this.bsMenuLabel(m)));
    });
    const title = String(d.title || (s.project && s.project.game_name) || 'PAUSED').toUpperCase();
    const hint = B('hint') ? h('p', { style: Object.assign({}, textSt, { marginTop: '10px', fontSize: '0.8em' }) }, 'START \u00b7 ESC \u00b7 P TO RESUME') : null;
    const blocks = {
      map: () => h('section', { key: 'map', style: panelStyle }, h2('MAP'), this.bsMap(), p((s.rooms[s.roomIndex] || {}).name || '')),
      menu: () => h('section', { key: 'menu', style: panelStyle }, h2(title), buttons, hint),
      equip: () => h('section', { key: 'equip', style: panelStyle }, h2('EQUIPMENT'), p((this.WEAPONS[s.weaponId] || {}).name || 'No weapon'),
        p('Health ' + (preview ? (s.playerHp || 3) : (this.hp ?? 0)) + ' / ' + (preview ? (s.playerHp || 3) : (this._maxHp ?? 0))))
    };
    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id]);
    const cols = d.layout === 'stack' ? 1 : Math.max(1, shown.length);
    const w = Math.max(160, Math.min(560, Number(B('width')) || 280)), gap = Math.max(0, Number(B('gap')) || 0);
    const hudW = w * cols + gap * (cols - 1);
    const hudStyle = { width: '100%', flex: '1 1 auto', minWidth: 0, gridTemplateColumns: 'repeat(' + cols + ', minmax(0,1fr))', gap: gap + 'px', color: this.bsMenuVal('text', 'color', d) };
    const enter = this.DLG_ENTER && this.DLG_ENTER[B('enter')];
    if (enter) hudStyle.animation = enter;
    const hud = h('div', { key: 'hud' + turn, className: 'bs-hud bs-menu', 'aria-label': 'Pause menu', style: hudStyle }, shown.map(x => blocks[x.id]()));
    // Picture beside the menu.
    const pic = this.bsMenuImg('picture', d);
    const picW = pic ? Math.max(16, Math.min(320, Number(PI('width')) || 64)) : 0;
    let row = hud;
    if (pic) {
      const ps = this.dlgPortraitStyle(pic.url, pic.pixel, PI('width'), { fill: false, align: PI('align'), fade: Number(PI('fade')), enter: PI('enter'), dur: PI('dur'), idle: PI('idle'), flip: Number(PI('flip')), turn });
      const picEl = h('div', { key: 'pic' + turn, style: ps });
      row = h('div', { style: { display: 'flex', alignItems: 'center', gap: gap + 'px', flexDirection: PI('side') === 'right' ? 'row-reverse' : 'row', width: '100%' } }, picEl, hud);
    }
    // Placement on screen + nudge.
    const place = { center: 'center', top: 'start center', bottom: 'end center', left: 'center start', right: 'center end' }[B('place')] || 'center';
    const ox = Number(B('ox')) || 0, oy = Number(B('oy')) || 0;
    const wrap = h('div', { style: { position: 'relative', zIndex: 1, transform: (ox || oy) ? 'translate(' + ox + 'px,' + oy + 'px)' : 'none', width: 'min(100%, ' + (hudW + (pic ? picW + gap : 0)) + 'px)' } }, row);
    // Backdrop: colour, then an optional image with fit / dim / entrance / drift.
    const bdImg = this.bsMenuImg('backdrop', d);
    let bdEl = null;
    if (bdImg) {
      const dim = Math.max(0, Math.min(0.9, Number(BD('dim')) || 0)), anims = [];
      const inA = this.BD_IN && this.BD_IN[BD('enter')];
      if (inA) anims.push(inA + ab + ' ' + Math.max(0.1, Math.min(4, Number(BD('dur')) || 0.6)) + 's ease both');
      if (Number(BD('drift')) && BD('fit') === 'fill') anims.push('bloomBdDrift' + ab + ' 14s ease-out both');
      bdEl = h('div', { key: 'bd' + turn, style: { position: 'absolute', inset: 0, backgroundImage: 'url("' + bdImg.url + '")', backgroundSize: (this.BD_SIZE && this.BD_SIZE[BD('fit')]) || 'cover',
        backgroundPosition: 'center', backgroundRepeat: 'no-repeat', imageRendering: bdImg.pixel ? 'pixelated' : 'auto', pointerEvents: 'none',
        boxShadow: dim ? 'inset 0 0 0 9999px rgba(0,0,0,' + dim.toFixed(2) + ')' : 'none', animation: anims.length ? anims.join(',') : 'none' } });
    }
    return h('div', { className: 'bs-overlay', style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, wrap);
  }
  bsMenuTint(hex, a) {
    // '#rrggbb' + alpha -> rgba() (anything else passes through).
    const m = /^#([0-9a-f]{6})/i.exec(hex || '');
    if (!m) return hex;
    const v = parseInt(m[1], 16);
    return 'rgba(' + (v >> 16) + ',' + ((v >> 8) & 255) + ',' + (v & 255) + ',' + (a == null || isNaN(a) ? 1 : a) + ')';
  }
  bsMenuPreview() {
    // Viewport for Tool 13: the pause screen over the current room.
    if (this.state.activeTool !== 'Menu') return null;
    const h = React.createElement, s = this.state;
    const thumb = this.roomThumbURL ? this.roomThumbURL(s.roomIndex) : null;
    return h('div', { style: { width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '10px', padding: '16px', boxSizing: 'border-box' } },
      h('div', { style: { display: 'flex', alignItems: 'center', gap: '12px' } },
        h('span', { style: { fontSize: '9px', letterSpacing: '2px', color: '#9a6bd0' } }, 'PAUSE MENU \u00b7 LIVE PREVIEW'),
        h('button', { onClick: () => { this._bsMenuTurn = (this._bsMenuTurn || 0) + 1; this.forceUpdate(); }, title: 'Play the entrance animations again',
          style: { padding: '4px 10px', border: '1px solid #59e391', borderRadius: '3px', background: 'rgba(89,227,145,0.08)', color: '#59e391', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21bb REPLAY')),
      h('div', { style: { position: 'relative', width: 'min(100%, 900px)', height: 'min(100%, 560px)', minHeight: '360px', border: '1px solid #5b2a7d', borderRadius: '4px', overflow: 'hidden',
          background: thumb ? '#0e1120 url(' + thumb + ') center/cover no-repeat' : '#0e1120', imageRendering: 'pixelated' } }, this.bsPauseScreen(true)),
      h('div', { style: { fontSize: '8px', color: '#5b6079' } }, 'Click a button here to edit it on the right \u00b7 RUN, then Start / Esc / P to see it in play'));
  }
  bsMenuUpload(el) {
    // Upload an image into a slot (backdrop 640px, picture 192px), PNG first, JPEG if huge.
    const MAX = el === 'backdrop' ? 640 : 192;
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*';
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => {
        const img = new Image();
        img.onload = () => {
          const k = Math.min(1, MAX / Math.max(img.width, img.height));
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(img.width * k)); cv.height = Math.max(1, Math.round(img.height * k));
          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
          let url = cv.toDataURL('image/png');
          if (url.length > 500000) url = cv.toDataURL('image/jpeg', 0.85);
          this.bsMenuEdit(dd => { dd.style = Object.assign({}, dd.style || {}); dd.style[el] = Object.assign({}, dd.style[el] || {}, { imgU: url }); delete dd.style[el].imgS; });
          this.log('Menu ' + el + ' image set \u00b7 ' + cv.width + '\u00d7' + cv.height, '#78a9ff');
        };
        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');
        img.src = rd.result;
      };
      rd.readAsDataURL(f);
    };
    inp.click();
  }
  bsMenuStyleUI() {
    // STYLE section: element tabs with the Dialogue editor's controls, each with a revert.
    const h = React.createElement, s = this.state, d = this.bsMenuDesign();
    const el = s.bsMenuEl || 'box';
    const V = k => this.bsMenuVal(el, k, d), set = (k, v) => this.bsMenuSet(el, k, v);
    const lab = { fontSize: '9px', color: '#8f93af', letterSpacing: '1px', minWidth: '58px' };
    const rev = k => h('button', { onClick: () => set(k, null), title: 'Back to default', disabled: !this.bsMenuIsSet(el, k),
      style: { padding: '2px 5px', border: '1px solid #2b3150', borderRadius: '3px', background: 'transparent', color: this.bsMenuIsSet(el, k) ? '#f8d66d' : '#2b3150', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba');
    const row = (label, ctl, k, tip) => h('div', { key: label, title: tip || '', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' } },
      h('span', { style: lab }, label), h('div', { style: { flex: 1, display: 'flex', alignItems: 'center', gap: '5px', minWidth: 0 } }, ctl), k ? rev(k) : null);
    const colour = (k, label, tip) => row(label, h('label', { style: { position: 'relative', width: '30px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: V(k) || (k === 'glowColor' ? V('color') : '#000'), overflow: 'hidden', cursor: 'pointer' } },
      h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(V(k) || '') ? V(k) : (/^#[0-9a-f]{6}$/i.test(V('color') || '') ? V('color') : '#000000'), onChange: e => set(k, e.target.value), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })), k, tip);
    const slider = (k, label, min, max, step, fmt, tip) => row(label, [
      h('input', { key: 'r', type: 'range', min, max, step, value: Number(V(k)) || 0, onChange: e => set(k, Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
      h('span', { key: 'v', style: { fontSize: '9px', color: '#e7c6ff', minWidth: '34px', textAlign: 'right' } }, fmt ? fmt(Number(V(k)) || 0) : String(V(k)))], k, tip);
    const tabs = (k, label, opts, tip) => row(label, h('div', { style: { display: 'flex', gap: '3px', flexWrap: 'wrap' } }, opts.map(o => h('button', { key: o[0], onClick: () => set(k, o[0]),
      style: { padding: '4px 6px', border: '1px solid ' + (String(V(k)) === String(o[0]) ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: String(V(k)) === String(o[0]) ? 'rgba(216,92,255,0.16)' : '#20243b',
        color: String(V(k)) === String(o[0]) ? '#f7f3ff' : '#b6b0ca', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, o[1]))), k, tip);
    const toggle = (k, label, tip) => tabs(k, label, [[1, 'ON'], [0, 'OFF']], tip);
    const fontSel = k => row('FONT', h('select', { value: V(k), onChange: e => set(k, e.target.value), onKeyDown: e => e.stopPropagation(),
      style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
      (this.HUD_FONTS.some(f => f.value === V(k)) ? [] : [h('option', { key: 'cur', value: V(k) }, 'Current')]).concat(this.HUD_FONTS.map(f => h('option', { key: f.value, value: f.value, style: { background: '#151a30' } }, f.label)))), k);
    const nudge = (step, tip) => {
      const mv = (dx, dy) => e => { const n = e && e.shiftKey ? 1 : step; this.bsMenuEdit(dd => { dd.style = Object.assign({}, dd.style || {}); const o = Object.assign({}, dd.style[el] || {}); o.ox = (Number(o.ox) || 0) + dx * n; o.oy = (Number(o.oy) || 0) + dy * n; dd.style[el] = o; }); };
      const nb = (t, f) => h('button', { onClick: f, title: tip, style: { padding: '3px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#b6b0ca', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, t);
      return h('div', { key: 'nudge', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' } },
        h('span', { style: lab }, 'NUDGE'), nb('\u25c2', mv(-1, 0)), nb('\u25b4', mv(0, -1)), nb('\u25be', mv(0, 1)), nb('\u25b8', mv(1, 0)),
        h('span', { style: { fontSize: '9px', color: '#5b6079', flex: 1 } }, (Number(V('ox')) || 0) + ', ' + (Number(V('oy')) || 0)),
        h('button', { onClick: () => this.bsMenuEdit(dd => { if (dd.style && dd.style[el]) { delete dd.style[el].ox; delete dd.style[el].oy; } }), title: 'Back where the layout put it',
          style: { padding: '2px 5px', border: '1px solid #2b3150', borderRadius: '3px', background: 'transparent', color: (Number(V('ox')) || Number(V('oy'))) ? '#f8d66d' : '#2b3150', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba'));
    };
    const spriteOpts = [['', 'none']].concat((s.sprites || []).map((sp, i) => [String(i), sp]).filter(o => this.spriteHasArt(Number(o[0]))).map(o => [o[0], (o[1].name || ('sprite ' + o[0]))]));
    const imgSlot = (k, label) => row(label, [
      h('select', { key: 's', value: V(k) == null ? '' : String(V(k)), onChange: e => { const v = e.target.value === '' ? null : Number(e.target.value); this.bsMenuEdit(dd => { dd.style = Object.assign({}, dd.style || {}); const o = Object.assign({}, dd.style[el] || {}); if (v == null) delete o[k]; else o[k] = v; if (k === 'imgS') delete o.imgU; dd.style[el] = o; }); }, onKeyDown: e => e.stopPropagation(),
        style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
        spriteOpts.map(o => h('option', { key: o[0], value: o[0], style: { background: '#151a30' } }, o[1]))),
      k === 'imgS' ? h('button', { key: 'u', onClick: () => this.bsMenuUpload(el), title: 'Upload an image (adds to the project file)', style: { padding: '3px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#78a9ff', fontSize: '10px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u2b06') : null,
      h('button', { key: 'x', onClick: () => this.bsMenuEdit(dd => { if (dd.style && dd.style[el]) { delete dd.style[el][k]; if (k === 'imgS') delete dd.style[el].imgU; } }), title: 'Remove the image', style: { padding: '3px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#ff6f91', fontSize: '10px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u2715')], null,
      k === 'imgS' ? 'A project sprite is free \u00b7 an upload looks better and adds to the project file' : 'A sprite tiled across the panel');
    const enterTabs = [['none', 'CUT'], ['fade', 'FADE'], ['slide', 'SLIDE'], ['pop', 'POP'], ['drop', 'DROP']];
    const textCtl = () => [fontSel('font'), colour('color', 'COLOUR'), slider('size', 'SIZE', 6, 40, 1, v => v + 'px'),
      tabs('align', 'ALIGN', [['left', 'LEFT'], ['center', 'MID'], ['right', 'RIGHT']]), slider('opacity', 'FADE', 0.05, 1, 0.05, v => Math.round(v * 100) + '%'),
      slider('spacing', 'SPACING', 0, 8, 0.5, v => v + 'px', 'Letter spacing'),
      slider('glowSize', 'GLOW', 0, 30, 1, v => v + 'px'), colour('glowColor', 'GLOW COL', 'Starts as the text colour'),
      slider('strokeWidth', 'OUTLINE', 0, 4, 0.5, v => v + 'px'), colour('strokeColor', 'LINE COL')];
    let body;
    if (el === 'box') body = [
      tabs('place', 'PLACE', [['center', 'MIDDLE'], ['top', 'TOP'], ['bottom', 'BOTTOM'], ['left', 'LEFT'], ['right', 'RIGHT']], 'Where the menu sits on the screen'),
      slider('width', 'WIDTH', 160, 560, 10, v => v + 'px', 'Width of each panel'), slider('gap', 'GAP', 0, 40, 1, v => v + 'px', 'Space between panels'),
      slider('pad', 'PADDING', 0, 32, 1, v => v + 'px', 'Space inside each panel'), nudge(8, 'Move 8 pixels \u00b7 shift = 1 pixel'),
      tabs('enter', 'ENTER', [['none', 'CUT'], ['rise', 'RISE'], ['pop', 'POP'], ['fade', 'FADE'], ['slam', 'SLAM']], 'How the menu arrives when the game pauses'),
      toggle('cursor', 'CURSOR', 'The \u25b6 arrow on the selected button'), toggle('hint', 'HINT', 'A START \u00b7 ESC \u00b7 P TO RESUME line under the buttons'), toggle('heads', 'HEADINGS', 'The MAP / title / EQUIPMENT headings')];
    else if (el === 'panel') body = [colour('fillColor', 'FILL'), slider('fillOpacity', 'FILL FADE', 0, 1, 0.05, v => Math.round(v * 100) + '%'),
      colour('borderColor', 'BORDER'), slider('borderWidth', 'BORDER W', 0, 8, 1, v => v + 'px'), slider('radius', 'CORNERS', 0, 30, 1, v => v + 'px'),
      slider('glow', 'GLOW', 0, 40, 1, v => v + 'px', 'A soft glow around each panel'), colour('glowCol', 'GLOW COL'), slider('fade', 'OPACITY', 0.1, 1, 0.05, v => Math.round(v * 100) + '%'),
      imgSlot('tile', 'TEXTURE'), slider('tileScale', 'TILE SIZE', 1, 8, 1, v => v + '\u00d7')];
    else if (el === 'title') body = textCtl().concat([colour('fillColor', 'BEHIND'), slider('fillOpacity', 'BEHIND FADE', 0, 1, 0.05, v => Math.round(v * 100) + '%', 'A panel behind the heading'),
      slider('radius', 'CORNERS', 0, 20, 1, v => v + 'px'), nudge(4, 'Move 4 pixels \u00b7 shift = 1 pixel')]);
    else if (el === 'button') body = textCtl().concat([slider('padY', 'HEIGHT', 2, 24, 1, v => v + 'px', 'Space above and below the label'),
      colour('fillColor', 'FILL'), slider('fillOpacity', 'FILL FADE', 0, 1, 0.05, v => Math.round(v * 100) + '%'), colour('borderColor', 'BORDER'), slider('borderWidth', 'BORDER W', 0, 6, 1, v => v + 'px'),
      slider('radius', 'CORNERS', 0, 24, 1, v => v + 'px'), colour('selColor', 'SELECTED', 'Fill and border of the selected button'), colour('selText', 'SEL TEXT', 'Text colour of the selected button')]);
    else if (el === 'text') body = textCtl();
    else if (el === 'backdrop') body = [colour('color', 'COLOUR'), slider('opacity', 'OPACITY', 0, 1, 0.05, v => Math.round(v * 100) + '%', 'How much the game shows through'),
      imgSlot('imgS', 'IMAGE'), tabs('fit', 'FIT', [['fit', 'FIT'], ['fill', 'FILL'], ['stretch', 'STRETCH']]), slider('dim', 'DIM', 0, 0.9, 0.05, v => Math.round(v * 100) + '%', 'Darkens the picture so the menu stays readable'),
      tabs('enter', 'ENTER', [['none', 'CUT'], ['fade', 'FADE'], ['zoom', 'ZOOM'], ['pan', 'PAN']]), slider('dur', 'TIME', 0.1, 4, 0.1, v => v.toFixed(1) + 's'), toggle('drift', 'DRIFT', 'A slow camera creep (FILL only)')];
    else if (el === 'picture') body = [imgSlot('imgS', 'IMAGE'), slider('width', 'WIDTH', 32, 320, 4, v => v + 'px'), tabs('side', 'SIDE', [['left', 'LEFT'], ['right', 'RIGHT']]),
      tabs('align', 'ALIGN', [['top', 'TOP'], ['center', 'MID'], ['bottom', 'BOTTOM']]), slider('fade', 'FADE', 0.05, 1, 0.05, v => Math.round(v * 100) + '%', 'Turn it down for a ghost or a memory'),
      tabs('enter', 'ENTER', enterTabs), slider('dur', 'TIME', 0.1, 3, 0.05, v => v.toFixed(2) + 's'), tabs('idle', 'IDLE', [['none', 'STILL'], ['bob', 'BOB'], ['breathe', 'BREATHE'], ['sway', 'SWAY']]),
      toggle('flip', 'FLIP', 'Mirror the picture so it faces the menu')];
    else if (el === 'sound') {
      const sOpts = [['none', 'silent']].concat(Object.keys(this.SFX_P).map(k => [k, k]));
      const sRow = (k, label, tip) => row(label, [
        h('select', { key: 's', value: V(k), onChange: e => set(k, e.target.value), onKeyDown: e => e.stopPropagation(), style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
          sOpts.map(o => h('option', { key: o[0], value: o[0], style: { background: '#151a30' } }, o[1]))),
        h('button', { key: 't', onClick: () => { const t = V(k); if (t && t !== 'none') this.sfx(t, true); }, title: 'Hear it', style: { padding: '3px 7px', border: '1px solid #59e391', borderRadius: '3px', background: 'transparent', color: '#59e391', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, 'TEST')], k, tip);
      body = [sRow('move', 'MOVE', 'Plays when the cursor moves (keys / pad)'), sRow('select', 'SELECT', 'Plays when a button is pressed'),
        h('div', { key: 'n', style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5 } }, 'Sounds follow the game\u2019s sound setting. Shape them in Music \u2192 SFX designer.')];
    }
    return h('div', null,
      h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '3px', marginBottom: '10px' } }, this.BS_MENU_ELS.map(e => h('button', { key: e[0], onClick: () => this.setState({ bsMenuEl: e[0] }),
        style: { padding: '5px 7px', border: '1px solid ' + (el === e[0] ? '#78a9ff' : '#2b3150'), borderRadius: '3px', background: el === e[0] ? 'rgba(120,169,255,0.16)' : '#20243b',
          color: el === e[0] ? '#f7f3ff' : '#8f93af', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, e[1]))),
      body,
      h('button', { onClick: () => this.bsMenuEdit(dd => { if (dd.style) delete dd.style[el]; }), title: 'Every setting on this tab back to default',
        style: { marginTop: '4px', width: '100%', padding: '5px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } },
        'RESET ' + (this.BS_MENU_ELS.find(e => e[0] === el) || ['', ''])[1]));
  }
  bsMenuInspector() {
    // Inspector for Tool 13: title, buttons, panels, quick theme and the STYLE tabs.
    if (this.state.activeTool !== 'Menu') return null;
    const h = React.createElement, s = this.state, d = this.bsMenuDesign(), A = this.BS_MENU_ACTIONS;
    const head = (txt, color, tip) => h('div', { title: tip || '', style: { fontSize: '12px', letterSpacing: '1px', color: color, margin: '16px 0 8px', cursor: tip ? 'help' : 'default' } }, txt);
    const small = { fontSize: '8px', color: '#5b6079', lineHeight: 1.5 };
    const btn = (label, onClick, title, extra) => h('button', { onClick, title: title || '', style: Object.assign({ padding: '4px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' }, extra || {}) }, label);
    const sel = (value, opts, onChange, extra) => h('select', { value, onChange: e => onChange(e.target.value), onKeyDown: e => e.stopPropagation(),
      style: Object.assign({ minWidth: 0, padding: '4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' }, extra || {}) },
      opts.map(o => h('option', { key: o[0], value: o[0], style: { background: '#151a30' } }, o[1])));
    const txt = (value, placeholder, onChange, extra) => h('input', { value, placeholder, onChange: e => onChange(e.target.value), onKeyDown: e => e.stopPropagation(), onKeyUp: e => e.stopPropagation(),
      style: Object.assign({ minWidth: 0, padding: '5px 6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '10px', fontFamily: 'inherit', boxSizing: 'border-box' }, extra || {}) });
    const move = (list, i, dlt) => { const j = i + dlt; if (j < 0 || j >= list.length) return; const t = list[i]; list[i] = list[j]; list[j] = t; };
    const roomOpts = (s.rooms || []).map((r, i) => [String(i), r.name || ('room ' + (i + 1))]);
    const dlgOpts = (s.dialogues || []).map(x => [String(x.id), (x.speaker || 'dialogue') + ' \u00b7 ' + String((x.lines || [])[0] || '').slice(0, 18)]);
    // BUTTONS
    const rows = d.items.map((it, i) => {
      const a = A[it.action] || A.resume, on = it.on !== false, isSel = it.id === s.bsMenuSel;
      const argSel = a.arg === 'room' ? sel(String(it.arg == null ? '' : it.arg), [['', 'pick a room\u2026']].concat(roomOpts), v => this.bsMenuEdit(dd => { dd.items[i].arg = v === '' ? null : Number(v); }), { width: '100%', marginTop: '4px' })
        : a.arg === 'dialogue' ? sel(String(it.arg == null ? '' : it.arg), [['', 'pick a dialogue\u2026']].concat(dlgOpts), v => this.bsMenuEdit(dd => { dd.items[i].arg = v || null; }), { width: '100%', marginTop: '4px' }) : null;
      return h('div', { key: it.id, onClick: () => this.setState({ bsMenuSel: it.id }), title: a.tip,
          style: { padding: '5px', marginBottom: '4px', borderRadius: '3px', border: '1px solid ' + (isSel ? '#d85cff' : '#1b1f36'), background: '#12152a', opacity: on ? 1 : 0.55 } },
        h('div', { style: { display: 'flex', gap: '4px', alignItems: 'center' } },
          btn(on ? '\u25c9' : '\u2013', e => { e.stopPropagation(); this.bsMenuEdit(dd => { dd.items[i].on = !on; }); }, on ? 'Shown in the menu \u2014 click to hide' : 'Hidden \u2014 click to show', { width: '22px', padding: '4px 0', color: on ? '#59e391' : '#5b6079' }),
          txt(it.label || '', a.label, v => this.bsMenuEdit(dd => { dd.items[i].label = v.slice(0, 28); }), { flex: 1 }),
          btn('\u25b2', e => { e.stopPropagation(); this.bsMenuEdit(dd => move(dd.items, i, -1)); }, 'Move up', { padding: '4px 5px' }),
          btn('\u25bc', e => { e.stopPropagation(); this.bsMenuEdit(dd => move(dd.items, i, 1)); }, 'Move down', { padding: '4px 5px' }),
          btn('\u2715', e => { e.stopPropagation(); this.bsMenuEdit(dd => { dd.items.splice(i, 1); }); }, 'Remove button', { padding: '4px 5px', color: '#ff6f91' })),
        h('div', { style: { display: 'flex', gap: '4px', marginTop: '4px' } },
          sel(it.action, Object.keys(A).map(k => [k, A[k].label]), v => this.bsMenuEdit(dd => { const was = dd.items[i]; const oldDefault = (A[was.action] || {}).label; if (!was.label || was.label === oldDefault) was.label = A[v].label; was.action = v; was.arg = null; }), { flex: 1 })),
        argSel);
    });
    const addSel = sel('', [['', '+ ADD BUTTON\u2026']].concat(Object.keys(A).map(k => [k, A[k].label])), v => {
      if (!v) return;
      const id = 'm' + Date.now().toString(36);
      this.bsMenuEdit(dd => { dd.items.push({ id, label: A[v].label, action: v, on: true }); });
      this.setState({ bsMenuSel: id });
    }, { width: '100%', border: '1px dashed #59e391', color: '#59e391', background: 'rgba(89,227,145,0.06)', marginTop: '2px' });
    // PANELS
    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT' };
    const panelRows = d.panels.map((pn, i) => h('div', { key: pn.id, style: { display: 'flex', gap: '4px', alignItems: 'center', marginBottom: '4px' } },
      btn(pn.on !== false ? '\u25c9' : '\u2013', () => this.bsMenuEdit(dd => { dd.panels[i].on = dd.panels[i].on === false; }), 'Show / hide this panel', { width: '22px', padding: '4px 0', color: pn.on !== false ? '#59e391' : '#5b6079' }),
      h('div', { style: { flex: 1, fontSize: '9px', letterSpacing: '1px', color: pn.on !== false ? '#f7f3ff' : '#5b6079' } }, pNames[pn.id] || pn.id),
      btn('\u25b2', () => this.bsMenuEdit(dd => move(dd.panels, i, -1)), 'Move left / up', { padding: '4px 5px' }),
      btn('\u25bc', () => this.bsMenuEdit(dd => move(dd.panels, i, 1)), 'Move right / down', { padding: '4px 5px' })));
    // THEME (quick colours + font feed every STYLE default)
    const colour = (key, label) => h('label', { key, title: 'Pick the ' + label.toLowerCase() + ' colour', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '9px', color: '#b6b0ca', cursor: 'pointer' } },
      h('span', { style: { position: 'relative', width: '22px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: d.colors[key], overflow: 'hidden' } },
        h('input', { type: 'color', value: d.colors[key], onChange: e => { const v = e.target.value; this.bsMenuEdit(dd => { dd.colors = Object.assign({}, dd.colors, { [key]: v }); }); }, style: { position: 'absolute', inset: 0, opacity: 0, cursor: 'pointer', width: '100%', height: '100%' } })),
      label);
    const layoutBtn = (id, label) => btn(label, () => this.bsMenuEdit(dd => { dd.layout = id; }), '', Object.assign({ flex: 1, padding: '6px' }, d.layout === id ? { borderColor: '#d85cff', color: '#f7f3ff', background: 'rgba(216,92,255,0.14)' } : {}));
    const fontNow = this.bsMenuFont(d);
    return h('div', null,
      h('div', { style: Object.assign({ marginBottom: '4px' }, small) }, 'Design the pause menu players open with Start / Esc / P or the HUD button. Changes show in the preview and in play.'),
      head('TITLE', '#d85cff', 'Shown at the top of the menu panel. Blank = your game\u2019s name.'),
      txt(d.title || '', (s.project && s.project.game_name) || 'PAUSED', v => this.bsMenuEdit(dd => { dd.title = v.slice(0, 32); }), { width: '100%' }),
      head('BUTTONS', '#59e391', 'Top to bottom as they appear. \u25c9 shows or hides a button without deleting it.'),
      rows, addSel,
      h('div', { style: Object.assign({ marginTop: '6px' }, small) }, 'Players can always close the menu with Start / Esc / P, even without a RESUME button.'),
      head('PANELS', '#78a9ff', 'Which panels the menu shows, left to right (or top to bottom when stacked).'),
      panelRows,
      h('div', { style: { display: 'flex', gap: '4px', marginTop: '6px' } }, layoutBtn('row', 'SIDE BY SIDE'), layoutBtn('stack', 'STACKED')),
      head('THEME', '#f8d66d', 'Quick colours and font. Everything in STYLE starts from these until you change it there.'),
      h('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' } },
        colour('accent', 'Accent'), colour('panel', 'Panel'), colour('text', 'Text'), colour('border', 'Border'), colour('backdrop', 'Backdrop')),
      h('div', { style: { display: 'flex', gap: '6px', alignItems: 'center', marginTop: '10px' } },
        h('span', { style: { fontSize: '9px', color: '#b6b0ca' } }, 'FONT'),
        sel(fontNow, (this.HUD_FONTS.some(f => f.value === fontNow) ? [] : [[fontNow, 'Current']]).concat(this.HUD_FONTS.map(f => [f.value, f.label])), v => this.bsMenuEdit(dd => { dd.font = v; }), { flex: 1 })),
      head('STYLE', '#78a9ff', 'Fine control, like the Dialogue editor. \u21ba puts one setting back.'),
      this.bsMenuStyleUI(),
      h('div', { style: { display: 'flex', gap: '6px', marginTop: '14px' } },
        btn('RESET LOOK', () => this.bsMenuEdit(dd => { const def = this.bsMenuDefault(); dd.colors = def.colors; dd.font = def.font; dd.layout = def.layout; dd.style = {}; }), 'Theme, layout and every STYLE tab back to the built-in look', { flex: 1, padding: '6px' }),
        btn('RESET ALL', () => { if (window.confirm('Reset the whole pause menu to the built-in one?')) { this.setState({ menuDesign: null, bsMenuSel: null }); setTimeout(() => this.saveState(), 0); } }, 'Back to the built-in menu', { flex: 1, padding: '6px', color: '#ff6f91' })));
  }
"""

# Keep the menu's sprite references valid when a sprite is deleted (added to bsRemapPoses).
REMAP_OLD = """    } else if (s.boss) out.boss = Object.assign({}, s.boss, { sprite: m(s.boss.sprite), poses: mp(s.boss.poses), spriteShot: m(s.boss.spriteShot) });
    return out;
  }"""
REMAP_NEW = """    } else if (s.boss) out.boss = Object.assign({}, s.boss, { sprite: m(s.boss.sprite), poses: mp(s.boss.poses), spriteShot: m(s.boss.spriteShot) });
    // Menu editor images (build 133): panel texture, backdrop and picture sprites.
    if (s.menuDesign && s.menuDesign.style) {
      const md = JSON.parse(JSON.stringify(s.menuDesign));
      [['panel', 'tile'], ['backdrop', 'imgS'], ['picture', 'imgS']].forEach(p => {
        const e = md.style[p[0]];
        if (e && e[p[1]] != null) { const n = m(e[p[1]]); if (n == null) delete e[p[1]]; else e[p[1]] = n; }
      });
      out.menuDesign = md;
    }
    return out;
  }"""

# The pause screen's own stylesheet forced fonts with !important; the designed menu opts out.
CSS_PATCHES = [
    ("  .bs-hud, .bs-hud-button { font-family: 'Silkscreen', 'JetBrains Mono', monospace !important; }",
     "  .bs-hud:not(.bs-menu), .bs-hud-button { font-family: 'Silkscreen', 'JetBrains Mono', monospace !important; }"),
    ("  .bs-hud-button, .bs-hud button {\n    font: inherit !important;",
     "  .bs-hud-button, .bs-hud:not(.bs-menu) button {\n    font: inherit !important;"),
    ("  .bs-hud button { width: 100%; margin: 2px 0; box-sizing: border-box; text-align: left; }\n  .bs-hud button[data-selected=\"true\"]",
     "  .bs-hud:not(.bs-menu) button { width: 100%; margin: 2px 0; box-sizing: border-box; text-align: left; }\n  .bs-hud:not(.bs-menu) button[data-selected=\"true\"]"),
    ("    .bs-hud > :nth-child(2) { grid-column: 1 / -1; grid-row: 1; }",
     "    .bs-hud:not(.bs-menu) > :nth-child(2) { grid-column: 1 / -1; grid-row: 1; }"),
]

# Four checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Menu styling (2.10.25): theme feeds defaults; overrides win; build 132 font keys still work; sprite delete remaps.
      {
        const keep = this.state.menuDesign;
        this.state.menuDesign = { colors: { accent: '#123456' }, font: 'serif', style: { button: { size: 20 } } };
        ok('menu style: title colour defaults to the theme accent', this.bsMenuVal('title', 'color') === '#123456', this.bsMenuVal('title', 'color'));
        ok('menu style: an override wins', this.bsMenuVal('button', 'size') === 20 && this.bsMenuVal('text', 'size') === 13, [this.bsMenuVal('button', 'size'), this.bsMenuVal('text', 'size')]);
        ok('menu style: a build 132 font key resolves', /Georgia/.test(this.bsMenuVal('button', 'font')), this.bsMenuVal('button', 'font'));
        const rm = this.bsRemapPoses({ enemies: [], npcs: [], menuDesign: { style: { picture: { imgS: 5 }, panel: { tile: 2 } } } }, v => v === 2 ? -1 : (v > 2 ? v - 1 : v));
        ok('menu style: deleting a sprite shifts menu images', rm.menuDesign && rm.menuDesign.style.picture.imgS === 4 && rm.menuDesign.style.panel.tile == null, rm.menuDesign);
        this.state.menuDesign = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.25', color: '#78a9ff', rows: [
          ['Menu editor STYLE tabs', 'LAYOUT, PANEL, TITLE, BUTTONS, TEXT, BACKDROP, PICTURE and SOUND \u2014 the Dialogue editor\u2019s fonts, colours, glow, outline, corners, nudge, entrance and idle animations, images and sounds, for the pause menu. \u21ba puts any setting back.'],
          ['Menu fonts fixed', 'The pause menu now really uses the font you pick.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 133 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- Swap build 132's menu block for the styled one. ---
    if app.count(BLOCK_START) != 1:
        raise ValueError("Build 132 menu block not found")
    a = app.index(BLOCK_START)
    b = app.index(BLOCK_END, a)
    app = app[:a] + MENU_METHODS + app[b:]

    # --- Cursor-move sound while paused. ---
    patch("  moveMenu(d) {\n    const n = this.PAUSE_MENU.length;",
          "  moveMenu(d) {\n    const n = this.PAUSE_MENU.length;\n    if (this.state.paused) this.bsMenuSound('move');")
    # --- Select sound for keyboard / pad presses. ---
    patch("    const item = this.PAUSE_MENU[this.state.menuIndex || 0];\n    if (item) this.activateAction(item.action);",
          "    const item = this.PAUSE_MENU[this.state.menuIndex || 0];\n    if (item) { this.bsMenuSound('select'); this.activateAction(item.action); }")
    # --- Sprite delete remaps menu images. ---
    patch(REMAP_OLD, REMAP_NEW)
    # --- Stylesheet stops forcing fonts on the designed menu. ---
    for old, new in CSS_PATCHES:
        patch(old, new)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.24'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.24'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 132 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 133 bundle")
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
