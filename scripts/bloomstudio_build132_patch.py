"""Patch the spiralside.com BloomStudio bundle from build 131 to build 132: Tool 13, the Menu editor.

Design the in-game pause menu (Start / Esc / P / the HUD button) the way Dialogue and Scenes have
their own editors:

  * Tools rail -> 13 Menu. The viewport shows a live preview of the pause screen; the inspector edits it.
  * BUTTONS: add, remove, reorder, rename and switch off menu buttons. Actions: Resume, Switch
    character (hero / dog), Fullscreen, Restart room, Go to room..., Open dialogue..., Quit to title,
    Edit HUD, Back to editor.
  * PANELS: show / hide and reorder the Map, Menu and Equipment panels; side-by-side or stacked.
  * LOOK: title text, accent, panel, text, border and backdrop colours, and the font.
  * Saved with the project (menuDesign). The game draws its pause screen from the same design, and
    gamepad / keyboard menu navigation follows the buttons you keep.
  * Three new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build132_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.23", "2.10.24"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "131", "132"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The fixed pause list becomes a getter over the saved design.
OLD_PAUSE = ("  PAUSE_MENU = [{ label: 'RESUME', action: 'resume' }, { label: 'SWITCH CHARACTER', action: 'dog' }, "
             "{ label: 'FULLSCREEN', action: 'fullscreen' }, { label: 'EDIT HUD', action: 'hud-edit' }, { label: 'BACK TO EDITOR', action: 'quit' }];")

MENU_METHODS = r"""
  // ---- Tool 13: Menu editor (build 132) ----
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
  BS_MENU_FONTS = { pixel: "'Silkscreen','JetBrains Mono',monospace", mono: "'JetBrains Mono',monospace", serif: "Georgia,'Times New Roman',serif" };
  bsMenuDefault() {
    // The menu every project starts with (matches what play showed before this tool existed).
    return { v: 1, title: '', layout: 'row', font: 'pixel',
      colors: { accent: '#d85cff', panel: '#151a30', text: '#f7f3ff', border: '#2b3150', backdrop: '#090b17' },
      panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }],
      items: [
        { id: 'm1', label: 'RESUME', action: 'resume', on: true },
        { id: 'm2', label: 'SWITCH CHARACTER', action: 'dog', on: true },
        { id: 'm3', label: 'FULLSCREEN', action: 'fullscreen', on: true },
        { id: 'm4', label: 'EDIT HUD', action: 'hud-edit', on: true },
        { id: 'm5', label: 'BACK TO EDITOR', action: 'quit', on: true }
      ] };
  }
  bsMenuDesign() {
    // The project's design merged over the default (older saves and partial designs still work).
    const d = this.state.menuDesign, def = this.bsMenuDefault();
    if (!d || typeof d !== 'object') return def;
    return Object.assign({}, def, d, { colors: Object.assign({}, def.colors, d.colors || {}),
      panels: Array.isArray(d.panels) && d.panels.length ? d.panels : def.panels,
      items: Array.isArray(d.items) ? d.items : def.items });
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
  bsMenuLabel(m) {
    // Live label: the switch button says where it goes; fullscreen says on/off.
    if (m.action === 'dog' && m.label === 'SWITCH CHARACTER') return this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO DOG';
    if (m.action === 'fullscreen' && m.label === 'FULLSCREEN') return document.fullscreenElement ? 'EXIT FULLSCREEN' : 'FULLSCREEN';
    return m.label;
  }
  bsPauseScreen(preview) {
    // The pause screen, drawn from the design. preview = editor tool (buttons select instead of run).
    const h = React.createElement, s = this.state, d = this.bsMenuDesign(), C = d.colors;
    const font = this.BS_MENU_FONTS[d.font] || this.BS_MENU_FONTS.pixel;
    const panelStyle = { background: C.panel, border: '1px solid ' + C.border, borderRadius: '4px', padding: '12px', color: C.text, boxSizing: 'border-box', minWidth: 0 };
    const h2 = txt => h('h2', { style: { margin: '0 0 10px', fontSize: '13px', letterSpacing: '1px', color: C.accent, fontFamily: font } }, txt);
    const p = txt => h('p', { style: { margin: '8px 0 0', color: C.text, opacity: 0.8, lineHeight: 1.5 } }, txt);
    const items = this.PAUSE_MENU, selI = preview ? -1 : (s.menuIndex || 0);
    const designItems = d.items.filter(i => i && i.on !== false && this.BS_MENU_ACTIONS[i.action]);
    const buttons = items.map((m, i) => {
      const sel = preview ? (designItems[i] && designItems[i].id === s.bsMenuSel) : i === selI;
      const confirming = !preview && sel && this._confirmAct === m.action && performance.now() < (this._confirmAt || 0);
      return h('button', { key: 'b' + i, 'data-selected': String(!!sel),
        onClick: () => { if (preview) { if (designItems[i]) this.setState({ bsMenuSel: designItems[i].id }); return; } this.setState({ menuIndex: i }); this.activateAction(m.action); },
        style: { display: 'block', width: '100%', margin: '2px 0', padding: '8px 12px', boxSizing: 'border-box', textAlign: 'left', cursor: 'pointer', borderRadius: '3px', fontFamily: font, fontSize: '12px', lineHeight: 1.4,
          color: C.text, background: sel ? this.bsMenuTint(C.accent, 0.18) : 'rgba(0,0,0,0.18)', border: '1px solid ' + (sel ? C.accent : C.border) } },
        (sel && !preview ? '\u25b6 ' : '') + (confirming ? 'SURE? PRESS AGAIN \u26a0' : this.bsMenuLabel(m)));
    });
    const title = String(d.title || (s.project && s.project.game_name) || 'PAUSED').toUpperCase();
    const blocks = {
      map: () => h('section', { key: 'map', style: panelStyle }, h2('MAP'), this.bsMap(), p((s.rooms[s.roomIndex] || {}).name || '')),
      menu: () => h('section', { key: 'menu', style: panelStyle }, h2(title), buttons),
      equip: () => h('section', { key: 'equip', style: panelStyle }, h2('EQUIPMENT'), p((this.WEAPONS[s.weaponId] || {}).name || 'No weapon'),
        p('Health ' + (preview ? (s.playerHp || 3) : (this.hp ?? 0)) + ' / ' + (preview ? (s.playerHp || 3) : (this._maxHp ?? 0))))
    };
    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id]);
    const cols = d.layout === 'stack' ? 1 : Math.max(1, shown.length);
    return h('div', { className: 'bs-overlay', style: { background: this.bsMenuTint(C.backdrop, 0.82), fontFamily: font } },
      h('div', { className: 'bs-hud', 'aria-label': 'Pause menu', style: { width: 'min(100%, ' + (d.layout === 'stack' ? 360 : 280 * cols) + 'px)', gridTemplateColumns: 'repeat(' + cols + ', minmax(0,1fr))', fontFamily: font, color: C.text } },
        shown.map(x => blocks[x.id]())));
  }
  bsMenuTint(hex, a) {
    // '#rrggbb' + alpha -> rgba() (anything else passes through).
    const m = /^#([0-9a-f]{6})/i.exec(hex || '');
    if (!m) return hex;
    const v = parseInt(m[1], 16);
    return 'rgba(' + (v >> 16) + ',' + ((v >> 8) & 255) + ',' + (v & 255) + ',' + a + ')';
  }
  bsMenuPreview() {
    // Viewport for Tool 13: the pause screen over the current room.
    if (this.state.activeTool !== 'Menu') return null;
    const h = React.createElement, s = this.state;
    const thumb = this.roomThumbURL ? this.roomThumbURL(s.roomIndex) : null;
    return h('div', { style: { width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '10px', padding: '16px', boxSizing: 'border-box' } },
      h('div', { style: { fontSize: '9px', letterSpacing: '2px', color: '#9a6bd0' } }, 'PAUSE MENU \u00b7 LIVE PREVIEW'),
      h('div', { style: { position: 'relative', width: 'min(100%, 900px)', height: 'min(100%, 560px)', minHeight: '360px', border: '1px solid #5b2a7d', borderRadius: '4px', overflow: 'hidden',
          background: thumb ? '#0e1120 url(' + thumb + ') center/cover no-repeat' : '#0e1120', imageRendering: 'pixelated' } }, this.bsPauseScreen(true)),
      h('div', { style: { fontSize: '8px', color: '#5b6079' } }, 'Click a button here to edit it on the right \u00b7 RUN, then Start / Esc / P to see it in play'));
  }
  bsMenuInspector() {
    // Inspector for Tool 13: buttons, panels, layout and look.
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
    // LOOK
    const colour = (key, label) => h('label', { key, title: 'Pick the ' + label.toLowerCase() + ' colour', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '9px', color: '#b6b0ca', cursor: 'pointer' } },
      h('span', { style: { position: 'relative', width: '22px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: d.colors[key], overflow: 'hidden' } },
        h('input', { type: 'color', value: d.colors[key], onChange: e => { const v = e.target.value; this.bsMenuEdit(dd => { dd.colors = Object.assign({}, dd.colors, { [key]: v }); }); }, style: { position: 'absolute', inset: 0, opacity: 0, cursor: 'pointer', width: '100%', height: '100%' } })),
      label);
    const layoutBtn = (id, label) => btn(label, () => this.bsMenuEdit(dd => { dd.layout = id; }), '', Object.assign({ flex: 1, padding: '6px' }, d.layout === id ? { borderColor: '#d85cff', color: '#f7f3ff', background: 'rgba(216,92,255,0.14)' } : {}));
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
      head('LOOK', '#f8d66d'),
      h('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' } },
        colour('accent', 'Accent'), colour('panel', 'Panel'), colour('text', 'Text'), colour('border', 'Border'), colour('backdrop', 'Backdrop')),
      h('div', { style: { display: 'flex', gap: '6px', alignItems: 'center', marginTop: '10px' } },
        h('span', { style: { fontSize: '9px', color: '#b6b0ca' } }, 'FONT'),
        sel(d.font, [['pixel', 'Pixel'], ['mono', 'Mono'], ['serif', 'Storybook']], v => this.bsMenuEdit(dd => { dd.font = v; }), { flex: 1 })),
      h('div', { style: { display: 'flex', gap: '6px', marginTop: '14px' } },
        btn('RESET LOOK', () => this.bsMenuEdit(dd => { const def = this.bsMenuDefault(); dd.colors = def.colors; dd.font = def.font; dd.layout = def.layout; }), 'Back to the built-in colours, font and layout', { flex: 1, padding: '6px' }),
        btn('RESET ALL', () => { if (window.confirm('Reset the whole pause menu to the built-in one?')) { this.setState({ menuDesign: null, bsMenuSel: null }); setTimeout(() => this.saveState(), 0); } }, 'Back to the built-in menu', { flex: 1, padding: '6px', color: '#ff6f91' })));
  }
"""

# The game's pause overlay is drawn by bsPauseScreen.
OLD_OVERLAY = """<div class="bs-overlay">
  <div class="bs-hud" aria-label="Expanded HUD">
    <section class="bs-panel"><h2>MAP</h2>{{ bsMap }}<p>{{ bsRoom }}</p></section>
    <section class="bs-panel">
      <h2>{{ bsGameName }}</h2>
      <sc-for list="{{ menuItems }}" as="mi" hint-placeholder-count="3">
        <button onclick="{{ mi.onClick }}" data-selected="{{ mi.selected }}">{{ mi.label }}</button>
      </sc-for>
    </section>
    <section class="bs-panel"><h2>EQUIPMENT</h2><p>{{ bsWeapon }}</p><p>{{ bsHealth }}</p></section>
  </div>
</div>"""

# Three checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Menu editor (2.10.24): the design drives the pause list; hidden buttons drop out; args ride on the action.
      {
        const keep = this.state.menuDesign;
        ok('menu: the default menu matches the old one', this.PAUSE_MENU.map(m => m.action).join(',') === 'resume,dog,fullscreen,hud-edit,quit', this.PAUSE_MENU.map(m => m.action));
        this.state.menuDesign = { items: [{ id: 'a', label: 'GO', action: 'resume' }, { id: 'b', label: 'X', action: 'quit', on: false }, { id: 'c', label: 'CAVE', action: 'room', arg: 1 }] };
        ok('menu: hidden buttons are left out', this.PAUSE_MENU.length === 2 && this.PAUSE_MENU[0].label === 'GO', this.PAUSE_MENU);
        ok('menu: a GO TO ROOM button carries its room', this.PAUSE_MENU[1].action === 'room:1', this.PAUSE_MENU[1]);
        this.state.menuDesign = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.24', color: '#d85cff', rows: [
          ['Menu editor (tool 13)', 'Design the pause menu with a live preview: add, remove, hide, rename and reorder buttons; show, hide and arrange the Map, Menu and Equipment panels; pick colours, font and title.'],
          ['New menu actions', 'GO TO ROOM, OPEN DIALOGUE, RESTART ROOM and QUIT TO TITLE join Resume, Switch character, Fullscreen, Edit HUD and Back to editor.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 132 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- The pause list now comes from the design; methods go with it. ---
    patch(OLD_PAUSE, MENU_METHODS)
    # --- New actions with a target: go to a room, open a dialogue. ---
    patch("    if (action === 'dog') { this.bsToggleDog(); if (this.state.paused) this.togglePause(); return; }",
          "    if (typeof action === 'string' && action.indexOf('room:') === 0) {\n"
          "      const ri = Number(action.slice(5));\n"
          "      if (this.state.paused) this.togglePause();\n"
          "      if (action.length > 5 && this.state.rooms[ri] && ri !== this.state.roomIndex) this.enterRoom(ri);\n"
          "      return;\n"
          "    }\n"
          "    if (typeof action === 'string' && action.indexOf('dialogue:') === 0) {\n"
          "      if (this.state.paused) this.togglePause();\n"
          "      if (action.length > 9) this.openDialogue({ dialogue: action.slice(9) });\n"
          "      return;\n"
          "    }\n"
          "    if (action === 'dog') { this.bsToggleDog(); if (this.state.paused) this.togglePause(); return; }")

    # --- The game's pause overlay is drawn from the design. ---
    patch(OLD_OVERLAY, "{{ bsPauseScreen }}")
    patch("      bsGameName:", "      bsPauseScreen: s.paused ? this.bsPauseScreen(false) : null,\n      bsGameName:")

    # --- Tool 13 in the rail, its viewport and inspector. ---
    patch("TOOLS = ['Project','Sprite','Tiles','Map','Actor','Dialogue','Logic','Music','Run','Settings','Assets','Export'];",
          "TOOLS = ['Project','Sprite','Tiles','Map','Actor','Dialogue','Logic','Music','Run','Settings','Assets','Export','Menu'];")
    patch("    Export:'Build & export helper'\n  };", "    Export:'Build & export helper',\n    Menu:'In-game pause menu designer'\n  };")
    patch("    Export:[['Target','Pi \u00b7 Linux \u00b7 Win'],['Format','readable'],['Status','ready']],",
          "    Export:[['Target','Pi \u00b7 Linux \u00b7 Win'],['Format','readable'],['Status','ready']],\n    Menu:[['Opens with','Start \u00b7 Esc \u00b7 P'],['Saved','with the project']],")
    patch("    else if (t === 'Assets') mode = 'assets';", "    else if (t === 'Assets') mode = 'assets';\n    else if (t === 'Menu') mode = 'menu';")
    patch("        Export: 'Ships as readable source \u2014 tweak it after export.'\n      })[t]",
          "        Export: 'Ships as readable source \u2014 tweak it after export.',\n        Menu: 'Design the pause menu \u00b7 RUN, then Start / Esc / P to try it.'\n      })[t]")
    patch("showAssets: mode === 'assets',",
          "showAssets: mode === 'assets',\n      showMenuTool: mode === 'menu',\n      bsMenuPreview: this.bsMenuPreview(),\n      bsMenuInspector: this.bsMenuInspector(),")
    patch('        <sc-if value="{{ showAssets }}" hint-placeholder-val="{{ true }}">\n          <div style="width:100%;max-height:100%;overflow-y:auto;overflow-x:hidden;padding:4px 16px 20px">',
          '        <sc-if value="{{ showMenuTool }}" hint-placeholder-val="{{ false }}">\n          {{ bsMenuPreview }}\n        </sc-if>\n'
          '        <sc-if value="{{ showAssets }}" hint-placeholder-val="{{ true }}">\n          <div style="width:100%;max-height:100%;overflow-y:auto;overflow-x:hidden;padding:4px 16px 20px">')
    patch('        <sc-if value="{{ showProps }}" hint-placeholder-val="{{ true }}">\n          <div>\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:9px">PROPERTIES</div>',
          '        <sc-if value="{{ showMenuTool }}" hint-placeholder-val="{{ false }}">\n          <div>{{ bsMenuInspector }}</div>\n        </sc-if>\n'
          '        <sc-if value="{{ showProps }}" hint-placeholder-val="{{ true }}">\n          <div>\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:9px">PROPERTIES</div>')

    # --- Saving: menuDesign is a project key, exported and imported. ---
    patch("'heroPoses','petPoses','bsRecipes','tileBase',", "'heroPoses','petPoses','bsRecipes','tileBase','menuDesign',")
    patch("      tileBase: this.state.tileBase || null,", "      tileBase: this.state.tileBase || null,\n      menuDesign: this.state.menuDesign || null,")
    patch("            if (Array.isArray(d.tileBase)) next.tileBase = d.tileBase.slice(0, 11);",
          "            if (Array.isArray(d.tileBase)) next.tileBase = d.tileBase.slice(0, 11);\n"
          "            if (d.menuDesign && typeof d.menuDesign === 'object') next.menuDesign = d.menuDesign;")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.23'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.23'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 131 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 132 bundle")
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
