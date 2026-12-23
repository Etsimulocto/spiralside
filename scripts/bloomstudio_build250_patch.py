"""Patch the spiralside.com BloomStudio bundle from build 249 to build 250: first-person FLOOR HEIGHTS + JUMP.

  Doom-style heights on the grid. Each cell of a first-person room can have its own floor height
  (-2 .. +3 blocks, painted with a new Map brush in FPS . ROOM LOOK > FLOOR HEIGHT):
    - Renderer: when a room has any height, a column-by-column height renderer (y-buffer, front to back)
      draws floors at their height, step faces between cells, the flat ceiling and stacked walls into one
      pixel buffer. Rooms with no heights keep the old renderer exactly.
    - Player: a height z with gravity. Steps up to 0.55 of a block are walked up; anything taller blocks
      you until you jump onto it. Jump = J, or SPACE while the mouse is captured (the mouse fires then),
      or gamepad Y. Walking off a ledge drops you. The eye glides up stairs. Jumping works in flat rooms too.
    - Enemies: cannot cross an edge taller than 0.55 (stairs fine, cliffs not). Every billboard (monsters,
      items, NPCs) stands on the floor of the cell it is in, is clipped by ledges in front of it, and still
      fits under the ceiling.
    - Map editor: painted heights show on the board as +1 / -1/2 badges.
  New room key rayFloorH (one number per cell) rides through .bloom.json (ROOM_XKEYS). Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build250_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.25.0", "2.26.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "249", "250"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: heights read right (flat = null, wrong length = null), the key is carried, the UI builds,
# and the blocking rules hold for a hand-made 3x1 strip of heights.
SELF_TEST = r"""      // Build 250: first-person floor heights.
      {
        let r = [];
        const n = this.state.cols * this.state.rows;
        r.push(this.bsRayFH({ rayFloorH: new Array(n).fill(0) }) === null);
        const a = new Array(n).fill(0); a[1] = 1; const F = this.bsRayFH({ rayFloorH: a });
        r.push(!!F && F[1] === 1, this.bsRayFH({ rayFloorH: [1] }) === null);
        r.push(Component.ROOM_XKEYS.indexOf('rayFloorH') >= 0, typeof this.bsRayHUI() === 'object');
        r.push(this.bsRayHRule([0, 0.5], 0, true) === false, this.bsRayHRule([0, 1], 0, true) === true, this.bsRayHRule([0, 1], 0.6, true) === false);
        r.push(this.bsRayHRule([0, 0.5], 0, false) === false, this.bsRayHRule([0, 1], 0, false) === true);
        ok('first-person floor heights', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.26.0', color: '#d85cff', rows: [
          ['Floor heights (stairs, ledges, pits)', 'Map \u203a FPS \u00b7 ROOM LOOK \u203a FLOOR HEIGHT: pick a height (\u22122 to +3 blocks) and paint cells. Build stairs from \u00bd steps, raise platforms and thrones, dig pits and moats. Heights show on the map as little badges.'],
          ['Jump in first-person', 'J jumps (or SPACE while the mouse is captured, since the mouse fires; gamepad Y). Steps up to about half a block are walked up; taller ledges need a jump; walking off an edge drops you.'],
          ['Monsters on ledges', 'Monsters, items and NPCs stand on the floor of their cell and hide behind ledges. Monsters will not walk off or up a cliff taller than half a block, so a ledge keeps an Imp up there.']
        ] },
"""

# ---------------------------------------------------------------------------------------------
# New methods (placed just before bsRaySetRoom).
# ---------------------------------------------------------------------------------------------
NEW_METHODS = r"""  // ---- Build 250: first-person floor heights ----
  bsRayFH(room) {
    // Per-cell floor heights of a room as a Float32Array, or null when the room is flat / the array is stale.
    const a = room && room.rayFloorH, n = this.state.cols * this.state.rows;
    if (!Array.isArray(a) || a.length !== n) return null;
    const C = this._rayFHc;
    if (C && C.src === a && C.n === n) return C.out;
    const out = new Float32Array(n); let any = false;
    for (let i = 0; i < n; i++) { const v = Number(a[i]) || 0; out[i] = v; if (v) any = true; }
    this._rayFHc = { src: a, n: n, out: any ? out : null };
    return any ? out : null;
  }
  bsRayHClamp(v, hC) {
    // A floor height as the game uses it: -2 .. (ceiling - 0.75), so a hero always fits on top.
    return v < -2 ? -2 : (v > hC - 0.75 ? hC - 0.75 : v);
  }
  bsRayCellH(F, x, y, hC) {
    // Floor height under a world point (px). Outside the map = 0.
    const cols = this.state.cols, cx = Math.floor(x / 32), cy = Math.floor(y / 32);
    if (!F || cx < 0 || cy < 0 || cx >= cols || cy >= this.state.rows) return 0;
    return this.bsRayHClamp(F[cy * cols + cx] || 0, hC);
  }
  bsRayHRule(hs, z, forPlayer) {
    // The blocking rule on the heights under a body's probe points.
    // Hero: blocked by anything more than 0.55 above its feet. Others: blocked when the probes straddle an edge over 0.55.
    let mn = 1e9, mx = -1e9;
    for (let i = 0; i < hs.length; i++) { if (hs[i] < mn) mn = hs[i]; if (hs[i] > mx) mx = hs[i]; }
    if (!hs.length) return false;
    return forPlayer ? mx > z + 0.55 : mx - mn > 0.55;
  }
  bsRayHBlock(px, py, forPlayer) {
    // collides() hook in first-person rooms with heights.
    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);
    if (!F) return false;
    const hC = this.bsRayHeight(room), pts = this.maskPoints(px, py, forPlayer ? this.hitShape() : 'box'), hs = [];
    for (const [x, y] of pts) hs.push(this.bsRayCellH(F, x, y, hC));
    return this.bsRayHRule(hs, forPlayer ? ((this.player && this.player.z) || 0) : 0, forPlayer);
  }
  bsRayEyeZ() {
    // Camera height in blocks above the room's base floor (0.5 = standing on a flat floor).
    if (!this.state.running || !this.player) return 0.5;
    return this._rayEye != null ? this._rayEye : 0.5 + (this.player.z || 0);
  }
  bsRayZStep(dt, jump) {
    // Hero height each frame in a first-person room: gravity, landing, stepping up, jumping, ceiling bonk.
    const p = this.player; if (!p) return;
    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room), hC = this.bsRayHeight(room);
    let under = 0;
    if (F) { under = -9; for (const [x, y] of this.maskPoints(p.px, p.py, this.hitShape())) under = Math.max(under, this.bsRayCellH(F, x, y, hC)); }
    if (p.z == null || !isFinite(p.z)) { p.z = under; p.vz = 0; this._rayEye = null; }
    p.vz = p.vz || 0;
    const grounded = p.z <= under + 0.001 && p.vz <= 0;
    if (jump && !this._rayJumpPrev && grounded) { p.vz = 4.3; try { this.sfx('jump'); } catch (e) {} }   // apex ~0.77 of a block
    this._rayJumpPrev = !!jump;
    if (p.z > under + 0.001 || p.vz > 0) {
      p.vz -= 12 * dt; p.z += p.vz * dt;
      if (p.z <= under) { p.z = under; p.vz = 0; }
    } else if (under > p.z) p.z = under;   // stepped up (collision only lets a small step through)
    if (p.z > hC - 0.62) { p.z = hC - 0.62; if (p.vz > 0) p.vz = 0; }   // head on the ceiling
    const target = p.z + 0.5, e = this._rayEye;
    this._rayEye = (e == null || !grounded || Math.abs(target - e) < 0.01) ? target : e + (target - e) * Math.min(1, dt * 14);   // glide up stairs
  }
  bsTexPx(tex) {
    // Pixel data of a wall texture (canvas or image), cached per texture object.
    const M = this._texPx || (this._texPx = new WeakMap());
    let r = M.get(tex); if (r) return r;
    const w = tex.width || tex.naturalWidth || 0, h = tex.height || tex.naturalHeight || 0;
    if (!w || !h) return null;
    try {
      const c = document.createElement('canvas'); c.width = w; c.height = h;
      const g = c.getContext('2d'); g.drawImage(tex, 0, 0);
      r = { w: w, h: h, d: g.getImageData(0, 0, w, h).data };
    } catch (e) { return null; }
    M.set(tex, r);
    return r;
  }
  bsRayOccBot(col, pd) {
    // Lowest screen row still visible at depth pd in a column (ledges in front hide what is below them).
    const o = this._rayOcc; if (!o) return 1e9;
    let yb = 1e9; const b = col * o.K, n = o.n[col];
    for (let k = 0; k < n; k++) { if (o.d[b + k] < pd - 0.02) yb = o.y[b + k]; else break; }
    return yb;
  }
  bsRayDrawH(ctx, W, H, half, room, F, eyeZ, hC, zbuf, o) {
    // Height renderer: per screen column, walk the grid front to back keeping the still-empty band
    // [ytop, ybot). Each cell paints its floor (at its height) and the ceiling; a higher next cell paints
    // the step face; a wall ends the column. Everything goes into one pixel buffer, so no overdraw order.
    if (!this._rayFC || this._rayFC.width !== W || this._rayFC.height !== H) {
      this._rayFC = document.createElement('canvas'); this._rayFC.width = W; this._rayFC.height = H;
      this._rayFCtx = this._rayFC.getContext('2d');
      this._rayFImg = this._rayFCtx.createImageData(W, H);
    }
    const img = this._rayFImg, buf = img.data;
    buf.fill(0);
    const cols = this.state.cols, rows = this.state.rows, n = cols * rows;
    const posX = o.px / 32, posY = o.py / 32, maxView = o.maxView, fogK = o.fogK, D = o.D, DT = o.DTm;
    // Per-cell decor textures (BELOW = floor, ABOVE = ceiling), looked up once per frame.
    const texF = new Array(n), rotF = new Uint8Array(n), texC = new Array(n), rotC = new Uint8Array(n);
    for (let ci = 0; ci < n; ci++) {
      const a1 = o.hasFloorTex ? D[ci] : 0, a2 = o.hasCeilTex ? DT[ci] : 0;
      if (a1) { texF[ci] = this.rayDecorTex(this.decorBase(a1) - 1) || null; rotF[ci] = this.decorRotOf(a1); }
      if (a2) { texC[ci] = this.rayDecorTex(this.decorBase(a2) - 1) || null; rotC[ci] = this.decorRotOf(a2); }
    }
    const tsec = performance.now() / 1000;
    const fC = this.bsHex3(room.rayFloor || '#20243b'), cC = this.bsHex3(room.rayCeil || '#12162b');
    const S = [0, 0, 0];
    // Colour of a floor / ceiling surface at (ux, uy): decor tile, else painted cell, else room look, else flat colour.
    const sample = (ci, isFloor, ux, uy) => {
      const tex = isFloor ? texF[ci] : texC[ci];
      if (tex) {
        const tn = tex.n || 16, tm = tn - 1;
        let tx = ((ux - Math.floor(ux)) * tn) | 0, ty = ((uy - Math.floor(uy)) * tn) | 0;
        const rot = isFloor ? rotF[ci] : rotC[ci];
        if (rot === 1) { const t = tx; tx = tm - ty; ty = t; }
        else if (rot === 2) { tx = tm - tx; ty = tm - ty; }
        else if (rot === 3) { const t = tx; tx = ty; ty = tm - t; }
        const ti = (ty * tn + tx) * 4;
        if (tex[ti + 3]) { S[0] = tex[ti]; S[1] = tex[ti + 1]; S[2] = tex[ti + 2]; return; }
      }
      const pq = isFloor ? ((o.fP && o.fP[ci]) || o.fT) : ((o.cP && o.cP[ci]) || o.cT);
      if (pq) {
        let u = ((ux + tsec * pq.mx) * pq.ppt) | 0, v = ((uy + tsec * pq.my) * pq.ppt) | 0;
        if (pq.mw) u &= pq.mw; else { u %= pq.w; if (u < 0) u += pq.w; }
        if (pq.mh) v &= pq.mh; else { v %= pq.h; if (v < 0) v += pq.h; }
        const pi = (v * pq.w + u) * 4; S[0] = pq.d[pi]; S[1] = pq.d[pi + 1]; S[2] = pq.d[pi + 2]; return;
      }
      const c = isFloor ? fC : cC; S[0] = c[0]; S[1] = c[1]; S[2] = c[2];
    };
    const FS = W > 600 ? 2 : 1;   // half-res columns on wide views, like the flat floor pass
    // Write one pixel (and its twin column), shaded toward the fog colour.
    const put = (x, y, r, g, b, sh) => {
      const q = (y * W + x) * 4, f = 1 - sh;
      buf[q] = r * sh + fogK[0] * f; buf[q + 1] = g * sh + fogK[1] * f; buf[q + 2] = b * sh + fogK[2] * f; buf[q + 3] = 255;
      if (FS === 2 && x + 1 < W) { buf[q + 4] = buf[q]; buf[q + 5] = buf[q + 1]; buf[q + 6] = buf[q + 2]; buf[q + 7] = 255; }
    };
    // Ledge occlusion records for the billboards: per column, (depth, ybot) pairs in depth order.
    const K = 24;
    let occ = this._rayOccB;
    if (!occ || occ.W !== W) occ = this._rayOccB = { W: W, K: K, n: new Uint8Array(W), d: new Float32Array(W * K), y: new Float32Array(W * K) };
    this._rayOcc = occ;
    const mapH = (ci) => this.bsRayHClamp(F[ci] || 0, hC);
    const cosD = Math.cos(o.dir), sinD = Math.sin(o.dir), cosP = Math.cos(o.dir + Math.PI / 2), sinP = Math.sin(o.dir + Math.PI / 2);
    for (let sx = 0; sx < W; sx += FS) {
      const camX = (2 * sx / W - 1) * o.plane, rdx = cosD + cosP * camX, rdy = sinD + sinP * camX;
      let mapX = Math.floor(posX), mapY = Math.floor(posY);
      const dDX = Math.abs(1 / rdx), dDY = Math.abs(1 / rdy);
      let stepX, stepY, sideX, sideY;
      if (rdx < 0) { stepX = -1; sideX = (posX - mapX) * dDX; } else { stepX = 1; sideX = (mapX + 1 - posX) * dDX; }
      if (rdy < 0) { stepY = -1; sideY = (posY - mapY) * dDY; } else { stepY = 1; sideY = (mapY + 1 - posY) * dDY; }
      let ytop = 0, ybot = H, dPrev = 0, side = 0, guard = 0, hitD = 1e9, on = 0;
      let ci = (mapX >= 0 && mapY >= 0 && mapX < cols && mapY < rows) ? mapY * cols + mapX : -1;
      let curH = ci >= 0 ? mapH(ci) : 0;
      const ob = sx * K;
      while (guard++ < 128) {
        if (sideX < sideY) { sideX += dDX; mapX += stepX; side = 0; } else { sideY += dDY; mapY += stepY; side = 1; }
        const dN = Math.max(0.0001, side === 0 ? sideX - dDX : sideY - dDY);
        if (ci >= 0) {
          // floor of this cell, between where the ray entered (dPrev) and leaves (dN)
          if (curH < eyeZ - 0.0001) {
            const k = (eyeZ - curH) * H, yA = half + k / dN, yB = dPrev > 0 ? half + k / dPrev : H;
            const y0 = Math.max(ytop, Math.ceil(yA)), y1 = Math.min(ybot, Math.ceil(yB));
            for (let y = y0; y < y1; y++) {
              const d = k / (y - half); if (d > maxView) continue;
              sample(ci, true, posX + d * rdx, posY + d * rdy);
              put(sx, y, S[0], S[1], S[2], Math.max(0.14, 1 - d / maxView));
            }
            ybot = Math.min(ybot, Math.ceil(yA));
          }
          // the flat ceiling over this cell
          {
            const k = (hC - eyeZ) * H, cA = half - k / dN, cB = dPrev > 0 ? half - k / dPrev : 0;
            const y0 = Math.max(ytop, Math.ceil(cB)), y1 = Math.min(ybot, Math.ceil(cA));
            for (let y = y0; y < y1; y++) {
              const d = k / (half - y); if (d > maxView) continue;
              sample(ci, false, posX + d * rdx, posY + d * rdy);
              put(sx, y, S[0], S[1], S[2], Math.max(0.14, 1 - d / maxView) * 0.8);
            }
            ytop = Math.max(ytop, Math.ceil(cA));
          }
        }
        if (ytop >= ybot || dN > maxView) break;
        const inMap = mapX >= 0 && mapY >= 0 && mapX < cols && mapY < rows;
        const wall = this.rayWallAt(mapX, mapY);
        if (wall || !inMap) {
          hitD = dN;
          if (wall) {
            // wall column: art stacked once per block from height 0, any depth below / up to the ceiling
            const wtex = wall.skin ? this.raySkinTex(wall.skin, wall.col) : (wall.tile != null ? this.rayWallTex(wall.tile, wall.dv || 0) : null);
            const TX = wtex ? this.bsTexPx(wtex) : null, c = wall.col || [120, 120, 120];
            let sh = Math.max(0.14, 1 - dN / maxView); if (side === 1) sh *= 0.72;
            let tx = 0;
            if (TX) {
              let wx = side === 0 ? posY + dN * rdy : posX + dN * rdx; wx -= Math.floor(wx);
              tx = (wx * TX.w) | 0; if ((side === 0 && rdx > 0) || (side === 1 && rdy < 0)) tx = TX.w - tx - 1;
            }
            for (let y = ytop; y < ybot; y++) {
              if (TX) {
                const z = eyeZ - (y - half) * dN / H, v = z - Math.floor(z);
                let ty = ((1 - v) * TX.h) | 0; if (ty >= TX.h) ty = TX.h - 1; if (ty < 0) ty = 0;
                const ti = (ty * TX.w + tx) * 4;
                if (!TX.d[ti + 3]) continue;
                put(sx, y, TX.d[ti], TX.d[ti + 1], TX.d[ti + 2], sh);
              } else put(sx, y, c[0], c[1], c[2], sh);
            }
          }
          break;
        }
        const ni = mapY * cols + mapX, nh = mapH(ni);
        if (nh > curH) {
          // step face: the front of a higher cell, textured with that cell's floor look, a little darker
          const yT = half - (nh - eyeZ) * H / dN, yBt = half - (curH - eyeZ) * H / dN;
          const y0 = Math.max(ytop, Math.ceil(yT)), y1 = Math.min(ybot, Math.ceil(yBt));
          const u = side === 0 ? posY + dN * rdy : posX + dN * rdx;
          const sh = Math.max(0.14, 1 - dN / maxView) * (side === 1 ? 0.46 : 0.6), lip = Math.ceil(yT);
          for (let y = y0; y < y1; y++) { sample(ni, true, u, eyeZ - (y - half) * dN / H); put(sx, y, S[0], S[1], S[2], y === lip ? Math.min(1, sh * 1.9) : sh); }   // darker face, bright lip on the edge
          ybot = Math.min(ybot, Math.ceil(yT));
        }
        if (on < K) { occ.d[ob + on] = dN; occ.y[ob + on] = ybot; on++; }
        curH = nh; ci = ni; dPrev = dN;
        if (ytop >= ybot) break;
      }
      occ.n[sx] = on; zbuf[sx] = hitD;
      if (FS === 2 && sx + 1 < W) {
        zbuf[sx + 1] = hitD; occ.n[sx + 1] = on;
        for (let k = 0; k < on; k++) { occ.d[ob + K + k] = occ.d[ob + k]; occ.y[ob + K + k] = occ.y[ob + k]; }
      }
    }
    this._rayFCtx.putImageData(img, 0, 0);
    ctx.drawImage(this._rayFC, 0, 0);
  }
  bsRayHPaint(i, doLog) {
    // Map brush 'rayheight': set one cell's floor height (0 = back to flat).
    const v = Number(this.state.rayHVal) || 0;
    this.setState(st => {
      const n = st.cols * st.rows, rooms = st.rooms.slice(), r = Object.assign({}, rooms[st.roomIndex] || {});
      const arr = (Array.isArray(r.rayFloorH) && r.rayFloorH.length === n) ? r.rayFloorH.slice() : new Array(n).fill(0);
      if ((arr[i] || 0) === v) return null;
      arr[i] = v;
      if (arr.every(x => !x)) delete r.rayFloorH; else r.rayFloorH = arr;
      rooms[st.roomIndex] = r;
      return { rooms: rooms };
    });
    if (doLog) this.log('Floor height ' + this.bsRayHLabel(v) + ' @ ' + this.coord(i, this.state.cols), '#59e391');
    clearTimeout(this._rayHT); this._rayHT = setTimeout(() => this.saveState(), 400);
  }
  bsRayHLabel(v) {
    // +1, -1/2, +1 1/2 ... for badges and buttons.
    if (!v) return '0';
    const a = Math.abs(v), w = Math.floor(a), f = a - w;
    const fr = f === 0.25 ? '\u00bc' : f === 0.5 ? '\u00bd' : f === 0.75 ? '\u00be' : (f ? String(f) : '');
    return (v > 0 ? '+' : '\u2212') + (w ? String(w) : '') + fr;
  }
  bsRayHLayer(layers) {
    // Map board: a badge on every cell with a floor height (green = raised, blue = sunk).
    const s = this.state, h = React.createElement, r = (s.rooms || [])[s.roomIndex] || {}, a = r.rayFloorH;
    const cols = s.cols, n = cols * s.rows;
    if (!Array.isArray(a) || a.length !== n) return;
    const active = s.brushKind === 'rayheight';
    for (let i = 0; i < n; i++) {
      const v = Number(a[i]) || 0; if (!v) continue;
      const cx = i % cols, cy = (i / cols) | 0, up = v > 0;
      layers.push(h('div', { key: 'rh' + i, style: { position: 'absolute', left: (cx * 32) + 'px', top: (cy * 32) + 'px', width: '32px', height: '32px', boxSizing: 'border-box',
        background: up ? 'rgba(89,227,145,' + (0.1 + Math.min(3, v) * 0.08) + ')' : 'rgba(55,208,255,' + (0.1 + Math.min(2, -v) * 0.1) + ')',
        border: '1px solid ' + (up ? 'rgba(89,227,145,0.55)' : 'rgba(55,208,255,0.55)'), display: 'flex', alignItems: 'flex-start', justifyContent: 'flex-end',
        fontSize: '8px', color: up ? '#8ff0b4' : '#8fe0ff', fontFamily: 'inherit', padding: '1px 2px', opacity: active ? 1 : 0.75, pointerEvents: 'none', zIndex: 2 } }, this.bsRayHLabel(v)));
    }
  }
  bsRayHUI() {
    // FLOOR HEIGHT brush buttons (inside FPS - ROOM LOOK).
    const h = React.createElement, s = this.state, A = '#59e391', on = s.brushKind === 'rayheight';
    const vals = [-2, -1, -0.5, 0, 0.25, 0.5, 1, 1.5, 2, 3];
    const pick = (v) => { this.setState({ brushKind: 'rayheight', rayHVal: v });
      this.log('Brush \u2192 floor height ' + this.bsRayHLabel(v) + (v ? '' : ' (flat)') + ' \u2014 click or drag on the map. \u00bd steps can be walked up; taller needs a jump (J).', A); };
    return h('div', { 'data-ray-height': '1', 'data-secskip': '1', style: { marginTop: '10px' } },
      h('div', { 'data-secskip': '1', title: 'Raise or sink single cells: stairs (\u00bd steps), platforms, a throne, pits and moats. The hero walks up steps up to \u00bd a block, jumps up to about 1\u00bc, and drops off edges. Monsters stay off cliffs taller than \u00bd.', style: { fontSize: '8px', letterSpacing: '2px', color: A, marginBottom: '6px', cursor: 'help' } }, 'FLOOR HEIGHT' + (on ? ' \u00b7 BRUSH ON' : '')),
      h('div', { 'data-secskip': '1', style: { display: 'grid', gridTemplateColumns: 'repeat(5,1fr)', gap: '4px' } }, vals.map(v => {
        const sel = on && (Number(s.rayHVal) || 0) === v;
        return h('button', { key: String(v), type: 'button', title: v ? (Math.abs(v) + ' block' + (Math.abs(v) === 1 ? '' : 's') + (v > 0 ? ' up' : ' down')) : 'Flat (erase heights)', onClick: () => pick(v),
          style: { padding: '5px 0', borderRadius: '3px', cursor: 'pointer', fontSize: '9px', fontFamily: 'inherit', border: '1px solid ' + (sel ? A : '#2b3150'),
            background: sel ? 'rgba(89,227,145,0.16)' : (v > 0 ? 'rgba(89,227,145,0.05)' : v < 0 ? 'rgba(55,208,255,0.06)' : '#20243b'), color: sel ? A : (v < 0 ? '#8fe0ff' : '#cfd2e6') } }, v ? this.bsRayHLabel(v) : '\u2715 0');
      })),
      h('button', { type: 'button', onClick: () => { this.bsRaySetRoom('rayFloorH', null); this.log('Floor heights cleared in this room', A); },
        style: { width: '100%', marginTop: '6px', padding: '5px', border: '1px solid #f8d66d', borderRadius: '3px', background: 'rgba(248,214,109,0.08)', color: '#f8d66d', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } },
        '\u21ba CLEAR ALL HEIGHTS'));
  }
"""

PATCHES = [
    # 1. The room key travels through .bloom.json.
    ("'rayHeight','musicMode'", "'rayHeight','rayFloorH','musicMode'"),
    # 2. drawRaycaster: rooms with heights use the height renderer; flat rooms keep the old passes (in an else).
    ("    if (hasFloorTex || hasCeilTex || fT || cT || fP || cP) {\n      if (!this._rayFC",
     "    const zbuf = this._rayZ && this._rayZ.length === W ? this._rayZ : (this._rayZ = new Float32Array(W));\n"
     "    const _FH = this.bsRayFH(_room), eyeZ = this.bsRayEyeZ();   // build 250: floor heights + eye height\n"
     "    this._rayOcc = null;\n"
     "    if (_FH) this.bsRayDrawH(ctx, W, H, half, _room, _FH, eyeZ, hC, zbuf, { D: D, DTm: DTm, hasFloorTex: hasFloorTex, hasCeilTex: hasCeilTex, fT: fT, cT: cT, fP: fP, cP: cP, maxView: maxView, fogK: fogK, plane: plane, dir: dir, px: px, py: py });\n"
     "    else {   // build 250: flat room = the old floor pass + wall loop\n"
     "    if (hasFloorTex || hasCeilTex || fT || cT || fP || cP) {\n      if (!this._rayFC"),
    ("    const zbuf = this._rayZ && this._rayZ.length === W ? this._rayZ : (this._rayZ = new Float32Array(W));\n    for (let sx = 0; sx < W; sx++) {",
     "    for (let sx = 0; sx < W; sx++) {"),
    ("        ctx.fillRect(sx, half + lineH / 2 - lineH * hC, 1, lineH * hC);\n      }\n    }\n    // ---- billboard sprites",
     "        ctx.fillRect(sx, half + lineH / 2 - lineH * hC, 1, lineH * hC);\n      }\n    }\n    }   // build 250: end of the flat path\n    // ---- billboard sprites"),
    # 3. Flat path follows the eye height too (jumping in a flat room).
    ("        const rowDist = (isFloor ? H / 2 : H * (hC - 0.5)) / p;",
     "        const rowDist = (isFloor ? H * eyeZ : H * (hC - eyeZ)) / p;   // build 250: eye height"),
    # 4. Billboards stand on their cell's floor and still fit under the ceiling.
    ("      if (s2.sc + s2.yb > hC - 0.02) { s2.yb = Math.max(0, hC - 0.02 - s2.sc); if (s2.sc > hC - 0.02) s2.sc = hC - 0.02; }   // build 249\n",
     "      s2.z0 = _FH ? this.bsRayCellH(_FH, s2.x, s2.y, hC) : 0;   // build 250: stand on the cell's floor\n"
     "      { const _rm = hC - s2.z0 - 0.02; if (s2.sc + s2.yb > _rm) { s2.yb = Math.max(0, _rm - s2.sc); if (s2.sc > _rm) s2.sc = Math.max(0.1, _rm); } }   // build 249/250\n"),
    ("      const floorBase = half + fullH / 2 - fullH * s2.yb;",
     "      const floorBase = half + fullH * (eyeZ - s2.z0) - fullH * s2.yb;   // build 250"),
    # 5. Billboards are also clipped by ledges in front of them (height rooms).
    ("      for (let col = L; col <= R; col++) {\n        const vis = col < R && pd < zbuf[col];\n        if (vis && segS === null) segS = col;\n        else if (!vis && segS !== null) { ctx.rect(segS, top - ey, col - segS, dh + 2 * ey); segS = null; }\n      }\n      if (segS !== null) ctx.rect(segS, top - ey, R - segS, dh + 2 * ey);",
     "      if (this._rayOcc) {   // build 250: per column, cut off below the nearest ledge in front\n"
     "        for (let col = L; col < R; col++) { if (!(pd < zbuf[col])) continue; const cb = Math.min(top + dh + ey, this.bsRayOccBot(col, pd)); if (cb > top - ey) ctx.rect(col, top - ey, 1, cb - (top - ey)); }\n"
     "      } else {\n"
     "      for (let col = L; col <= R; col++) {\n        const vis = col < R && pd < zbuf[col];\n        if (vis && segS === null) segS = col;\n        else if (!vis && segS !== null) { ctx.rect(segS, top - ey, col - segS, dh + 2 * ey); segS = null; }\n      }\n      if (segS !== null) ctx.rect(segS, top - ey, R - segS, dh + 2 * ey);\n"
     "      }"),
    # 6. Per-frame: is the heights collision rule on? (first-person room with heights)
    ("      if (this.roomModeAt(this.state.roomIndex) === 'raycast') {\n        if (this.player.dir == null) this.player.dir = 0;",
     "      this._rayHOn = this.roomModeAt(this.state.roomIndex) === 'raycast' && !!this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]);   // build 250\n"
     "      if (this.roomModeAt(this.state.roomIndex) === 'raycast') {\n        if (this.player.dir == null) this.player.dir = 0;"),
    # 7. Height physics + jump each frame; with the mouse captured SPACE jumps (the mouse fires).
    ("        this._rayWalk = Math.max(0, Math.min(1, (this._rayWalk || 0) + ((mvx || mvy) ? 4 : -4) * dt));   // build 246: bob only while walking\n",
     "        this._rayWalk = Math.max(0, Math.min(1, (this._rayWalk || 0) + ((mvx || mvy) ? 4 : -4) * dt));   // build 246: bob only while walking\n"
     "        this.bsRayZStep(dt, k.has('j') || (_ml && k.has(' ')) || !!(pad && this._padConnected && pad.buttons[3] && pad.buttons[3].pressed));   // build 250: jump + gravity\n"),
    ("        const fireHeld = action || !!this._mouseFire",
     "        const fireHeld = (action && !_ml) || !!this._mouseFire"),
    # 8. Collision hook.
    ("  collides(px, py, forPlayer) {\n",
     "  collides(px, py, forPlayer) {\n    if (this._rayHOn && this.state.running && this.bsRayHBlock(px, py, forPlayer)) return true;   // build 250: ledges and steps\n"),
    # 9. Map brush + board badges + UI.
    ("    if (kind === 'rayfloor') { this.bsRayPaint(i, doLog); return; }   // build 243\n",
     "    if (kind === 'rayfloor') { this.bsRayPaint(i, doLog); return; }   // build 243\n"
     "    if (kind === 'rayheight') { this.bsRayHPaint(i, doLog); return; }   // build 250\n"),
    ("    if (!running && this.roomModeAt(this.state.roomIndex) === 'raycast') this.bsRayPaintLayer(layers, bw, bh);   // build 243\n",
     "    if (!running && this.roomModeAt(this.state.roomIndex) === 'raycast') this.bsRayPaintLayer(layers, bw, bh);   // build 243\n"
     "    if (!running && this.roomModeAt(this.state.roomIndex) === 'raycast') this.bsRayHLayer(layers);   // build 250\n"),
    ("      this.bsRayPaintUI(),   // build 243\n",
     "      this.bsRayPaintUI(),   // build 243\n      this.bsRayHUI(),   // build 250\n"),
    # 10. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

# Flat path walls sit on the floor seen from the current eye height.
MULTI = [
    ("this.bsRayWallCol(ctx, wtex, texX, sx, half + lineH / 2, lineH, hC);",
     "this.bsRayWallCol(ctx, wtex, texX, sx, half + lineH * eyeZ, lineH, hC);", 2),
    ("half + lineH / 2 - lineH * hC", "half + lineH * eyeZ - lineH * hC", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 250 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.25.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.25.0'")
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
