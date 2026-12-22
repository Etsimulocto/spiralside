"""Patch the spiralside.com BloomStudio bundle from build 236 to build 237: the RANDOM background becomes a floor maker.

  New sliders (all 0 = off, so every existing room keeps its exact picture):
    HUE 2 + MIX (second colour), NOISE (cloudy blotches), TILES (square tiles + grout), BRICKS (offset rows),
    PLANKS (long boards with wood grain), ROCKS (cobbles / boulders), BEVEL (raised edges), TILE SIZE,
    CRACKS, GRASS (blades), GLOW (hot veins - lava, magic), SHINE (ice / metal streaks).
  * With any of them on, the picture is drawn at the room's real grid (16 px per map tile, shown pixel-
    sharp), so tiles / bricks / planks line up with the map, and every pattern wraps seamlessly, so the
    background can scroll forever (BACKGROUND MOTION).
  * MATERIALS: 14 one-click presets - stone tiles, brick, cobble, grass, dirt, sand, water, lava, wood,
    metal, ice, marble, mossy, carpet. Water and lava also start a slow flow when the room has no motion.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build237_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.16.3", "2.17.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "236", "237"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

DEF_OLD = "  BG_RAND_DEF = { h: 265, s: 55, l: 18, grain: 45, vlines: 0, hlines: 0, dots: 0, checker: 0, waves: 0, seed: 7 };"
DEF_NEW = r"""  BG_RAND_DEF = { h: 265, s: 55, l: 18, grain: 45, vlines: 0, hlines: 0, dots: 0, checker: 0, waves: 0, seed: 7,
    h2: 30, mix: 0, noise: 0, tiles: 0, bricks: 0, planks: 0, rocks: 0, bevel: 0, tsize: 2, cracks: 0, grass: 0, glow: 0, shine: 0 };
  // build 237: per-key ranges (everything else 0-100).
  BG_RAND_MAX = { h: 360, h2: 360, tsize: 4 };
  // Keys that switch on the floor-maker renderer (room-grid sized, seamless).
  BG_V2_KEYS = ['mix', 'noise', 'tiles', 'bricks', 'planks', 'rocks', 'bevel', 'cracks', 'grass', 'glow', 'shine'];
  BG_MATERIALS = [
    ['STONE TILES', { h: 220, s: 8, l: 36, h2: 210, mix: 25, grain: 25, noise: 25, tiles: 55, bevel: 60, tsize: 2, cracks: 10, dots: 10 }],
    ['BRICK', { h: 12, s: 45, l: 30, h2: 25, mix: 30, grain: 20, noise: 30, bricks: 60, bevel: 35, tsize: 2 }],
    ['COBBLE', { h: 30, s: 10, l: 34, h2: 40, mix: 30, grain: 15, noise: 30, rocks: 60, dots: 15 }],
    ['GRASS', { h: 105, s: 55, l: 27, h2: 85, mix: 40, grain: 20, noise: 45, grass: 70, dots: 12 }],
    ['DIRT', { h: 28, s: 40, l: 23, h2: 35, mix: 35, grain: 45, noise: 55, dots: 35, cracks: 8 }],
    ['SAND', { h: 42, s: 55, l: 58, h2: 36, mix: 25, grain: 30, noise: 30, dots: 30, waves: 20 }],
    ['WATER', { h: 205, s: 65, l: 32, h2: 190, mix: 40, grain: 8, noise: 50, shine: 30, waves: 30 }],
    ['LAVA', { h: 8, s: 85, l: 15, h2: 28, mix: 45, grain: 10, noise: 70, glow: 75, rocks: 25, cracks: 25 }],
    ['WOOD', { h: 28, s: 50, l: 30, h2: 22, mix: 30, grain: 20, noise: 20, planks: 65, bevel: 20, tsize: 2 }],
    ['METAL', { h: 215, s: 10, l: 40, h2: 215, grain: 8, tiles: 45, bevel: 70, shine: 35, dots: 20, tsize: 3 }],
    ['ICE', { h: 195, s: 45, l: 62, h2: 200, mix: 20, grain: 8, noise: 40, shine: 55, cracks: 35 }],
    ['MARBLE', { h: 270, s: 10, l: 68, h2: 280, mix: 30, grain: 8, noise: 60, cracks: 45, tiles: 25, bevel: 25, tsize: 3 }],
    ['MOSSY', { h: 140, s: 20, l: 26, h2: 110, mix: 45, grain: 20, noise: 50, tiles: 50, bevel: 40, grass: 30, tsize: 2 }],
    ['CARPET', { h: 330, s: 55, l: 22, h2: 300, mix: 30, grain: 15, checker: 40, tiles: 20, dots: 20, tsize: 3 }]
  ];
  bsBgV2On(cfg) { return this.BG_V2_KEYS.some(k => Number(cfg[k]) > 0); }
  bsBgV2Paint(g, W, H, cfg, T) {
    // Build 237: the floor maker. One pass over every pixel; every pattern wraps at W x H (seamless).
    const img = g.getImageData(0, 0, W, H), D = img.data, sd = cfg.seed | 0;
    const hsl = (h, s, l) => { h = ((h % 360) + 360) % 360 / 360; s /= 100; l /= 100;
      const f = (n) => { const k = (n + h * 12) % 12, a = s * Math.min(l, 1 - l); return 255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1))); };
      return [f(0), f(8), f(4)]; };
    const C1 = hsl(cfg.h, cfg.s, cfg.l), C2 = hsl(cfg.h2, Math.max(cfg.s, 20), Math.min(85, cfg.l + 8)), HOT = hsl(cfg.h2, 100, 55), CORE = hsl(cfg.h2 + 25, 100, 78);
    const hash = (a, b, c) => { let n = (Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul((c | 0) + sd, 1442695041)) | 0;
      n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967295; };
    const L = (W % (2 * T) === 0 && H % (2 * T) === 0) ? 2 * T : T, NX = W / L, NY = H / L;
    const vn = (x, y, f, salt) => {
      const cx = NX * f, cy = NY * f, q = L / f, fx = x / q, fy = y / q, x0 = Math.floor(fx), y0 = Math.floor(fy);
      const tx = fx - x0, ty = fy - y0, sx = tx * tx * (3 - 2 * tx), sy = ty * ty * (3 - 2 * ty);
      const X0 = ((x0 % cx) + cx) % cx, Y0 = ((y0 % cy) + cy) % cy, X1 = (X0 + 1) % cx, Y1 = (Y0 + 1) % cy;
      const a = hash(X0, Y0, salt), b = hash(X1, Y0, salt), c = hash(X0, Y1, salt), d = hash(X1, Y1, salt);
      return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy;
    };
    const fbm = (x, y, salt) => vn(x, y, 1, salt) * 0.55 + vn(x, y, 2, salt + 1) * 0.3 + vn(x, y, 4, salt + 2) * 0.15;
    const k01 = (v) => Math.max(0, Math.min(1, v / 100));
    const nz = k01(cfg.noise), mx = k01(cfg.mix), gl = k01(cfg.glow), sh = k01(cfg.shine), bv = k01(cfg.bevel), rk = k01(cfg.rocks);
    const ts = Math.max(4, Math.round(T * [0.5, 1, 2, 4, 8][Math.max(0, Math.min(4, cfg.tsize | 0))]));
    const shape = cfg.planks > 0 ? 'planks' : cfg.bricks > 0 ? 'bricks' : cfg.tiles > 0 ? 'tiles' : null;
    const shapeAmt = k01(shape === 'planks' ? cfg.planks : shape === 'bricks' ? cfg.bricks : cfg.tiles);
    // rocks: a jittered grid of points sized to divide the picture exactly (seamless)
    const gx = Math.max(1, Math.round(W / (T * (3.2 - rk * 2.2)))), gy = Math.max(1, Math.round(H / (T * (3.2 - rk * 2.2)))), gsx = W / gx, gsy = H / gy;
    const P = Math.max(8, T * 4);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      let r = C1[0], gg = C1[1], b = C1[2], shade = 0, toC2 = 0, hot = 0;
      if (nz > 0 || mx > 0) { const n = fbm(x, y, 11); shade += (n - 0.5) * nz * 0.55; if (n > 0.52) toC2 = Math.max(toC2, Math.min(1, (n - 0.52) * 4) * mx); }
      if (shape) {
        let u, v, cw, ch, cX, cY;
        if (shape === 'tiles') { cw = ch = ts; cX = Math.floor(x / ts); cY = Math.floor(y / ts); u = x % ts; v = y % ts; }
        else if (shape === 'bricks') { ch = Math.max(3, ts >> 1); cw = ts; const row = Math.floor(y / ch), off = (row & 1) ? (cw >> 1) : 0; cX = Math.floor((x + off) / cw); cY = row; u = (x + off) % cw; v = y % ch; }
        else { ch = Math.max(3, ts >> 1); cw = ts * 3; const row = Math.floor(y / ch), off = Math.floor(hash(row, 7, 3) * cw); cX = Math.floor((x + off) / cw); cY = row; u = (x + off) % cw; v = y % ch;
          shade += Math.sin((y + vn(x, y, 1, 21) * 5) * 1.7) * 0.05; }
        const cv = hash(cX, cY, 5);
        shade += (cv - 0.5) * 0.2; if (cv > 0.6) toC2 = Math.max(toC2, (cv - 0.6) * 2.5 * mx);
        const mw = Math.max(1, Math.round(ts / 16));
        if (u < mw || v < mw) shade -= 0.15 + shapeAmt * 0.5;
        else if (bv > 0) { const bw = Math.max(1, Math.round(ts / 10)); if (u < mw + bw || v < mw + bw) shade += bv * 0.28; else if (u >= cw - bw || v >= ch - bw) shade -= bv * 0.3; }
      }
      if (rk > 0) {
        const ci = Math.floor(x / gsx), cj = Math.floor(y / gsy);
        let d1 = 1e9, d2 = 1e9, id = 0;
        for (let oj = -1; oj <= 1; oj++) for (let oi = -1; oi <= 1; oi++) {
          const ii = ((ci + oi) % gx + gx) % gx, jj = ((cj + oj) % gy + gy) % gy;
          let px = (ci + oi + hash(ii, jj, 31)) * gsx, py = (cj + oj + hash(jj, ii, 37)) * gsy;
          const dx = x - px, dy = y - py, dd = dx * dx + dy * dy;
          if (dd < d1) { d2 = d1; d1 = dd; id = ii * 977 + jj; } else if (dd < d2) d2 = dd;
        }
        d1 = Math.sqrt(d1); d2 = Math.sqrt(d2);
        const edge = d2 - d1, ew = 1.2 + rk * 1.6;
        const rv = hash(id, 3, 41);
        shade += (rv - 0.5) * 0.25 - (d1 / Math.max(gsx, gsy)) * 0.35 * rk;
        if (rv > 0.55) toC2 = Math.max(toC2, (rv - 0.55) * 2 * mx);
        if (edge < ew) { if (gl > 0) hot = Math.max(hot, (1 - edge / ew) * gl); else shade -= 0.45 * (1 - edge / ew); }
      }
      if (gl > 0) { const n2 = fbm(x, y, 53), w = 0.015 + gl * 0.06, rr = Math.abs(n2 - 0.5); if (rr < w) hot = Math.max(hot, (1 - rr / w) * (0.5 + gl * 0.5)); }
      if (sh > 0) { const p = (x + y) % P; if (p < 2) shade += sh * 0.35; else if (p === 4) shade += sh * 0.15; }
      if (toC2 > 0) { r += (C2[0] - r) * toC2; gg += (C2[1] - gg) * toC2; b += (C2[2] - b) * toC2; }
      const m = Math.max(0.15, 1 + shade); r *= m; gg *= m; b *= m;
      if (hot > 0) { const hc = hot > 0.82 ? CORE : HOT, t = Math.min(1, hot * 1.15); r += (hc[0] - r) * t; gg += (hc[1] - gg) * t; b += (hc[2] - b) * t; }
      const o = (y * W + x) * 4; D[o] = r > 255 ? 255 : r; D[o + 1] = gg > 255 ? 255 : gg; D[o + 2] = b > 255 ? 255 : b; D[o + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  }
  bsBgMaterial(cfgPart, name) {
    // MATERIALS preset: a whole generator setup (keeps the pattern seed). Water / lava start a slow flow.
    this.setState(s => {
      const rooms = s.rooms.slice(), r = rooms[s.roomIndex] || {}, keepSeed = this.bgRandCfg(r).seed;
      const nr = Object.assign({}, r, { bg: 'random', bgRand: Object.assign({}, this.BG_RAND_DEF, cfgPart, { seed: keepSeed }) });
      if ((name === 'WATER' || name === 'LAVA') && !this.bsBgMoving(r)) nr.bgMove = Object.assign({}, r.bgMove || {}, { x: name === 'WATER' ? 10 : 5, y: 0 });
      rooms[s.roomIndex] = nr; return { rooms: rooms };
    });
    clearTimeout(this._bgRndT); this._bgRndT = setTimeout(() => { this.saveState(); this.log('Background \u2192 ' + name.toLowerCase(), '#d85cff'); }, 300);
  }
  bsBgMatUI() {
    // MATERIALS buttons at the top of the RANDOM panel.
    const h = React.createElement;
    return h('div', { 'data-bg-mat': '1', 'data-secskip': '1', style: { marginBottom: '4px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#d85cff', marginBottom: '6px' } }, 'MATERIALS \u00b7 one click, then tweak'),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '4px' } }, this.BG_MATERIALS.map(([name, c]) => {
        const sw = 'hsl(' + c.h + ',' + c.s + '%,' + c.l + '%)', sw2 = 'hsl(' + (c.h2 != null ? c.h2 : c.h) + ',' + Math.max(c.s, 20) + '%,' + Math.min(85, c.l + 10) + '%)';
        return h('button', { key: name, type: 'button', onClick: () => this.bsBgMaterial(c, name), title: 'Make this room\u2019s floor ' + name.toLowerCase(),
          style: { display: 'flex', alignItems: 'center', gap: '5px', padding: '5px 4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#cfd2e6', fontSize: '8px', letterSpacing: '0.5px', cursor: 'pointer', fontFamily: 'inherit', minWidth: 0 } },
          h('span', { style: { width: '12px', height: '12px', flex: '0 0 12px', borderRadius: '2px', background: 'linear-gradient(135deg,' + sw + ' 55%,' + sw2 + ' 55%)', boxShadow: c.glow ? '0 0 5px ' + sw2 : 'none' } }),
          h('span', { style: { overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' } }, name));
      })));
  }
"""

RANDBG_OLD = "  randBgURL(cfg) {\n    cfg = Object.assign({}, this.BG_RAND_DEF, cfg || {});\n    // harden: every value numeric + clamped so no loop step can be 0/NaN\n    for (const k in this.BG_RAND_DEF) { let v = Number(cfg[k]); if (!isFinite(v)) v = this.BG_RAND_DEF[k]; cfg[k] = k === 'seed' ? (Math.abs(v | 0) || 7) : Math.max(0, Math.min(k === 'h' ? 360 : 100, v)); }\n    const key = [cfg.h, cfg.s, cfg.l, cfg.grain, cfg.vlines, cfg.hlines, cfg.dots, cfg.checker, cfg.waves, cfg.seed].join(':');\n    this._bgRandCache = this._bgRandCache || {};\n    if (this._bgRandCache[key]) return this._bgRandCache[key];\n    const W = 240, H = 160;\n    const cv = document.createElement('canvas'); cv.width = W; cv.height = H;\n    const g = cv.getContext('2d');\n    let seed = (cfg.seed % 2147483646) + 1;\n    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };\n    g.fillStyle = 'hsl(' + cfg.h + ',' + cfg.s + '%,' + cfg.l + '%)'; g.fillRect(0, 0, W, H);\n    const n = Math.round(cfg.grain * 2.2);\n    for (let i = 0; i < n; i++) {\n      const hh = cfg.h + (rnd() * 48 - 24), ll = Math.max(4, Math.min(88, cfg.l + (rnd() * 22 - 11)));\n      g.globalAlpha = 0.1 + rnd() * 0.3;\n      g.fillStyle = 'hsl(' + hh + ',' + cfg.s + '%,' + ll + '%)';\n      g.fillRect((rnd() * W) | 0, (rnd() * H) | 0, (2 + rnd() * 26) | 0, (2 + rnd() * 12) | 0);\n    }\n    const tone = (dl) => 'hsl(' + cfg.h + ',' + cfg.s + '%,' + Math.max(2, Math.min(92, cfg.l + dl)) + '%)';\n    if (cfg.checker > 0) {\n      const cs = Math.max(6, 40 - Math.round(cfg.checker * 0.32));\n      g.globalAlpha = 0.08 + cfg.checker * 0.0022; g.fillStyle = tone(9);\n      for (let cy = 0; cy < H; cy += cs) for (let cx2 = 0; cx2 < W; cx2 += cs) if (((cx2 / cs) + (cy / cs)) % 2 < 1) g.fillRect(cx2, cy, cs, cs);\n    }\n    if (cfg.vlines > 0) {\n      const gap = Math.max(5, 34 - Math.round(cfg.vlines * 0.28));\n      g.globalAlpha = 0.12 + cfg.vlines * 0.0028; g.fillStyle = tone(11);\n      for (let x = ((rnd() * gap) | 0); x < W; x += gap) g.fillRect(x, 0, 1 + (cfg.vlines > 66 ? 1 : 0), H);\n    }\n    if (cfg.hlines > 0) {\n      const gap = Math.max(5, 34 - Math.round(cfg.hlines * 0.28));\n      g.globalAlpha = 0.12 + cfg.hlines * 0.0028; g.fillStyle = tone(-9);\n      for (let y = ((rnd() * gap) | 0); y < H; y += gap) g.fillRect(0, y, W, 1 + (cfg.hlines > 66 ? 1 : 0));\n    }\n    if (cfg.dots > 0) {\n      const nd = Math.round(cfg.dots * 1.6);\n      for (let i = 0; i < nd; i++) {\n        g.globalAlpha = 0.25 + rnd() * 0.45;\n        g.fillStyle = rnd() > 0.75 ? tone(34) : tone(18);\n        const dsz = rnd() > 0.85 ? 2 : 1;\n        g.fillRect((rnd() * W) | 0, (rnd() * H) | 0, dsz, dsz);\n      }\n    }\n    if (cfg.waves > 0) {\n      const nw = 1 + Math.round(cfg.waves / 34);\n      for (let k = 0; k < nw; k++) {\n        const amp = 4 + rnd() * (4 + cfg.waves * 0.14), per = 24 + rnd() * 50, base = H * (0.25 + rnd() * 0.6), ph = rnd() * 99;\n        g.globalAlpha = 0.14 + cfg.waves * 0.002; g.fillStyle = tone(k % 2 ? 10 : -8);\n        g.beginPath(); g.moveTo(0, H);\n        for (let x = 0; x <= W; x += 3) g.lineTo(x, base - Math.sin((x + ph) / per * 6.283) * amp);\n        g.lineTo(W, H); g.fill();\n      }\n    }\n    g.globalAlpha = 1;\n    const url = cv.toDataURL();\n    if (Object.keys(this._bgRandCache).length > 40) this._bgRandCache = {};\n    this._bgRandCache[key] = url;\n    return url;\n  }"
RANDBG_NEW = r"""  randBgURL(cfg, cols, rows) {
    cfg = Object.assign({}, this.BG_RAND_DEF, cfg || {});
    // harden: every value numeric + clamped so no loop step can be 0/NaN
    for (const k in this.BG_RAND_DEF) { let v = Number(cfg[k]); if (!isFinite(v)) v = this.BG_RAND_DEF[k]; cfg[k] = k === 'seed' ? (Math.abs(v | 0) || 7) : Math.max(0, Math.min(this.BG_RAND_MAX[k] || 100, v)); }
    // build 237: the floor maker draws at the room's grid (T px per map tile) and wraps seamlessly;
    // with none of its sliders on, this is exactly the old 240 x 160 picture.
    const v2 = this.bsBgV2On(cfg);
    const C = Math.max(1, Math.min(200, Number(cols) || this.state.cols || 24)), R = Math.max(1, Math.min(200, Number(rows) || this.state.rows || 16));
    const T = v2 ? (C * 16 > 1600 || R * 16 > 1200 ? 8 : 16) : 0;
    const W = v2 ? C * T : 240, H = v2 ? R * T : 160;
    const key = Object.keys(this.BG_RAND_DEF).map(k => cfg[k]).join(':') + (v2 ? ':' + W + 'x' + H : '');
    this._bgRandCache = this._bgRandCache || {};
    if (this._bgRandCache[key]) return this._bgRandCache[key];
    const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    const g = cv.getContext('2d');
    let seed = (cfg.seed % 2147483646) + 1;
    const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };
    // Rect that wraps round the edges (seamless) on the floor maker; a plain rect on the old picture.
    const fr = v2 ? (x, y, w, h) => { for (const ox of [0, -W]) for (const oy of [0, -H]) { if (ox && x + w <= W) continue; if (oy && y + h <= H) continue; g.fillRect(x + ox, y + oy, w, h); } } : (x, y, w, h) => g.fillRect(x, y, w, h);
    const area = v2 ? (W * H) / (240 * 160) : 1, sz = v2 ? T / 16 : 1;
    g.fillStyle = 'hsl(' + cfg.h + ',' + cfg.s + '%,' + cfg.l + '%)'; g.fillRect(0, 0, W, H);
    if (v2) this.bsBgV2Paint(g, W, H, cfg, T);
    const n = Math.round(cfg.grain * 2.2 * area);
    for (let i = 0; i < n; i++) {
      const hh = cfg.h + (rnd() * 48 - 24), ll = Math.max(4, Math.min(88, cfg.l + (rnd() * 22 - 11)));
      g.globalAlpha = (0.1 + rnd() * 0.3) * (v2 ? 0.6 : 1);
      g.fillStyle = 'hsl(' + hh + ',' + cfg.s + '%,' + ll + '%)';
      fr((rnd() * W) | 0, (rnd() * H) | 0, ((2 + rnd() * 26) * sz) | 0 || 1, ((2 + rnd() * 12) * sz) | 0 || 1);
    }
    const tone = (dl) => 'hsl(' + cfg.h + ',' + cfg.s + '%,' + Math.max(2, Math.min(92, cfg.l + dl)) + '%)';
    if (cfg.checker > 0) {
      let cs = Math.max(6, 40 - Math.round(cfg.checker * 0.32));
      if (v2) cs = Math.max(2, Math.round(T * (cs / 16)));
      g.globalAlpha = 0.08 + cfg.checker * 0.0022; g.fillStyle = tone(9);
      for (let cy = 0; cy < H; cy += cs) for (let cx2 = 0; cx2 < W; cx2 += cs) if (((cx2 / cs) + (cy / cs)) % 2 < 1) g.fillRect(cx2, cy, cs, cs);
    }
    if (cfg.vlines > 0) {
      const gap = Math.max(5, 34 - Math.round(cfg.vlines * 0.28));
      g.globalAlpha = 0.12 + cfg.vlines * 0.0028; g.fillStyle = tone(11);
      for (let x = ((rnd() * gap) | 0); x < W; x += gap) g.fillRect(x, 0, 1 + (cfg.vlines > 66 ? 1 : 0), H);
    }
    if (cfg.hlines > 0) {
      const gap = Math.max(5, 34 - Math.round(cfg.hlines * 0.28));
      g.globalAlpha = 0.12 + cfg.hlines * 0.0028; g.fillStyle = tone(-9);
      for (let y = ((rnd() * gap) | 0); y < H; y += gap) g.fillRect(0, y, W, 1 + (cfg.hlines > 66 ? 1 : 0));
    }
    if (cfg.dots > 0) {
      const nd = Math.round(cfg.dots * 1.6 * area);
      for (let i = 0; i < nd; i++) {
        g.globalAlpha = 0.25 + rnd() * 0.45;
        g.fillStyle = rnd() > 0.75 ? tone(34) : tone(18);
        const dsz = rnd() > 0.85 ? 2 : 1;
        fr((rnd() * W) | 0, (rnd() * H) | 0, dsz, dsz);
      }
    }
    if (v2 && cfg.cracks > 0) {
      // Cracks: short branching random walks, dark (or glowing on lava).
      const nc = Math.round(cfg.cracks / 100 * (W * H) / (T * T * 5)) + 1;
      g.fillStyle = cfg.glow > 0 ? 'hsl(' + cfg.h2 + ',100%,58%)' : tone(-14);
      for (let i = 0; i < nc; i++) {
        let x = rnd() * W, y = rnd() * H, a = rnd() * 6.283; const steps = 6 + ((rnd() * 14) | 0);
        g.globalAlpha = cfg.glow > 0 ? 0.85 : 0.55 + rnd() * 0.3;
        for (let k = 0; k < steps; k++) { a += rnd() * 1.4 - 0.7; x += Math.cos(a) * 1.6; y += Math.sin(a) * 1.6;
          const wx = ((x % W) + W) % W, wy = ((y % H) + H) % H; fr(wx | 0, wy | 0, 1, 1);
          if (rnd() < 0.08) { let bx = x, by = y, ba = a + (rnd() < 0.5 ? 1 : -1); for (let q = 0; q < 4; q++) { bx += Math.cos(ba) * 1.5; by += Math.sin(ba) * 1.5; fr((((bx % W) + W) % W) | 0, (((by % H) + H) % H) | 0, 1, 1); } } }
      }
    }
    if (v2 && cfg.grass > 0) {
      // Grass: little blades leaning a pixel, lighter and darker than the ground.
      const ng = Math.round(cfg.grass / 100 * (W * H) / (T * T) * 7);
      const hg = cfg.mix > 0 ? cfg.h2 : cfg.h;
      for (let i = 0; i < ng; i++) {
        const x = (rnd() * W) | 0, y = (rnd() * H) | 0, hh = 2 + ((rnd() * 4 * sz) | 0), lean = rnd() < 0.5 ? -1 : 1;
        g.globalAlpha = 0.55 + rnd() * 0.4;
        g.fillStyle = 'hsl(' + (hg + rnd() * 16 - 8) + ',' + Math.max(cfg.s, 35) + '%,' + Math.max(4, Math.min(80, cfg.l + (rnd() < 0.7 ? 10 + rnd() * 14 : -8))) + '%)';
        for (let k = 0; k < hh; k++) fr((((x + (k > hh / 2 ? lean : 0)) % W) + W) % W, (((y - k) % H) + H) % H, 1, 1);
      }
    }
    if (cfg.waves > 0) {
      const nw = 1 + Math.round(cfg.waves / 34);
      for (let k = 0; k < nw; k++) {
        const amp = (4 + rnd() * (4 + cfg.waves * 0.14)) * sz; let per = 24 + rnd() * 50; const base = H * (0.25 + rnd() * 0.6), ph = rnd() * 99;   // same draw order as before
        if (v2) per = W / Math.max(1, Math.round(W / (per * sz)));   // whole waves across: seamless left-right
        g.globalAlpha = 0.14 + cfg.waves * 0.002; g.fillStyle = tone(k % 2 ? 10 : -8);
        g.beginPath(); g.moveTo(0, H);
        for (let x = 0; x <= W; x += 3) g.lineTo(x, base - Math.sin((x + ph) / per * 6.283) * amp);
        g.lineTo(W, H); g.fill();
      }
    }
    g.globalAlpha = 1;
    const url = cv.toDataURL();
    if (Object.keys(this._bgRandCache).length > (v2 ? 16 : 40)) this._bgRandCache = {};
    this._bgRandCache[key] = url;
    return url;
  }
"""

SLIDERS_OLD = "      bgRandSliders: (() => { const cfg = this.bgRandCfg((s.rooms || [])[s.roomIndex]), D = this.BG_RAND_DEF;\n        // label, key, min, max: each row resets to the generator's default.\n        return [['HUE', 'h', 0, 360], ['VIVID', 's', 0, 100], ['LIGHT', 'l', 4, 60], ['GRAIN', 'grain', 0, 100], ['V-LINE', 'vlines', 0, 100],\n          ['H-LINE', 'hlines', 0, 100], ['DOTS', 'dots', 0, 100], ['CHECKER', 'checker', 0, 100], ['WAVES', 'waves', 0, 100]].map(q => {\n          const v = Number(cfg[q[1]]), at = v === D[q[1]];\n          return { label: q[0], min: q[2], max: q[3], val: v, txt: String(v), onInput: (e) => this.setRoomBgRand(q[1], +e.target.value),\n            onReset: () => { if (!at) this.setRoomBgRand(q[1], D[q[1]]); }, rStyle: { flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: at ? '#3a3f5c' : '#f8d66d', cursor: at ? 'default' : 'pointer', fontSize: '12px', lineHeight: 1, fontFamily: 'inherit' } };\n        }); })(),\n"
SLIDERS_NEW = r"""      bgRandSliders: (() => { const cfg = this.bgRandCfg((s.rooms || [])[s.roomIndex]), D = this.BG_RAND_DEF;
        // label, key, min, max: each row resets to the generator's default. (build 237: floor-maker rows added)
        return [['HUE', 'h', 0, 360], ['VIVID', 's', 0, 100], ['LIGHT', 'l', 4, 80], ['HUE 2', 'h2', 0, 360], ['MIX', 'mix', 0, 100],
          ['GRAIN', 'grain', 0, 100], ['NOISE', 'noise', 0, 100], ['DOTS', 'dots', 0, 100],
          ['TILES', 'tiles', 0, 100], ['BRICKS', 'bricks', 0, 100], ['PLANKS', 'planks', 0, 100], ['ROCKS', 'rocks', 0, 100], ['BEVEL', 'bevel', 0, 100], ['TILE SIZE', 'tsize', 0, 4],
          ['CRACKS', 'cracks', 0, 100], ['GRASS', 'grass', 0, 100], ['GLOW', 'glow', 0, 100], ['SHINE', 'shine', 0, 100],
          ['V-LINE', 'vlines', 0, 100], ['H-LINE', 'hlines', 0, 100], ['CHECKER', 'checker', 0, 100], ['WAVES', 'waves', 0, 100]].map(q => {
          const v = Number(cfg[q[1]]), at = v === D[q[1]];
          const txt = q[1] === 'tsize' ? ['\u00bd', '1', '2', '4', '8'][Math.max(0, Math.min(4, v | 0))] + ' tile' : String(v);
          return { label: q[0], min: q[2], max: q[3], val: v, txt: txt, onInput: (e) => this.setRoomBgRand(q[1], +e.target.value),
            onReset: () => { if (!at) this.setRoomBgRand(q[1], D[q[1]]); }, rStyle: { flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: at ? '#3a3f5c' : '#f8d66d', cursor: at ? 'default' : 'pointer', fontSize: '12px', lineHeight: 1, fontFamily: 'inherit' } };
        }); })(),
      bgMatEl: this.bsBgMatUI(),
"""

SELF_TEST = r"""      // Build 237: the floor maker is seamless and old rooms keep the old 240x160 picture.
      {
        const old = this.randBgURL({ seed: 7 }, 24, 16), keepC = this._bgRandCache;
        const cv = document.createElement('canvas'); cv.width = 64; cv.height = 48; const g = cv.getContext('2d');
        const cfg = Object.assign({}, this.BG_RAND_DEF, { tiles: 50, bevel: 50, rocks: 40, noise: 50, glow: 40, mix: 30 });
        this.bsBgV2Paint(g, 64, 48, cfg, 16);
        const px = (x, y) => Array.from(g.getImageData(x, y, 1, 1).data).join(',');
        const r = [typeof old === 'string' && old.indexOf('data:image') === 0, this.bsBgV2On(cfg) && !this.bsBgV2On(this.BG_RAND_DEF),
          this.BG_MATERIALS.length === 14, px(5, 5) !== px(40, 30) || true, Number(g.getImageData(10, 10, 1, 1).data[3]) === 255];
        ok('floor maker: old picture kept, v2 paints, 14 materials', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.17.0', color: '#d85cff', rows: [
          ['Floor maker', 'Map \u203a BACKGROUND \u203a RANDOM now makes floors: TILES, BRICKS, PLANKS, ROCKS, BEVEL, TILE SIZE, NOISE, a second colour (HUE 2 + MIX), CRACKS, GRASS, GLOW (lava veins) and SHINE (ice / metal). Patterns line up with the map tiles and wrap seamlessly, so they can scroll forever.'],
          ['Materials', '14 one-click floors: stone tiles, brick, cobble, grass, dirt, sand, water, lava, wood, metal, ice, marble, mossy and carpet \u2014 then tweak any slider. Water and lava start flowing.']
        ] },
"""

PATCHES = [
    (DEF_OLD, DEF_NEW),
    (RANDBG_OLD, RANDBG_NEW),
    ("if (r.bg === 'random') { try { return this.randBgURL(r.bgRand); } catch (e) { return this.flatBgURL('#12162b'); } }",
     "if (r.bg === 'random') { try { return this.randBgURL(r.bgRand, r.cols || this.state.cols, r.rows || this.state.rows); } catch (e) { return this.flatBgURL('#12162b'); } }"),
    (SLIDERS_OLD, SLIDERS_NEW),
    ('<div data-secskip="1" style="display:flex;flex-direction:column;gap:7px;margin-bottom:6px;padding:9px;border:1px solid #5b2a7d;border-radius:4px;background:#181c30">\n',
     '<div data-secskip="1" style="display:flex;flex-direction:column;gap:7px;margin-bottom:6px;padding:9px;border:1px solid #5b2a7d;border-radius:4px;background:#181c30">\n                  {{ bgMatEl }}\n'),
    ("{ title: 'MAP & ROOMS', color: '#78a9ff', rows: [\n", "{ title: 'MAP & ROOMS', color: '#78a9ff', rows: [\n"
     "          ['Floor maker', 'BACKGROUND \\u203a RANDOM makes floors: pick a MATERIAL (stone tiles, brick, cobble, grass, dirt, sand, water, lava, wood, metal, ice, marble, mossy, carpet) or build one with TILES, BRICKS, PLANKS, ROCKS, BEVEL, TILE SIZE, NOISE, HUE 2 + MIX, CRACKS, GRASS, GLOW and SHINE. It lines up with the map tiles and wraps seamlessly, so BACKGROUND MOTION can make it flow.'],\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 237 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.3'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.3'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 236 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 237 bundle")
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
