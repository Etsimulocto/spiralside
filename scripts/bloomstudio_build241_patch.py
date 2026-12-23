"""Patch the spiralside.com BloomStudio bundle from build 240 to build 241: first-person room looks.

  FPS - ROOM LOOK (Map inspector, per first-person room):
  * FLOOR LOOK / CEILING LOOK: the flat colour (old), this room's RANDOM background, any of the 14
    floor-maker MATERIALS, or any MY FLOORS slot. Water / lava (and floors saved with a flow) slide
    along in first-person too. Decor BELOW / ABOVE still paints over it where placed.
  * FOG COLOUR (dark / night / purple / toxic / blood / mist / dust / deep sea) and FOG DISTANCE
    (4-40 tiles). Walls, floors, ceilings and now sprites fade into it.
  * The First-Person Raid template starts with stone-tile floors, a metal ceiling and closer fog.
  Old rooms look exactly the same until a new setting is picked.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build241_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.19.0", "2.20.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "240", "241"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# New component methods, inserted just before bsFpsCfg().
# ---------------------------------------------------------------------------------------------
CODE = r"""  // ---- Build 241: first-person room looks (floor-maker floors / ceilings, fog) ----
  RAY_FOG_COLS = [['', 'Dark (normal)', '#05060c'], ['#0a1430', 'Night', '#0a1430'], ['#1b0a2e', 'Purple haze', '#1b0a2e'], ['#0d2a12', 'Toxic', '#0d2a12'],
    ['#2e0808', 'Blood', '#2e0808'], ['#9aa3b5', 'Mist', '#9aa3b5'], ['#6b5838', 'Dust', '#6b5838'], ['#05303a', 'Deep sea', '#05303a']];
  bsHex3(h) {
    // '#rrggbb' -> [r, g, b] (bad input -> near black)
    const m = /^#?([0-9a-fA-F]{6})$/.exec(String(h || '')); if (!m) return [5, 6, 12];
    const n = parseInt(m[1], 16); return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }
  bsMixHex(a, b, t) {
    const A = this.bsHex3(a), B = this.bsHex3(b), f = (i) => Math.round(A[i] + (B[i] - A[i]) * t).toString(16).padStart(2, '0');
    return '#' + f(0) + f(1) + f(2);
  }
  bsRayLookCfg(src) {
    // A LOOK source -> { cfg, move } (null = flat colour). Sources: 'room:<i>', 'mat:<NAME>', 'fl:<slot id>'.
    if (!src || src === 'color') return null;
    if (src.indexOf('mat:') === 0) {
      const m = (this.BG_MATERIALS || []).find(q => q[0] === src.slice(4)); if (!m) return null;
      return { cfg: Object.assign({}, this.BG_RAND_DEF, m[1]), move: m[0] === 'WATER' ? { x: 10, y: 0 } : m[0] === 'LAVA' ? { x: 5, y: 0 } : null };
    }
    if (src.indexOf('fl:') === 0) {
      const f = (this.state.bgFloors || []).find(q => q.id === src.slice(3)); if (!f) return null;
      return { cfg: Object.assign({}, this.BG_RAND_DEF, f.cfg || {}), move: f.move || null };
    }
    return null;
  }
  bsRayPlaneTex(room, which) {
    // Pixels for a first-person floor / ceiling LOOK (8 x 8 map tiles of floor-maker art, seamless).
    const src = which === 'floor' ? room.rayFloorLook : room.rayCeilLook;
    let L = null;
    if (src === 'room') L = { cfg: this.bgRandCfg(room), move: this.bsBgMoving(room) ? room.bgMove : null };
    else L = this.bsRayLookCfg(src);
    if (!L) return null;
    let url = '';
    try { url = this.randBgURL(L.cfg, 8, 8); } catch (e) { return null; }
    if (!url) return null;
    const C = (this._rayPT = this._rayPT || {});
    let rec = C[url];
    if (!rec) {
      if (Object.keys(C).length > 24) { this._rayPT = {}; }
      rec = (this._rayPT[url] = { ready: false });
      const im = new Image();
      im.onload = () => { try { const c2 = document.createElement('canvas'); c2.width = im.width; c2.height = im.height; const g = c2.getContext('2d'); g.drawImage(im, 0, 0);
        rec.d = g.getImageData(0, 0, im.width, im.height).data; rec.w = im.width; rec.h = im.height; rec.ready = true; } catch (e) {} };
      im.src = url;
    }
    if (!rec.ready) return null;
    const v2 = this.bsBgV2On(Object.assign({}, this.BG_RAND_DEF, L.cfg));
    const mv = L.move || {};
    return { d: rec.d, w: rec.w, h: rec.h, ppt: v2 ? rec.w / 8 : 16, mx: (Number(mv.x) || 0) / 32, my: (Number(mv.y) || 0) / 32 };
  }
  bsRaySetRoom(k, v) {
    // Per-room first-person look setting (null / '' = back to normal).
    this.setState(s => { const rooms = s.rooms.slice(), r = Object.assign({}, rooms[s.roomIndex] || {});
      if (v == null || v === '' || v === 'color') delete r[k]; else r[k] = v; rooms[s.roomIndex] = r; return { rooms: rooms }; });
    clearTimeout(this._rayLookT); this._rayLookT = setTimeout(() => this.saveState(), 300);
  }
  bsRayLookUI() {
    // FPS - ROOM LOOK box (Map inspector, first-person rooms).
    const h = React.createElement, s = this.state, r = (s.rooms || [])[s.roomIndex] || {}, A = '#ff9d5c';
    const lab = (t, tip) => h('span', { title: tip, style: { flex: '0 0 auto', minWidth: '74px', fontSize: '8px', letterSpacing: '1px', color: '#8f93af', cursor: 'help' } }, t);
    const sel = (k, tip) => h('select', { value: r[k] || 'color', title: tip, onChange: (e) => this.bsRaySetRoom(k, e.target.value),
        style: { flex: 1, minWidth: 0, padding: '4px', background: '#20243b', color: '#e7e2f5', border: '1px solid #2b3150', borderRadius: '3px', fontSize: '9px', fontFamily: 'inherit' } },
      h('option', { value: 'color' }, 'Flat colour (above)'),
      h('option', { value: 'room' }, 'This room\u2019s RANDOM background'),
      h('optgroup', { label: 'Materials' }, (this.BG_MATERIALS || []).map(m => h('option', { key: m[0], value: 'mat:' + m[0] }, m[0].charAt(0) + m[0].slice(1).toLowerCase()))),
      (s.bgFloors || []).length ? h('optgroup', { label: 'My floors' }, (s.bgFloors || []).map(f => h('option', { key: f.id, value: 'fl:' + f.id }, f.name))) : null);
    const row = (kids) => h('div', { 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '7px' } }, kids);
    const fog = Math.max(4, Math.min(40, Number(r.rayFog) || 18)), fc = r.rayFogCol || '';
    return h('div', { 'data-ray-look': '1', 'data-secskip': '1', style: { marginTop: '14px', paddingTop: '10px', borderTop: '1px solid #5a3a1e' } },
      h('div', { 'data-secskip': '1', title: 'How this first-person room looks. Decor BELOW / ABOVE still paints over the floor / ceiling where you placed it.', style: { fontSize: '11px', letterSpacing: '1px', color: A, marginBottom: '10px', cursor: 'help' } }, '\u25c8 FPS \u00b7 ROOM LOOK'),
      row([lab('FLOOR LOOK', 'What the floor is made of. Materials and My Floors come from the floor maker (Map \u203a BACKGROUND \u203a RANDOM).'), sel('rayFloorLook', 'Floor look')]),
      row([lab('CEILING LOOK', 'What the ceiling is made of.'), sel('rayCeilLook', 'Ceiling look')]),
      h('div', { 'data-secskip': '1', style: { fontSize: '7px', letterSpacing: '1px', color: '#8f93af', margin: '4px 0 6px' } }, 'FOG COLOUR'),
      h('div', { 'data-secskip': '1', style: { display: 'grid', gridTemplateColumns: 'repeat(8,1fr)', gap: '5px', marginBottom: '9px' } }, this.RAY_FOG_COLS.map(q => {
        const on = fc === q[0];
        return h('button', { key: q[1], type: 'button', title: q[1], onClick: () => this.bsRaySetRoom('rayFogCol', q[0]),
          style: { height: '18px', borderRadius: '3px', cursor: 'pointer', background: q[2], border: '2px solid ' + (on ? A : '#2b3150'), boxShadow: on ? '0 0 8px rgba(255,157,92,0.6)' : 'none' } });
      })),
      row([lab('FOG DISTANCE', 'How far you can see before everything fades into the fog colour.'),
        h('input', { type: 'range', min: 4, max: 40, value: fog, onChange: (e) => this.bsRaySetRoom('rayFog', +e.target.value === 18 ? null : +e.target.value), style: { flex: 1, minWidth: 0, accentColor: A } }),
        h('span', { style: { flex: '0 0 auto', minWidth: '44px', textAlign: 'right', fontSize: '9px', color: '#e7e2f5' } }, fog + ' tiles')]));
  }
"""

FLOOR_OLD = "    const maxView = 18; // tiles before full fog\n    // ceiling + floor (flat, subtle vertical gradient toward the horizon) \u2014 colours are per-room\n    const _room = (this.state.rooms || [])[this.state.roomIndex] || {};\n    const ceilC = _room.rayCeil || '#12162b', floorC = _room.rayFloor || '#20243b';\n    const cg = ctx.createLinearGradient(0, 0, 0, half);\n    cg.addColorStop(0, this._shadeHex(ceilC, 0.5)); cg.addColorStop(1, ceilC);\n    ctx.fillStyle = cg; ctx.fillRect(0, 0, W, half);\n    const fg = ctx.createLinearGradient(0, half, 0, H);\n    fg.addColorStop(0, floorC); fg.addColorStop(1, this._shadeHex(floorC, 0.42));\n    ctx.fillStyle = fg; ctx.fillRect(0, half, W, H - half);\n    // ---- textured floor & ceiling from the decor layers: BELOW player = floor, ABOVE player = ceiling ----\n    const D = this.state.decorMap || [], DTm = this.state.decorTopMap || [];\n    const hasFloorTex = D.some(v => v > 0), hasCeilTex = DTm.some(v => v > 0);\n    if (hasFloorTex || hasCeilTex) {\n      if (!this._rayFC || this._rayFC.width !== W || this._rayFC.height !== H) {\n        this._rayFC = document.createElement('canvas'); this._rayFC.width = W; this._rayFC.height = H;\n        this._rayFCtx = this._rayFC.getContext('2d');\n        this._rayFImg = this._rayFCtx.createImageData(W, H);\n      }\n      const img = this._rayFImg, buf = img.data;\n      buf.fill(0);\n      const mcols = this.state.cols, mrows = this.state.rows;\n      const fposX = px / 32, fposY = py / 32;\n      const perpX = Math.cos(dir + Math.PI / 2), perpY = Math.sin(dir + Math.PI / 2);\n      const dxL = Math.cos(dir) - perpX * plane, dyL = Math.sin(dir) - perpY * plane;\n      const dxR = Math.cos(dir) + perpX * plane, dyR = Math.sin(dir) + perpY * plane;\n      // build 239: per-cell texture + rotation looked up once per frame, not once per pixel\n      const nCell = mcols * mrows, texF = new Array(nCell), rotF = new Uint8Array(nCell), texC = new Array(nCell), rotC = new Uint8Array(nCell);\n      for (let ci = 0; ci < nCell; ci++) {\n        const a1 = D[ci], a2 = DTm[ci];\n        if (a1) { texF[ci] = this.rayDecorTex(this.decorBase(a1) - 1) || null; rotF[ci] = this.decorRotOf(a1); }\n        if (a2) { texC[ci] = this.rayDecorTex(this.decorBase(a2) - 1) || null; rotC[ci] = this.decorRotOf(a2); }\n      }\n      for (let y = 0; y < H; y++) {\n        const isFloor = y > half;\n        const map = isFloor ? (hasFloorTex ? D : null) : (hasCeilTex ? DTm : null);\n        if (!map) continue;\n        const texA = isFloor ? texF : texC, rotA = isFloor ? rotF : rotC;\n        const p = isFloor ? (y - half) : (half - y);\n        if (p < 1) continue;\n        const rowDist = (H / 2) / p;   // build 240: camera height stays mid-screen when the view tilts\n        if (rowDist > maxView) continue;\n        let fx = fposX + rowDist * dxL, fy = fposY + rowDist * dyL;\n        const stx = rowDist * (dxR - dxL) / W, sty = rowDist * (dyR - dyL) / W;\n        let shade = Math.max(0.14, 1 - rowDist / maxView);\n        if (!isFloor) shade *= 0.8;\n        let o = y * W * 4;\n        const FS = W > 600 ? 2 : 1;   // build 239: half-res floor columns on wide views\n        for (let x = 0; x < W; x += FS, o += 4 * FS, fx += stx * FS, fy += sty * FS) {\n          if (fx < 0 || fy < 0) continue;\n          const cx2 = fx | 0, cy2 = fy | 0;\n          if (cx2 >= mcols || cy2 >= mrows) continue;\n          const ci = cy2 * mcols + cx2, tex = texA[ci]; if (!tex) continue;\n          const tn = tex.n || 16, tm = tn - 1;\n          let tx = ((fx - cx2) * tn) | 0, ty = ((fy - cy2) * tn) | 0;\n          const rot = rotA[ci];\n          if (rot === 1) { const t = tx; tx = tm - ty; ty = t; }\n          else if (rot === 2) { tx = tm - tx; ty = tm - ty; }\n          else if (rot === 3) { const t = tx; tx = ty; ty = tm - t; }\n          const ti = (ty * tn + tx) * 4;\n          const a = tex[ti + 3]; if (!a) continue;\n          const r0 = tex[ti] * shade, g0 = tex[ti + 1] * shade, b0 = tex[ti + 2] * shade;\n          buf[o] = r0; buf[o + 1] = g0; buf[o + 2] = b0; buf[o + 3] = a;\n          if (FS === 2 && x + 1 < W) { buf[o + 4] = r0; buf[o + 5] = g0; buf[o + 6] = b0; buf[o + 7] = a; }\n        }\n      }\n      this._rayFCtx.putImageData(img, 0, 0);\n      ctx.drawImage(this._rayFC, 0, 0);\n    }\n"

FLOOR_NEW = r"""    // build 241: per-room fog distance + colour (no colour set = the old fade to black)
    const _room = (this.state.rooms || [])[this.state.roomIndex] || {};
    const maxView = Math.max(4, Math.min(40, Number(_room.rayFog) || 18)); // tiles before full fog
    const fogOn = !!_room.rayFogCol, fogC = this.bsHex3(_room.rayFogCol || '#05060c'), fogK = fogOn ? fogC : [0, 0, 0];
    // ceiling + floor (flat, subtle vertical gradient toward the horizon) - colours are per-room
    const ceilC = _room.rayCeil || '#12162b', floorC = _room.rayFloor || '#20243b';
    const cg = ctx.createLinearGradient(0, 0, 0, half);
    cg.addColorStop(0, this._shadeHex(ceilC, 0.5)); cg.addColorStop(1, fogOn ? this.bsMixHex(ceilC, _room.rayFogCol, 0.6) : ceilC);
    ctx.fillStyle = cg; ctx.fillRect(0, 0, W, half);
    const fg = ctx.createLinearGradient(0, half, 0, H);
    fg.addColorStop(0, fogOn ? this.bsMixHex(floorC, _room.rayFogCol, 0.6) : floorC); fg.addColorStop(1, this._shadeHex(floorC, 0.42));
    ctx.fillStyle = fg; ctx.fillRect(0, half, W, H - half);
    // ---- textured floor & ceiling: LOOK art (build 241) under the decor layers (BELOW = floor, ABOVE = ceiling) ----
    const D = this.state.decorMap || [], DTm = this.state.decorTopMap || [];
    const hasFloorTex = D.some(v => v > 0), hasCeilTex = DTm.some(v => v > 0);
    const fT = this.bsRayPlaneTex(_room, 'floor'), cT = this.bsRayPlaneTex(_room, 'ceil');
    if (hasFloorTex || hasCeilTex || fT || cT) {
      if (!this._rayFC || this._rayFC.width !== W || this._rayFC.height !== H) {
        this._rayFC = document.createElement('canvas'); this._rayFC.width = W; this._rayFC.height = H;
        this._rayFCtx = this._rayFC.getContext('2d');
        this._rayFImg = this._rayFCtx.createImageData(W, H);
      }
      const img = this._rayFImg, buf = img.data;
      buf.fill(0);
      const mcols = this.state.cols, mrows = this.state.rows;
      const fposX = px / 32, fposY = py / 32;
      const perpX = Math.cos(dir + Math.PI / 2), perpY = Math.sin(dir + Math.PI / 2);
      const dxL = Math.cos(dir) - perpX * plane, dyL = Math.sin(dir) - perpY * plane;
      const dxR = Math.cos(dir) + perpX * plane, dyR = Math.sin(dir) + perpY * plane;
      // build 239: per-cell texture + rotation looked up once per frame, not once per pixel
      const nCell = mcols * mrows, texF = new Array(nCell), rotF = new Uint8Array(nCell), texC = new Array(nCell), rotC = new Uint8Array(nCell);
      for (let ci = 0; ci < nCell; ci++) {
        const a1 = D[ci], a2 = DTm[ci];
        if (a1) { texF[ci] = this.rayDecorTex(this.decorBase(a1) - 1) || null; rotF[ci] = this.decorRotOf(a1); }
        if (a2) { texC[ci] = this.rayDecorTex(this.decorBase(a2) - 1) || null; rotC[ci] = this.decorRotOf(a2); }
      }
      const tsec = performance.now() / 1000;
      for (let y = 0; y < H; y++) {
        const isFloor = y > half;
        const map = isFloor ? (hasFloorTex ? D : null) : (hasCeilTex ? DTm : null);
        const pt = isFloor ? fT : cT;
        if (!map && !pt) continue;
        const texA = isFloor ? texF : texC, rotA = isFloor ? rotF : rotC;
        const p = isFloor ? (y - half) : (half - y);
        if (p < 1) continue;
        const rowDist = (H / 2) / p;   // build 240: camera height stays mid-screen when the view tilts
        if (rowDist > maxView) continue;
        let fx = fposX + rowDist * dxL, fy = fposY + rowDist * dyL;
        const stx = rowDist * (dxR - dxL) / W, sty = rowDist * (dyR - dyL) / W;
        let shade = Math.max(0.14, 1 - rowDist / maxView);
        if (!isFloor) shade *= 0.8;
        const fr = fogK[0] * (1 - shade), fgn = fogK[1] * (1 - shade), fb = fogK[2] * (1 - shade);
        const ou = pt ? tsec * pt.mx : 0, ov = pt ? tsec * pt.my : 0;   // flowing water / lava
        let o = y * W * 4;
        const FS = W > 600 ? 2 : 1;   // build 239: half-res floor columns on wide views
        for (let x = 0; x < W; x += FS, o += 4 * FS, fx += stx * FS, fy += sty * FS) {
          if (fx < 0 || fy < 0) continue;
          const cx2 = fx | 0, cy2 = fy | 0;
          if (cx2 >= mcols || cy2 >= mrows) continue;
          const ci = cy2 * mcols + cx2, tex = texA[ci];
          let r0 = 0, g0 = 0, b0 = 0, a = 0;
          if (tex) {
            const tn = tex.n || 16, tm = tn - 1;
            let tx = ((fx - cx2) * tn) | 0, ty = ((fy - cy2) * tn) | 0;
            const rot = rotA[ci];
            if (rot === 1) { const t = tx; tx = tm - ty; ty = t; }
            else if (rot === 2) { tx = tm - tx; ty = tm - ty; }
            else if (rot === 3) { const t = tx; tx = ty; ty = tm - t; }
            const ti = (ty * tn + tx) * 4;
            a = tex[ti + 3]; if (a) { r0 = tex[ti]; g0 = tex[ti + 1]; b0 = tex[ti + 2]; }
          }
          if (!a) {
            if (!pt) continue;
            let u = ((fx + ou) * pt.ppt) | 0, v = ((fy + ov) * pt.ppt) | 0;
            u %= pt.w; if (u < 0) u += pt.w; v %= pt.h; if (v < 0) v += pt.h;
            const pi = (v * pt.w + u) * 4; r0 = pt.d[pi]; g0 = pt.d[pi + 1]; b0 = pt.d[pi + 2]; a = 255;
          }
          r0 = r0 * shade + fr; g0 = g0 * shade + fgn; b0 = b0 * shade + fb;
          buf[o] = r0; buf[o + 1] = g0; buf[o + 2] = b0; buf[o + 3] = a;
          if (FS === 2 && x + 1 < W) { buf[o + 4] = r0; buf[o + 5] = g0; buf[o + 6] = b0; buf[o + 7] = a; }
        }
      }
      this._rayFCtx.putImageData(img, 0, 0);
      ctx.drawImage(this._rayFC, 0, 0);
    }
"""

SELF_TEST = r"""      // Build 241: first-person room looks - colour mixing, look sources, flat colour = no texture.
      {
        const r = [this.bsMixHex('#000000', '#ffffff', 0.5) === '#808080', this.bsHex3('#ff0010').join() === '255,0,16',
          this.bsRayLookCfg('color') === null, !!this.bsRayLookCfg('mat:LAVA') && this.bsRayLookCfg('mat:LAVA').move.x === 5,
          this.bsRayPlaneTex({}, 'floor') === null, ['rayFloorLook', 'rayCeilLook', 'rayFog', 'rayFogCol'].every(k => this.constructor.ROOM_XKEYS.indexOf(k) >= 0),
          typeof this.bsRayLookUI() === 'object'];
        ok('first-person room looks: fog colour, floor-maker floors', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.20.0', color: '#ff9d5c', rows: [
          ['First-person floors & ceilings', 'Map \u203a FPS \u00b7 ROOM LOOK: make the floor or ceiling any floor-maker MATERIAL, a MY FLOORS slot or the room\u2019s RANDOM background. Lava and water flow under your feet.'],
          ['Fog', 'Per-room FOG COLOUR (night, purple, toxic, blood, mist, dust, deep sea) and FOG DISTANCE. Walls, floors and now enemies & pickups fade into it.']
        ] },
"""

# Billboards fade with distance: toward black (brightness) in the normal dark fog, and toward the fog
# colour in a coloured fog (tinted on a scratch canvas, so a white mist does not turn sprites black).
SPR_OLD = "        if (s2.fx) ctx.filter = s2.fx;   // build 239: hit flash / frozen tint\n        try { ctx.drawImage(rec.img, left - ex, top - ey, dw + 2 * ex, dh + 2 * ey); } catch (e) { rec.img = null; }\n        ctx.filter = 'none';\n"
SPR_NEW = r"""        const _sh = Math.max(0.14, 1 - pd / maxView);   // build 241: sprites fade into the fog too
        if (fogOn && _sh < 0.85) {
          const tw = Math.max(1, Math.round(dw + 2 * ex)), th = Math.max(1, Math.round(dh + 2 * ey));
          const tc = this._rayTint || (this._rayTint = document.createElement('canvas'));
          if (tc.width < tw) tc.width = tw; if (tc.height < th) tc.height = th;
          const tg = tc.getContext('2d');
          tg.globalCompositeOperation = 'source-over'; tg.globalAlpha = 1; tg.clearRect(0, 0, tw, th);
          if (s2.fx) tg.filter = s2.fx;
          try { tg.drawImage(rec.img, 0, 0, tw, th); } catch (e) { rec.img = null; }
          tg.filter = 'none'; tg.globalCompositeOperation = 'source-atop'; tg.globalAlpha = 1 - _sh;
          tg.fillStyle = 'rgb(' + fogC[0] + ',' + fogC[1] + ',' + fogC[2] + ')'; tg.fillRect(0, 0, tw, th);
          tg.globalAlpha = 1; tg.globalCompositeOperation = 'source-over';
          ctx.drawImage(tc, 0, 0, tw, th, left - ex, top - ey, tw, th);
        } else {
          const _f = ((s2.fx || '') + (_sh < 0.97 ? ' brightness(' + _sh.toFixed(2) + ')' : '')).trim();   // build 239 hit flash + distance fade
          if (_f) ctx.filter = _f;
          try { ctx.drawImage(rec.img, left - ex, top - ey, dw + 2 * ex, dh + 2 * ey); } catch (e) { rec.img = null; }
          ctx.filter = 'none';
        }
"""

PATCHES = [
    ("  bsFpsCfg() {\n", CODE + "  bsFpsCfg() {\n"),
    (FLOOR_OLD, FLOOR_NEW),
    # walls fade into the fog colour
    ("          if (dark > 0.02) { ctx.fillStyle = 'rgba(5,6,12,' + dark.toFixed(3) + ')'; ctx.fillRect(sx, half - lineH / 2, 1, lineH); }\n",
     "          if (dark > 0.02) { ctx.fillStyle = 'rgba(' + fogC[0] + ',' + fogC[1] + ',' + fogC[2] + ',' + dark.toFixed(3) + ')'; ctx.fillRect(sx, half - lineH / 2, 1, lineH); }   // build 241: fog colour\n"),
    ("        ctx.fillStyle = 'rgb(' + Math.round(c[0] * shade) + ',' + Math.round(c[1] * shade) + ',' + Math.round(c[2] * shade) + ')';\n",
     "        ctx.fillStyle = 'rgb(' + Math.round(c[0] * shade + fogK[0] * (1 - shade)) + ',' + Math.round(c[1] * shade + fogK[1] * (1 - shade)) + ',' + Math.round(c[2] * shade + fogK[2] * (1 - shade)) + ')';   // build 241\n"),
    # sprites fade with distance too
    (SPR_OLD, SPR_NEW),
    # room keys survive backups
    ("static ROOM_XKEYS = ['rayCeil','rayFloor',", "static ROOM_XKEYS = ['rayCeil','rayFloor','rayFloorLook','rayCeilLook','rayFog','rayFogCol',"),
    # UI in the FPS card
    ("                {{ fpsCfgEl }}\n", "                {{ rayLookEl }}\n                {{ fpsCfgEl }}\n"),
    ("      fpsCfgEl: roomMode === 'raycast' ? this.bsFpsCfgUI() : null,\n",
     "      fpsCfgEl: roomMode === 'raycast' ? this.bsFpsCfgUI() : null,\n      rayLookEl: roomMode === 'raycast' ? this.bsRayLookUI() : null,\n"),
    # the template shows it off
    ("      r.mode = 'raycast';\n", "      r.mode = 'raycast';\n      r.rayFloorLook = 'mat:STONE TILES'; r.rayCeilLook = 'mat:METAL'; r.rayFog = 15;   // build 241\n"),
    # manual
    ("          ['Mouse look', 'Click the view",
     "          ['Room look', 'FPS \\u00b7 ROOM LOOK: floor and ceiling from the floor maker (materials, My Floors, the room\\u2019s RANDOM background) \\u2014 lava and water flow \\u2014 plus FOG COLOUR and FOG DISTANCE per room.'],\n"
     "          ['Mouse look', 'Click the view"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 241 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.19.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.19.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 240 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 241 bundle")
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
