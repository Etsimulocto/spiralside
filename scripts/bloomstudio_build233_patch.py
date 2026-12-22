"""Patch the spiralside.com BloomStudio bundle from build 232 to build 233: tool 14 HUD + free HUD placement.

  * New tool 14 . HUD: the play stage shows the current room with the HUD on it, not running, with
    sample values (hearts, coins, timer, boss bar...) and EVERY badge visible, so you can arrange the
    HUD without playing. The inspector is the usual HUD . BADGES panel (edit, style, add, delete),
    plus SNAP (off / 4 / 8 / 16 px) and PREVIEW (window / fullscreen).
  * Drag any badge anywhere (also in EDIT HUD while playing). A dragged badge stores its spot as a
    fraction of the game screen plus the corner it hangs from (pos {x, y, ax, ay}), so it lands in the
    same place in the window, in fullscreen and on any screen size. Guides catch the screen's edges
    and centre (hold Alt to ignore them). Badges nobody has dragged still flow in their zones.
  * Nudge arrows and keyboard arrows move 1 px (Shift = 8 px) and convert an old 28 px "badge-height"
    nudge into a free spot exactly where it shows in the window. The revert arrow puts a badge back
    in its zone. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build233_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.15.1", "2.16.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "232", "233"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Tool 14: HUD + free HUD placement (build 233) ----
  bsHudSample(name) {
    // Sample readouts for the HUD tool (not running), so every badge shows something.
    const S = { hp: 3, hearts: 3, hpMax: Math.max(3, Number(this.state.playerHp) || 3), coins: 12, coinsTotal: 30, coins_total: 30, coins_left: 18,
      keys: 2, ammo: 24, missiles: 5, bombs: 3, kills: 7, slimes_left: 4, seconds: 83, boss_hp: 60, boss_alive: 1 };
    if (Object.prototype.hasOwnProperty.call(S, name)) return S[name];
    if (name === 'mana') return this.bsManaMax ? this.bsManaMax() : 50;
    if (String(name).indexOf('timer.') === 0) return 45;
    if (/max/i.test(String(name))) return 100;
    return undefined;
  }
  bsHudFreeHost() {
    // The layer free-placed badges live in: laid over the board (the level art) inside the stage.
    // The stage is found from the zones themselves: their refs attach before the stage's own ref,
    // so this._playStage can still be unset (or the old stage) the first time the HUD is built.
    const z = Object.values(this._hudZoneEls || {}).find(e => e && e.isConnected);
    const st = (z && z.closest('[data-bs-stage]')) || this._playStage; if (!st) return null;
    if (!this._hudFreeEl || !st.contains(this._hudFreeEl)) {
      const el = document.createElement('div');
      el.setAttribute('data-hud-free', '1');
      el.style.cssText = 'position:absolute;left:0;top:0;width:0;height:0;pointer-events:none;z-index:216';
      st.appendChild(el); this._hudFreeEl = el;
    }
    return this._hudFreeEl;
  }
  bsPlaceFreeHud() {
    // Keep the free layer exactly over the board (window, fullscreen, any size).
    const fh = this._hudFreeEl, st = fh && fh.parentElement;
    if (!st || !fh.isConnected) return;
    const art = st.querySelector('[data-art]'), bd = art && (art.firstElementChild || art), br = bd && bd.getBoundingClientRect();
    if (!br || !br.width) return;
    const sr = st.getBoundingClientRect();
    const L = (br.left - sr.left - st.clientLeft) + 'px', T = (br.top - sr.top - st.clientTop) + 'px';
    if (fh.style.left !== L) fh.style.left = L;
    if (fh.style.top !== T) fh.style.top = T;
    if (fh.style.width !== br.width + 'px') fh.style.width = br.width + 'px';
    if (fh.style.height !== br.height + 'px') fh.style.height = br.height + 'px';
  }
  bsHudFreeStyle(el, p) {
    el.style.position = 'absolute';
    el.style.left = (p.x * 100) + '%'; el.style.top = (p.y * 100) + '%';
    el.style.transform = 'translate(' + (-p.ax * 100) + '%,' + (-p.ay * 100) + '%)';
    el.style.whiteSpace = 'nowrap'; el.style.margin = '0';
  }
  bsHudPosFromRect(left, top, w, h, br, free, snapPx, gpx) {
    // Pure: a badge rect (screen px) -> { x, y, ax, ay } as fractions of the board, plus guide hits.
    const fx = (left + w / 2 - br.left) / br.width, fy = (top + h / 2 - br.top) / br.height;
    const ax = fx < 1 / 3 ? 0 : fx > 2 / 3 ? 1 : 0.5, ay = fy < 1 / 3 ? 0 : fy > 2 / 3 ? 1 : 0.5;
    let px = left + ax * w, py = top + ay * h, gx = null, gy = null;
    const R = br.left + br.width, B = br.top + br.height;
    if (!free) {
      [br.left, br.left + br.width / 2, R].forEach(g => { if (gx == null && Math.abs(px - g) < 6) { px = g; gx = g; } });
      [br.top, br.top + br.height / 2, B].forEach(g => { if (gy == null && Math.abs(py - g) < 6) { py = g; gy = g; } });
    }
    if (snapPx && gpx) {
      const u = snapPx * gpx;
      if (gx == null) { const ref = ax === 0 ? br.left : ax === 1 ? R : br.left + br.width / 2; px = ref + Math.round((px - ref) / u) * u; }
      if (gy == null) { const ref = ay === 0 ? br.top : ay === 1 ? B : br.top + br.height / 2; py = ref + Math.round((py - ref) / u) * u; }
    }
    const cl = v => Math.max(-0.6, Math.min(1.6, Math.round(v * 10000) / 10000));
    return { x: cl((px - br.left) / br.width), y: cl((py - br.top) / br.height), ax, ay, gx, gy };
  }
  bsHudGuides(P, br) {
    // Thin lines while dragging when a badge lines up with the screen's edge or centre.
    if (!this._hudGuideEls) {
      const mk = () => { const g = document.createElement('div'); g.style.cssText = 'position:fixed;pointer-events:none;z-index:400;background:#00F6D6;box-shadow:0 0 6px #00F6D6;display:none'; document.body.appendChild(g); return g; };
      this._hudGuideEls = [mk(), mk()];
    }
    const [vx, hy] = this._hudGuideEls;
    if (!P || !br) { vx.style.display = 'none'; hy.style.display = 'none'; return; }
    if (P.gx != null) { vx.style.cssText += ';display:block;left:' + P.gx + 'px;top:' + br.top + 'px;width:1px;height:' + br.height + 'px'; } else vx.style.display = 'none';
    if (P.gy != null) { hy.style.cssText += ';display:block;top:' + P.gy + 'px;left:' + br.left + 'px;height:1px;width:' + br.width + 'px'; } else hy.style.display = 'none';
  }
  bsHudFind(cfg, id) {
    let hit = null; this.HUD_ZONES.forEach(z => (cfg.zones[z] || []).forEach(b => { if (b.id === id) hit = b; })); return hit;
  }
  bsHudSetPos(id, p) {
    this.hudMutate(cfg => { const b = this.bsHudFind(cfg, id); if (!b) return; b.pos = { x: p.x, y: p.y, ax: p.ax, ay: p.ay }; delete b.offset; });
    if (this.state.hudSel !== id) this.setState({ hudSel: id });
  }
  bsHudGpx(br) { return br.width / (Math.max(1, this.state.cols) * 32); }   // board px per game px
  bsHudDragStart(e, id, el) {
    // Drag a badge anywhere; a click without moving just selects it.
    if (e.button != null && e.button !== 0) return;
    e.preventDefault(); e.stopPropagation();
    const br = this.hudBoardRect();
    if (!br) { this.setState({ hudSel: id }); return; }
    const r0 = el.getBoundingClientRect();
    const D = this._hudDrag = { id: id, x0: e.clientX, y0: e.clientY, moved: false, pos: null };
    const gpx = this.bsHudGpx(br), snap = Number(this.state.hudSnap) || 0;
    const move = (ev) => {
      const dx = ev.clientX - D.x0, dy = ev.clientY - D.y0;
      if (!D.moved && Math.hypot(dx, dy) < 3) return;
      D.moved = true;
      const P = this.bsHudPosFromRect(r0.left + dx, r0.top + dy, r0.width, r0.height, br, ev.altKey, snap, gpx);
      const L = br.left + P.x * br.width - P.ax * r0.width, T = br.top + P.y * br.height - P.ay * r0.height;
      el.style.translate = (L - r0.left) + 'px ' + (T - r0.top) + 'px';
      D.pos = P; this.bsHudGuides(P, br);
    };
    const up = () => {
      window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', up);
      this.bsHudGuides(null); this._hudDrag = null;
      if (!D.moved || !D.pos) { if (this.state.hudSel !== id) this.setState({ hudSel: id }); return; }
      el.style.translate = '';
      this.bsHudSetPos(id, D.pos);
    };
    window.addEventListener('pointermove', move); window.addEventListener('pointerup', up);
  }
  bsHudToolKeys() {
    // HUD tool: arrows nudge the selected badge (Shift = 8 px), Esc leaves the fullscreen preview.
    if (this._hudKeysOn) return; this._hudKeysOn = true;
    window.addEventListener('keydown', (e) => {
      const s = this.state;
      if (s.activeTool !== 'HUD' || s.running) return;
      const tg = e.target && e.target.tagName; if (tg === 'INPUT' || tg === 'TEXTAREA' || tg === 'SELECT') return;
      if (e.key === 'Escape' && s.cssFullscreen) { e.preventDefault(); this.setState({ cssFullscreen: false }); return; }
      if (!s.hudSel) return;
      const k = { ArrowLeft: ['x', -1], ArrowRight: ['x', 1], ArrowUp: ['y', -1], ArrowDown: ['y', 1] }[e.key];
      if (!k) return;
      e.preventDefault(); this.hudNudge(s.hudSel, k[0], k[1], !e.shiftKey);
    }, true);
    window.addEventListener('resize', () => { if (this.state.activeTool === 'HUD') this.paintHud(); });
  }
  bsHudToolBar() {
    // Top of the HUD . BADGES panel in the HUD tool: how-to, SNAP, PREVIEW.
    if (this.state.activeTool !== 'HUD' || this.state.running) return null;
    const h = React.createElement, s = this.state, snap = Number(s.hudSnap) || 0, fs = !!s.cssFullscreen;
    const btn = (on, label, tip, fn, col) => h('button', { key: label, type: 'button', title: tip, onClick: fn,
      style: { flex: 1, padding: '6px 2px', borderRadius: '3px', border: '1px solid ' + (on ? col : '#2b3150'), background: on ? 'rgba(0,246,214,0.12)' : '#181c30', color: on ? col : '#8f93af', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const lab = (t) => h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#5b6079', margin: '10px 0 5px' } }, t);
    return h('div', { 'data-hud-toolbar': '1', style: { margin: '0 0 12px', padding: '10px', border: '1px solid #234a52', borderRadius: '5px', background: 'rgba(0,246,214,0.04)' } },
      h('div', { style: { fontSize: '9px', color: '#9fdcd6', lineHeight: 1.6 } }, 'Drag any badge anywhere on the screen. Click one to edit it below. Arrow keys nudge 1 px (Shift = 8). Guides catch the edges and centre \u2014 hold Alt to ignore them. A dragged badge keeps its spot in the window AND in fullscreen.'),
      lab('SNAP'),
      h('div', { style: { display: 'flex', gap: '5px' } }, [0, 4, 8, 16].map(n => btn(snap === n, n ? n + 'px' : 'OFF', n ? 'Drag snaps to a ' + n + '-pixel grid' : 'Smooth, pixel by pixel', () => this.setState({ hudSnap: n }), '#00F6D6'))),
      lab('PREVIEW'),
      h('div', { style: { display: 'flex', gap: '5px' } }, [btn(!fs, 'WINDOW', 'How it looks in the editor window', () => this.setState({ cssFullscreen: false }), '#00F6D6'), btn(fs, 'FULLSCREEN', 'How it looks in fullscreen play (Esc to come back)', () => this.setState({ cssFullscreen: true }), '#00F6D6')]),
      h('button', { type: 'button', onClick: () => { this.setState({ hudEdit: false, hudSel: null, cssFullscreen: false }); this.toggleRun(); }, title: 'Play the game to try the HUD for real',
        style: { width: '100%', marginTop: '10px', padding: '7px', borderRadius: '3px', border: '1px solid #59e391', background: 'rgba(89,227,145,0.1)', color: '#59e391', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u25b6 PLAY TO TEST'));
  }
"""

SELF_TEST = r"""      // Build 233: free HUD placement maths + HUD tool.
      {
        const br = { left: 100, top: 50, width: 400, height: 300 };
        const a = this.bsHudPosFromRect(103, 52, 40, 20, br, false, 0, 1);        // near the top-left corner -> snaps to it
        const b = this.bsHudPosFromRect(280, 300, 40, 20, br, false, 0, 1);       // middle-bottom
        const c = this.bsHudPosFromRect(103, 52, 40, 20, br, true, 0, 1);         // Alt: no guides
        const r = [a.ax === 0 && a.ay === 0 && a.x === 0 && a.y === 0, b.ax === 0.5 && b.ay === 1, Math.abs(c.x - 0.0075) < 1e-6,
          this.TOOLS[13] === 'HUD', this.bsHudSample('hpMax') >= 3];
        ok('HUD: free placement maths, tool 14', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.16.0', color: '#00F6D6', rows: [
          ['14 \u00b7 HUD tool', 'A new tool for the HUD: the current room with every badge on it and sample values, without playing. Drag badges anywhere, click one to edit it, arrow keys nudge 1 px (Shift 8). SNAP off / 4 / 8 / 16 px, guides for the edges and centre, and a WINDOW / FULLSCREEN preview.'],
          ['HUD stays put', 'A badge you drag remembers its spot as a share of the game screen, so it sits in the same place in the window and in fullscreen. Old nudges are converted the first time you move a badge. \u21ba puts it back in its zone.']
        ] },
"""

RUN_INSP_START = '<sc-if value="{{ showRun }}" hint-placeholder-val="{{ true }}">\n          <div>\n            <div title="\u271a Save Stations'

PATCHES = [
    ("  bsHudSample", "  bsHudSample"),   # placeholder (replaced below)
]
PATCHES = [
    ("  hudOffsetOf(b) {", CODE + "  hudOffsetOf(b) {"),
    ("  TOOLS = ['Project','Sprite','Tiles','Map','Actor','Dialogue','Logic','Music','Run','Settings','Assets','Export','Menu'];",
     "  TOOLS = ['Project','Sprite','Tiles','Map','Actor','Dialogue','Logic','Music','Run','Settings','Assets','Export','Menu','HUD'];"),
    ("    else if (t === 'Menu') mode = 'menu';\n",
     "    else if (t === 'Menu') mode = 'menu';\n    else if (t === 'HUD') mode = 'run';   // build 233: the play stage, not running\n"
     "    this._hudPreview = t === 'HUD' && !s.running;\n"
     "    if (this._hudPreview) { this.bsHudToolKeys(); cancelAnimationFrame(this._hudPvRaf); this._hudPvRaf = requestAnimationFrame(() => { if (this._hudDrag) return; this._hudSig = null; this.paintHud(); }); }\n"),
    ("    this.setState({ activeTool: name });\n    if (name === 'Project') {",
     "    if (name === 'HUD') { this.setState({ activeTool: 'HUD', hudEdit: true }); this.log('Tool \\u2192 HUD \\u00b7 drag badges, click to edit', '#00F6D6'); return; }\n"
     "    if (this.state.activeTool === 'HUD' && !this.state.running) this.setState({ hudEdit: false, hudSel: null, cssFullscreen: false });\n"
     "    this.setState({ activeTool: name });\n    if (name === 'Project') {"),
    ("        host.appendChild(rec.el);\n        this._hudRecs.push(rec);\n",
     "        if (b.pos && _fh && z !== 'banner') { this.bsHudFreeStyle(rec.el, b.pos); _fh.appendChild(rec.el); } else host.appendChild(rec.el);   // build 233\n        this._hudRecs.push(rec);\n"),
    ("    this._hudSig = sig;\n    this._hudRecs = [];\n", "    this._hudSig = sig;\n    this._hudRecs = [];\n    const _fh = this.bsHudFreeHost(); if (_fh) _fh.innerHTML = '';\n"),
    ("          rec.el.onclick = (e) => { e.preventDefault(); e.stopPropagation(); this.setState({ hudSel: b.id }); };\n",
     "          rec.el.onclick = (e) => { e.preventDefault(); e.stopPropagation(); this.setState({ hudSel: b.id }); };\n"
     "          if (z !== 'banner') { rec.el.onpointerdown = (e) => this.bsHudDragStart(e, b.id, rec.el); rec.el.style.cursor = 'move'; rec.el.style.touchAction = 'none'; }   // build 233: drag\n"),
    ("      const o = this.hudOffsetOf(r.cfg);\n      if (!o.x && !o.y) { if (r.el.style.transform) r.el.style.transform = ''; return; }\n",
     "      if (r.cfg && r.cfg.pos) return;   // build 233: free-placed, laid out by its own layer\n      const o = this.hudOffsetOf(r.cfg);\n      if (!o.x && !o.y) { if (r.el.style.transform) r.el.style.transform = ''; return; }\n"),
    ("  getVar(name) {\n    if (name == null) return 0;\n",
     "  getVar(name) {\n    if (name == null) return 0;\n    if (this._hudPreview && !this.state.running) { const sv = this.bsHudSample(name); if (sv !== undefined) return sv; }   // build 233\n"),
    ("(cfg.zones[z] || []).forEach(b => { if (b.id === id) delete b.offset; })", "(cfg.zones[z] || []).forEach(b => { if (b.id === id) { delete b.offset; delete b.pos; } })"),
    ("  hudNudge(id, ax, dir, fine) {\n    const step = fine ? (1 / this.HUD_OFF_UNIT) : 1;\n",
     "  hudNudge(id, ax, dir, fine) {\n"
     "    // build 233: 1 px (fine) / 8 px steps on the free spot; the first nudge converts the badge where it shows.\n"
     "    { const br = this.hudBoardRect(), cfg = this.hudCfg(), b = this.bsHudFind(JSON.parse(JSON.stringify(cfg)), id), rec = (this._hudRecs || []).find(r => r.cfg && r.cfg.id === id);\n"
     "      if (b && br && (b.pos || (rec && rec.el.isConnected))) {\n"
     "        let p = b.pos ? Object.assign({}, b.pos) : (() => { const r = rec.el.getBoundingClientRect(); return this.bsHudPosFromRect(r.left, r.top, r.width, r.height, br, true, 0, 0); })();\n"
     "        const n = (fine ? 1 : 8) / (Math.max(1, ax === 'x' ? this.state.cols : this.state.rows) * 32);\n"
     "        p[ax] = Math.max(-0.6, Math.min(1.6, Math.round((p[ax] + dir * n) * 10000) / 10000));\n"
     "        this.bsHudSetPos(id, p); return;\n"
     "      } }\n"
     "    const step = fine ? (1 / this.HUD_OFF_UNIT) : 1;\n"),
    ("        const o = this.hudOffsetOf(b);\n        if (!o.x && !o.y) return 'Sitting where its zone put it.';",
     "        if (b && b.pos) { const cn = ['top', 'middle', 'bottom'][b.pos.ay * 2] + '-' + ['left', 'centre', 'right'][b.pos.ax * 2]; return 'Placed by hand: ' + Math.round(b.pos.x * 100) + '% across, ' + Math.round(b.pos.y * 100) + '% down, hanging from its ' + cn + '.'; }\n"
     "        const o = this.hudOffsetOf(b);\n        if (!o.x && !o.y) return 'Sitting where its zone put it.';"),
    ("      hudNudgeUp: (e) => this.hudNudge(s.hudSel, 'y', -1, e && e.shiftKey),", "      hudNudgeUp: (e) => this.hudNudge(s.hudSel, 'y', -1, !(e && e.shiftKey)),"),
    ("      hudNudgeDown: (e) => this.hudNudge(s.hudSel, 'y', 1, e && e.shiftKey),", "      hudNudgeDown: (e) => this.hudNudge(s.hudSel, 'y', 1, !(e && e.shiftKey)),"),
    ("      hudNudgeLeft: (e) => this.hudNudge(s.hudSel, 'x', -1, e && e.shiftKey),", "      hudNudgeLeft: (e) => this.hudNudge(s.hudSel, 'x', -1, !(e && e.shiftKey)),"),
    ("      hudNudgeRight: (e) => this.hudNudge(s.hudSel, 'x', 1, e && e.shiftKey),", "      hudNudgeRight: (e) => this.hudNudge(s.hudSel, 'x', 1, !(e && e.shiftKey)),"),
    ("<br>One step = one badge height, so nudged badges line up with each other. Hold SHIFT for single pixels. Nothing else moves.</div>",
     "<br>Each click moves 1 pixel (SHIFT = 8). Or drag the badge on the stage. \\u21ba puts it back in its zone.</div>"),
    ('<button onclick="{{ hudEditToggle }}" style="{{ hudEditBtnStyle }}">{{ hudEditLabel }}</button>',
     '{{ hudToolBarEl }}\n              <button onclick="{{ hudEditToggle }}" style="{{ hudEditBtnStyle }}">{{ hudEditLabel }}</button>'),
    ("      hudOffLabel: (() => {", "      hudToolBarEl: this.bsHudToolBar(),\n      notHudTool: !(s.activeTool === 'HUD' && !s.running),\n"
     "      hudToolFs: s.activeTool === 'HUD' && !s.running && !!s.cssFullscreen,\n      hudToolFsExit: () => this.setState({ cssFullscreen: false }),\n      hudOffLabel: (() => {"),
    (RUN_INSP_START, RUN_INSP_START.replace('<div title="', '<sc-if value="{{ notHudTool }}" hint-placeholder-val="{{ true }}">\n            <div title="')),
    ("cursor:pointer\">\u25a0 STOP</button>\n", "cursor:pointer\">\u25a0 STOP</button>\n            </sc-if>\n"),
    ('            <button class="bs-hud-button" onclick="{{ bsToggleHud }}">HUD</button>\n',
     '            <button class="bs-hud-button" onclick="{{ bsToggleHud }}">HUD</button>\n'
     '            <sc-if value="{{ hudToolFs }}" hint-placeholder-val="{{ false }}">\n'
     '              <button type="button" onclick="{{ hudToolFsExit }}" style="position:absolute;bottom:14px;left:50%;transform:translateX(-50%);z-index:330;padding:8px 14px;border:1px solid #00F6D6;border-radius:4px;background:rgba(6,7,15,0.85);color:#00F6D6;font-size:10px;letter-spacing:1px;cursor:pointer;font-family:inherit">\u25f1 BACK TO WINDOW \u00b7 ESC</button>\n'
     '            </sc-if>\n'),
    ("    const list = recs || this._hudRecs || [];\n    if (!list.length) return;\n", "    if (!recs) this.bsPlaceFreeHud();   // build 233\n    const list = recs || this._hudRecs || [];\n    if (!list.length) return;\n"),
    ("{ title: 'TITLE SCREEN, PAUSE MENU & HUD', color: '#f8d66d', rows: [\n", "{ title: 'TITLE SCREEN, PAUSE MENU & HUD', color: '#f8d66d', rows: [\n"
     "          ['HUD tool', 'Tool 14 \\u00b7 HUD shows the current room with every HUD badge and sample values. Drag badges anywhere, click to edit, arrow keys nudge 1 px (Shift 8), SNAP and guides help line them up, PREVIEW checks fullscreen. A dragged badge sits in the same spot in the window and in fullscreen.'],\n"),
]

MULTI = [
    ("    const edit = !!this.state.hudEdit && this.state.hudSel === b.id;\n", "    const edit = !!this.state.hudEdit && (this.state.hudSel === b.id || !!this._hudPreview);\n", 2),
    ("(b && b.offset ? '#00F6D6'", "(b && (b.offset || b.pos) ? '#00F6D6'", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 233 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    for old, new, n in MULTI:
        if app.count(old) != n:
            raise ValueError("Expected " + str(n) + " copies of " + repr(old[:80]) + ", found " + str(app.count(old)))
        app = app.replace(old, new)

    # --- Self-test checks, just before the summary line. ---
    if SELF_TEST:
        patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
              SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.15.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.15.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 232 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 233 bundle")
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
