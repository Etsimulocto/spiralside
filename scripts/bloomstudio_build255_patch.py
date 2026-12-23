"""Patch the spiralside.com BloomStudio bundle from build 254 to build 255: HUD FRAME (Doom-style HUD mask editor).

  A HUD frame is a picture laid over the game view, under the HUD badges: a Doom status bar, a helmet visor,
  corner brackets, a cockpit... It lives in the HUD config (hud.frame), so it saves, backs up and exports
  with the HUD:  frame = { on, src: 'paint' | 'lib', lib, w, h, px: [pen index per cell, 0 = clear], op, fps }.
    - PAINT: a pixel mask painted in the HUD FRAME editor (pen colours of the project, 0 = see-through).
    - IMAGE: any picture from the image library (upload a PNG with a see-through middle).
    - op = opacity %, fps = only in first-person rooms (default) or every room.
  The HUD tool gets a HUD FRAME button (under MINIMAP) that opens the editor: a big canvas over a snapshot of
  the game view, tools PEN / ERASE / RECT / FILL / PICK, the pen palette (+ a colour picker that adds a pen),
  UNDO, presets DOOM BAR / VISOR / CORNERS / CLEAR, grid size 64 / 96 / 128 wide, opacity, ON/OFF and
  FIRST-PERSON ONLY, and the IMAGE source with UPLOAD. Every stroke saves.
  In play (and in the HUD tool preview) the frame is a canvas over the board at z-index 214: above the game,
  below the top row (215) and free-placed badges (216). Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build255_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.28.2", "2.29.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "254", "255"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: presets fill the right shapes, resampling keeps size, the config reader has safe defaults.
SELF_TEST = r"""      // Build 255: HUD frame (Doom-style mask).
      {
        let r = [];
        const d = this.bsHudFramePreset('doom', 64, 36), v = this.bsHudFramePreset('visor', 64, 36), c = this.bsHudFramePreset('corners', 64, 36);
        r.push(d.length === 64 * 36 && d.some(x => x > 0) && !d[0] && d[35 * 64 + 10] > 0);   // bottom bar filled, top-left clear
        r.push(v[0] > 0 && !v[18 * 64 + 32], c[0] > 0 && !c[18 * 64 + 32]);                   // edges filled, middle clear
        const rs = this.bsHudFrameResample(d, 64, 36, 96, 54); r.push(rs.length === 96 * 54 && rs[53 * 96 + 15] > 0);
        const f = this.bsHudFrameOf({}); r.push(f.on === false && f.op === 100 && f.fps === true && f.src === 'paint');
        ok('HUD frame (Doom-style mask)', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.29.0', color: '#d85cff', rows: [
          ['HUD frame', 'Tool 14 \u00b7 HUD \u203a HUD FRAME: paint a picture that sits over the game under your badges \u2014 a Doom status bar, a helmet visor, corner brackets, a cockpit. PEN, ERASE, RECT, FILL, PICK and UNDO over a snapshot of your game; presets DOOM BAR, VISOR and CORNERS to start from.'],
          ['Frame from an image', 'Or use any picture: HUD FRAME \u203a IMAGE \u203a UPLOAD a PNG with a see-through middle, made in any paint app. OPACITY and FIRST-PERSON ONLY / EVERY ROOM in the same window.']
        ] },
"""

# ---------------------------------------------------------------------------------------------
# New methods (placed just before bsRaySetRoom).
# ---------------------------------------------------------------------------------------------
NEW_METHODS = r"""  // ---- Build 255: HUD frame (Doom-style mask) ----
  bsHudFrameOf(cfg) {
    // The frame settings of a HUD config, with defaults filled in.
    const f = (cfg && cfg.frame) || {};
    const w = Math.max(16, Math.min(160, Number(f.w) || 64)), h = Math.max(9, Math.min(120, Number(f.h) || 36));
    return { on: !!f.on, src: f.src === 'lib' ? 'lib' : 'paint', lib: f.lib || null, w: w, h: h,
      px: (Array.isArray(f.px) && f.px.length === w * h) ? f.px : null,
      op: f.op == null ? 100 : Math.max(10, Math.min(100, Number(f.op))), fps: f.fps !== false };
  }
  bsHudFrameSave(patch) {
    // Merge into hud.frame and save (repaints the in-game frame).
    this.hudMutate(cfg => { cfg.frame = Object.assign({}, cfg.frame || {}, patch); });
    this._hudFrameSig = null;
  }
  bsHudFrameResample(px, w, h, nw, nh) {
    // Nearest-neighbour resize of a mask.
    const out = new Array(nw * nh).fill(0);
    for (let y = 0; y < nh; y++) for (let x = 0; x < nw; x++) out[y * nw + x] = px[Math.min(h - 1, Math.floor(y * h / nh)) * w + Math.min(w - 1, Math.floor(x * w / nw))] || 0;
    return out;
  }
  bsHudFramePreset(kind, w, h, addPens) {
    // Starting masks: 'doom' status bar, 'visor' helmet edges, 'corners' brackets ('clear' = empty).
    // addPens: a preset colour with no close pen is added to the palette (the editor), else the nearest pen is used.
    const pcs = (this.state.penColors || this.PEN_COLORS).slice(); let grew = false;
    const pen = (hex) => {
      const n = parseInt(hex.slice(1), 16), r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
      const i = this.bsNearestPen(r, g, b), m = /^#([0-9a-f]{6})/i.exec(pcs[i] || ''), q = m ? parseInt(m[1], 16) : -1;
      const close = q >= 0 && Math.abs(((q >> 16) & 255) - r) < 10 && Math.abs(((q >> 8) & 255) - g) < 10 && Math.abs((q & 255) - b) < 10;
      if (close || !addPens) return i;
      const k = pcs.indexOf(hex); if (k > 0) return k;
      pcs.push(hex); grew = true; return pcs.length - 1;
    };
    const px = new Array(w * h).fill(0);
    const set = (x, y, c) => { if (x >= 0 && y >= 0 && x < w && y < h) px[y * w + x] = c; };
    const rect = (x0, y0, x1, y1, c) => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) set(x, y, c); };
    const DK = pen('#24262e'), MD = pen('#5a5e6c'), LT = pen('#9a9fb2'), BK = pen('#101014');
    if (kind === 'doom') {
      const bh = Math.max(5, Math.round(h * 0.2)), y0 = h - bh;
      rect(0, y0, w - 1, h - 1, MD); rect(0, y0, w - 1, y0, LT); rect(0, h - 1, w - 1, h - 1, DK);
      const cuts = [0, 0.2, 0.38, 0.5, 0.6, 0.78, 1];
      for (let k = 0; k < cuts.length - 1; k++) {
        const a = Math.round(cuts[k] * w) + 1, b = Math.round(cuts[k + 1] * w) - 2;
        if (b - a < 2) continue;
        rect(a, y0 + 2, b, h - 3, k === 3 ? BK : DK);           // the recessed panels (face box in black)
        rect(a, y0 + 1, b, y0 + 1, BK); rect(a - 1, y0 + 1, a - 1, h - 3, BK);   // shadow on top / left
        rect(a, h - 2, b + 1, h - 2, LT); rect(b + 1, y0 + 2, b + 1, h - 2, LT); // light on bottom / right
      }
    } else if (kind === 'visor') {
      const t = Math.max(1, Math.round(h * 0.06)), c = Math.round(w * 0.14);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const dx = Math.min(x, w - 1 - x), dy = Math.min(y, h - 1 - y);
        if (dx < t || dy < t || dx + dy < c) set(x, y, DK);
        else if (dx === t || dy === t || dx + dy === c) set(x, y, MD);
      }
      // bottom corner pods for health / ammo
      const pw = Math.round(w * 0.24), ph = Math.round(h * 0.16);
      for (let y = h - ph; y < h; y++) for (let x = 0; x < pw; x++) { if (x - (y - (h - ph)) * 0.8 < pw - ph) { set(x, y, DK); set(w - 1 - x, y, DK); } }
      for (let x = 0; x < pw - ph; x++) { set(x, h - ph, LT); set(w - 1 - x, h - ph, LT); }
    } else if (kind === 'corners') {
      const L = Math.round(Math.min(w, h) * 0.22), t = Math.max(1, Math.round(h * 0.035)), AC = pen('#37d0ff');
      [[0, 0, 1, 1], [w - 1, 0, -1, 1], [0, h - 1, 1, -1], [w - 1, h - 1, -1, -1]].forEach(([ox, oy, sx, sy]) => {
        for (let i = 0; i < L; i++) for (let j = 0; j < t; j++) { set(ox + sx * i, oy + sy * j, AC); set(ox + sx * j, oy + sy * i, AC); }
      });
    }
    if (grew) this.setState({ penColors: pcs });
    return px;
  }
  bsHudFrameSync() {
    // Keep the in-game frame canvas over the board, drawn from the current settings.
    const st = this._playStage, F = this.bsHudFrameOf(this.hudCfg());
    const live = this.state.running || this._hudPreview;
    const show = !!st && F.on && live && (!F.fps || this.roomModeAt(this.state.roomIndex) === 'raycast') && (F.src === 'lib' ? !!this.bsLibUrl(F.lib) : !!F.px);
    let el = this._hudFrameEl;
    if (!show) { if (el) el.style.display = 'none'; return; }
    if (!el || !st.contains(el)) {
      el = document.createElement('canvas'); el.setAttribute('data-hud-frame', '1');
      el.style.cssText = 'position:absolute;pointer-events:none;z-index:214;image-rendering:pixelated';
      st.appendChild(el); this._hudFrameEl = el; this._hudFrameSig = null;
    }
    const art = st.querySelector('[data-art]'), bd = art && (art.firstElementChild || art), br = bd && bd.getBoundingClientRect();
    if (!br || !br.width) return;
    const sr = st.getBoundingClientRect();
    const L = (br.left - sr.left - st.clientLeft) + 'px', T = (br.top - sr.top - st.clientTop) + 'px';
    if (el.style.left !== L) el.style.left = L;
    if (el.style.top !== T) el.style.top = T;
    if (el.style.width !== br.width + 'px') el.style.width = br.width + 'px';
    if (el.style.height !== br.height + 'px') el.style.height = br.height + 'px';
    el.style.display = 'block'; el.style.opacity = String(F.op / 100);
    const sig = this.hudCfg().frame;
    if (this._hudFrameSig === sig && this._hudFramePens === this.state.penColors) return;
    this._hudFrameSig = sig; this._hudFramePens = this.state.penColors;
    const g = el.getContext('2d');
    if (F.src === 'lib') {
      const url = this.bsLibUrl(F.lib), im = new Image();
      im.onload = () => { el.width = im.naturalWidth; el.height = im.naturalHeight; el.style.imageRendering = im.naturalWidth < 400 ? 'pixelated' : 'auto'; g.clearRect(0, 0, el.width, el.height); g.drawImage(im, 0, 0); };
      im.src = url;
      return;
    }
    el.width = F.w; el.height = F.h; el.style.imageRendering = 'pixelated';
    this.bsHudFrameDraw(g, F.px, F.w, F.h, 1);
  }
  bsHudFrameDraw(g, px, w, h, cs) {
    // Paint a mask with the pen colours at cs px per cell.
    const pc = this.state.penColors || this.PEN_COLORS;
    g.clearRect(0, 0, w * cs, h * cs);
    for (let i = 0; i < w * h; i++) { const v = px[i]; if (!v) continue; g.fillStyle = pc[v] || '#ff00ff'; g.fillRect((i % w) * cs, ((i / w) | 0) * cs, cs, cs); }
  }
  bsHudFrameEditor() {
    // The HUD FRAME window: paint the mask over a snapshot of the game view.
    if (this._hfEd) return;
    const F0 = this.bsHudFrameOf(this.hudCfg());
    let w = F0.w, h = F0.h;
    if (!F0.px) { const art = this._playStage && this._playStage.querySelector('[data-art]'), r = art && (art.firstElementChild || art).getBoundingClientRect(); if (r && r.width) h = Math.max(9, Math.round(w * r.height / r.width)); }
    const ed = { px: F0.px ? F0.px.slice() : new Array(w * h).fill(0), tool: 'pen', col: this.bsNearestPen(90, 94, 108), undo: [], drag: null };
    const snap = (() => { try { const c = this._rayCanvas; return c && c.width ? c.toDataURL('image/jpeg', 0.7) : null; } catch (e) { return null; } })();
    const C = { A: '#ff9d5c', B: '#2b3150', T: '#e7e2f5', D: '#8f93af' };
    const box = document.createElement('div'); this._hfEd = box;
    box.style.cssText = 'position:fixed;inset:0;z-index:99990;background:rgba(5,6,12,0.92);display:flex;align-items:center;justify-content:center;font-family:"DM Mono",ui-monospace,monospace;color:' + C.T;
    const pane = document.createElement('div');
    pane.style.cssText = 'display:flex;gap:14px;padding:14px;background:#0e1120;border:1px solid ' + C.A + ';border-radius:6px;box-shadow:0 0 40px rgba(255,157,92,0.25);max-width:98vw;max-height:96vh';
    box.appendChild(pane);
    const left = document.createElement('div'), right = document.createElement('div');
    right.style.cssText = 'width:230px;display:flex;flex-direction:column;gap:8px;overflow-y:auto;max-height:90vh;font-size:9px;letter-spacing:1px';
    pane.appendChild(left); pane.appendChild(right);
    const head = document.createElement('div'); head.style.cssText = 'font-size:11px;letter-spacing:2px;color:' + C.A + ';margin-bottom:8px'; head.textContent = '\u25a3 HUD FRAME \u00b7 MASK EDITOR';
    left.appendChild(head);
    const stageW = Math.min(window.innerWidth - 300, 980), stageH = window.innerHeight - 140;
    const cv = document.createElement('canvas'); cv.style.cssText = 'display:block;cursor:crosshair;background:#05060c;touch-action:none;border:1px solid ' + C.B;
    left.appendChild(cv);
    const hint = document.createElement('div'); hint.style.cssText = 'font-size:8px;color:' + C.D + ';margin-top:6px'; left.appendChild(hint);
    const bg = new Image(); if (snap) { bg.onload = () => draw(); bg.src = snap; }
    let cs = 8, dimBg = true;
    const fit = () => { cs = Math.max(3, Math.floor(Math.min(stageW / w, stageH / h))); cv.width = w * cs; cv.height = h * cs; };
    const draw = (prev) => {
      const g = cv.getContext('2d');
      g.fillStyle = '#05060c'; g.fillRect(0, 0, cv.width, cv.height);
      if (snap && bg.naturalWidth) { g.globalAlpha = dimBg ? 0.55 : 1; g.drawImage(bg, 0, 0, cv.width, cv.height); g.globalAlpha = 1; }
      const pc = this.state.penColors || this.PEN_COLORS;
      const src = prev || ed.px;
      for (let i = 0; i < w * h; i++) { const v = src[i]; if (!v) continue; g.fillStyle = pc[v] || '#ff00ff'; g.fillRect((i % w) * cs, ((i / w) | 0) * cs, cs, cs); }
      if (cs >= 7) { g.strokeStyle = 'rgba(255,255,255,0.06)'; g.lineWidth = 1; g.beginPath(); for (let x = 0; x <= w; x++) { g.moveTo(x * cs + 0.5, 0); g.lineTo(x * cs + 0.5, h * cs); } for (let y = 0; y <= h; y++) { g.moveTo(0, y * cs + 0.5); g.lineTo(w * cs, y * cs + 0.5); } g.stroke(); }
      hint.textContent = w + '\u00d7' + h + ' cells \u00b7 ' + ed.tool.toUpperCase() + ' \u00b7 left click paints, right click erases \u00b7 Ctrl+Z undo \u00b7 every stroke saves';
    };
    const save = () => { this.bsHudFrameSave({ src: 'paint', w: w, h: h, px: ed.px.slice() }); };
    const push = () => { ed.undo.push(ed.px.slice()); if (ed.undo.length > 40) ed.undo.shift(); };
    const cell = (e) => { const r = cv.getBoundingClientRect(); return [Math.floor((e.clientX - r.left) / cs), Math.floor((e.clientY - r.top) / cs)]; };
    const put = (x, y, v) => { if (x >= 0 && y >= 0 && x < w && y < h) ed.px[y * w + x] = v; };
    const line = (a, b, v) => { const n = Math.max(Math.abs(b[0] - a[0]), Math.abs(b[1] - a[1]), 1); for (let k = 0; k <= n; k++) put(Math.round(a[0] + (b[0] - a[0]) * k / n), Math.round(a[1] + (b[1] - a[1]) * k / n), v); };
    const flood = (x, y, v) => { if (x < 0 || y < 0 || x >= w || y >= h) return; const from = ed.px[y * w + x]; if (from === v) return; const stk = [[x, y]]; while (stk.length) { const [cx, cy] = stk.pop(); if (cx < 0 || cy < 0 || cx >= w || cy >= h || ed.px[cy * w + cx] !== from) continue; ed.px[cy * w + cx] = v; stk.push([cx + 1, cy], [cx - 1, cy], [cx, cy + 1], [cx, cy - 1]); } };
    cv.oncontextmenu = (e) => e.preventDefault();
    cv.onpointerdown = (e) => {
      e.preventDefault(); cv.setPointerCapture(e.pointerId);
      const p = cell(e), erase = e.button === 2 || ed.tool === 'erase', v = erase ? 0 : ed.col;
      if (ed.tool === 'pick') { const q = ed.px[p[1] * w + p[0]]; if (q) { ed.col = q; ed.tool = 'pen'; ui(); } return; }
      push();
      if (ed.tool === 'fill') { flood(p[0], p[1], v); draw(); save(); return; }
      ed.drag = { a: p, last: p, v: v, rect: ed.tool === 'rect' };
      if (!ed.drag.rect) { put(p[0], p[1], v); draw(); }
    };
    cv.onpointermove = (e) => {
      if (!ed.drag) return;
      const p = cell(e);
      if (ed.drag.rect) { const tmp = ed.px.slice(), x0 = Math.min(p[0], ed.drag.a[0]), x1 = Math.max(p[0], ed.drag.a[0]), y0 = Math.min(p[1], ed.drag.a[1]), y1 = Math.max(p[1], ed.drag.a[1]);
        for (let y = Math.max(0, y0); y <= Math.min(h - 1, y1); y++) for (let x = Math.max(0, x0); x <= Math.min(w - 1, x1); x++) tmp[y * w + x] = ed.drag.v; draw(tmp); ed.drag.tmp = tmp; return; }
      line(ed.drag.last, p, ed.drag.v); ed.drag.last = p; draw();
    };
    cv.onpointerup = () => { if (!ed.drag) return; if (ed.drag.rect && ed.drag.tmp) ed.px = ed.drag.tmp; ed.drag = null; draw(); save(); };
    // ---- right-hand controls ----
    const btn = (label, on, fn, col) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.onclick = fn;
      b.style.cssText = 'padding:6px 4px;border-radius:3px;cursor:pointer;font-family:inherit;font-size:8px;letter-spacing:1px;border:1px solid ' + (on ? (col || C.A) : C.B) + ';background:' + (on ? 'rgba(255,157,92,0.14)' : '#20243b') + ';color:' + (on ? (col || C.A) : '#b6b0ca'); return b; };
    const row = (kids, cols) => { const d = document.createElement('div'); d.style.cssText = 'display:grid;grid-template-columns:repeat(' + (cols || kids.length) + ',1fr);gap:4px'; kids.forEach(k => d.appendChild(k)); return d; };
    const lab = (t) => { const d = document.createElement('div'); d.textContent = t; d.style.cssText = 'color:' + C.A + ';font-size:8px;letter-spacing:2px;margin-top:6px'; return d; };
    const close = () => { document.removeEventListener('keydown', onKey, true); box.remove(); this._hfEd = null; this._hudFrameSig = null; this.forceUpdate(); };
    const onKey = (e) => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } else if ((e.ctrlKey || e.metaKey) && (e.key === 'z' || e.key === 'Z')) { e.preventDefault(); e.stopPropagation(); if (ed.undo.length) { ed.px = ed.undo.pop(); draw(); save(); } } };
    document.addEventListener('keydown', onKey, true);
    const ui = () => {
      right.innerHTML = '';
      const F = this.bsHudFrameOf(this.hudCfg());
      right.appendChild(row([btn(F.on ? '\u25c9 FRAME ON' : '\u25cb FRAME OFF', F.on, () => { this.bsHudFrameSave({ on: !F.on, w: w, h: h, px: ed.px.slice() }); setTimeout(ui, 30); }, '#59e391'),
        btn('\u2713 DONE', true, close, '#00F6D6')]));
      right.appendChild(row([btn('FIRST-PERSON ONLY', F.fps, () => { this.bsHudFrameSave({ fps: true }); setTimeout(ui, 30); }), btn('EVERY ROOM', !F.fps, () => { this.bsHudFrameSave({ fps: false }); setTimeout(ui, 30); })]));
      right.appendChild(lab('SOURCE'));
      right.appendChild(row([btn('PAINT', F.src === 'paint', () => { this.bsHudFrameSave({ src: 'paint', w: w, h: h, px: ed.px.slice() }); setTimeout(ui, 30); }), btn('IMAGE', F.src === 'lib', () => { this.bsHudFrameSave({ src: 'lib' }); setTimeout(ui, 30); })]));
      if (F.src === 'lib') {
        const lib = this.state.imageLib || [], g = document.createElement('div'); g.style.cssText = 'display:grid;grid-template-columns:repeat(3,1fr);gap:4px';
        lib.forEach(x => { const b = document.createElement('button'); b.type = 'button'; b.title = x.name; b.onclick = () => { this.bsHudFrameSave({ src: 'lib', lib: x.id, on: true }); setTimeout(ui, 30); };
          b.style.cssText = 'height:42px;border-radius:3px;cursor:pointer;background:#05060c url(' + x.url + ') center/contain no-repeat;border:2px solid ' + (F.lib === x.id ? C.A : C.B); g.appendChild(b); });
        right.appendChild(g);
        right.appendChild(btn('\u2191 UPLOAD IMAGE', false, () => this.bsImgImport(1600, (id) => { this.bsHudFrameSave({ src: 'lib', lib: id, on: true }); setTimeout(ui, 60); })));
        const n = document.createElement('div'); n.style.cssText = 'font-size:8px;color:' + C.D + ';line-height:1.5'; n.textContent = 'A PNG with a see-through middle, made in any paint app. It is stretched over the game view.'; right.appendChild(n);
      }
      right.appendChild(lab('OPACITY \u00b7 ' + F.op + '%'));
      const sl = document.createElement('input'); sl.type = 'range'; sl.min = 10; sl.max = 100; sl.value = F.op; sl.style.width = '100%';
      sl.onchange = () => { this.bsHudFrameSave({ op: Number(sl.value) }); setTimeout(ui, 30); }; right.appendChild(sl);
      if (F.src === 'lib') return;
      right.appendChild(lab('TOOLS'));
      right.appendChild(row(['pen', 'erase', 'rect', 'fill', 'pick'].map(k => btn(k.toUpperCase(), ed.tool === k, () => { ed.tool = k; ui(); draw(); })), 3));
      right.appendChild(row([btn('\u21b6 UNDO', false, () => { if (ed.undo.length) { ed.px = ed.undo.pop(); draw(); save(); } }), btn(dimBg ? 'GAME DIM' : 'GAME BRIGHT', false, () => { dimBg = !dimBg; ui(); draw(); })]));
      right.appendChild(lab('COLOUR'));
      const pc = this.state.penColors || this.PEN_COLORS, pg = document.createElement('div'); pg.style.cssText = 'display:grid;grid-template-columns:repeat(8,1fr);gap:3px';
      pc.forEach((hx, i) => { if (!i) return; const b = document.createElement('button'); b.type = 'button'; b.title = hx; b.onclick = () => { ed.col = i; if (ed.tool === 'erase' || ed.tool === 'pick') ed.tool = 'pen'; ui(); draw(); };
        b.style.cssText = 'height:18px;padding:0;cursor:pointer;border-radius:2px;background:' + hx + ';border:2px solid ' + (ed.col === i ? '#ffffff' : '#0e1120'); pg.appendChild(b); });
      right.appendChild(pg);
      const add = document.createElement('input'); add.type = 'color'; add.value = '#5a5e6c'; add.title = 'Add a colour to the palette'; add.style.cssText = 'width:100%;height:24px;border:1px solid ' + C.B + ';background:#20243b;cursor:pointer';
      add.onchange = () => { const hx = add.value; this.setState(s => ({ penColors: (s.penColors || this.PEN_COLORS).concat([hx]) }), () => { ed.col = (this.state.penColors || []).length - 1; this.saveState(); ui(); draw(); }); };
      right.appendChild(lab('+ ADD A COLOUR')); right.appendChild(add);
      right.appendChild(lab('START FROM'));
      right.appendChild(row([['DOOM BAR', 'doom'], ['VISOR', 'visor'], ['CORNERS', 'corners'], ['CLEAR', 'clear']].map(([t, k]) => btn(t, false, () => { push(); ed.px = this.bsHudFramePreset(k, w, h, true); draw(); this.bsHudFrameSave({ src: 'paint', w: w, h: h, px: ed.px.slice(), on: k === 'clear' ? F.on : true }); setTimeout(ui, 30); })), 2));
      right.appendChild(lab('GRID'));
      right.appendChild(row([64, 96, 128].map(nw => btn(nw + ' WIDE', w === nw, () => { push(); const nh = Math.max(9, Math.round(nw * h / w)); ed.px = this.bsHudFrameResample(ed.px, w, h, nw, nh); w = nw; h = nh; ed.undo = []; fit(); draw(); save(); ui(); }))));
      const tip = document.createElement('div'); tip.style.cssText = 'font-size:8px;color:' + C.D + ';line-height:1.5;margin-top:6px';
      tip.textContent = 'Clear cells show the game. The frame sits under your HUD badges \u2014 drag the badges onto its panels in the HUD tool.';
      right.appendChild(tip);
    };
    fit(); draw(); ui();
    document.body.appendChild(box);
  }
"""

PATCHES = [
    # 1. HUD FRAME button under MINIMAP.
    ('              <button type="button" onclick="{{ bsHudMapBtn }}"',
     '              <button type="button" onclick="{{ bsHudFrameBtn }}" style="display:block;width:100%;margin-top:8px;padding:8px;border:1px solid #ff9d5c;border-radius:3px;background:rgba(255,157,92,0.1);color:#ff9d5c;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">{{ bsHudFrameLabel }}</button>\n'
     '              <button type="button" onclick="{{ bsHudMapBtn }}"'),
    ("      bsHudMapBtn: () => this.bsHudMapEdit(),   // build 254\n",
     "      bsHudMapBtn: () => this.bsHudMapEdit(),   // build 254\n"
     "      bsHudFrameBtn: () => this.bsHudFrameEditor(),   // build 255\n"
     "      bsHudFrameLabel: '\\u25a3 HUD FRAME \\u00b7 ' + (this.bsHudFrameOf(this.hudCfg()).on ? 'ON \\u00b7 EDIT' : 'DOOM-STYLE MASK'),\n"),
    # 2. Keep the frame placed whenever the HUD is placed, and every first-person frame.
    ("    if (!recs) this.bsPlaceFreeHud();   // build 233\n",
     "    if (!recs) this.bsPlaceFreeHud();   // build 233\n    if (!recs) this.bsHudFrameSync();   // build 255\n"),
    ("    this.bsRayHud(ctx, W, H);   // build 240: minimap + mouse hint\n",
     "    this.bsRayHud(ctx, W, H);   // build 240: minimap + mouse hint\n    this.bsHudFrameSync();   // build 255: HUD frame over the view\n"),
    # 3. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 255 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.28.2'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.28.2'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 246 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 247 bundle")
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
