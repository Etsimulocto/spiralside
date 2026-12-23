"""Patch the spiralside.com BloomStudio bundle from build 238 to build 239: first-person fixes.

  * No more fisheye: rays are no longer normalised, so the DDA returns the perpendicular distance -
    straight walls stay straight, wall bases meet the floor, sprites hide behind walls correctly.
  * Shots you can see: your bullets / arrows / missiles / thrown weapons, enemy & turret shots,
    placed bombs (with a blinking fuse) and bomb blasts are drawn in the 3D view (their DOM nodes
    sit under the raycast canvas, so they used to be invisible).
  * Melee aims where you look (a 120-degree cone in front of the camera) instead of left/right.
  * Feedback: enemies flash white when hit and tint blue when frozen, a hit marker pops on the
    crosshair, a red vignette when you are hurt, a slow red pulse on your last heart, a spark where
    hits land.
  * Glows are no longer cut into squares (sprite rasters carry a margin).
  * Sharper picture: render width cap 560 -> 800.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build239_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.17.1", "2.18.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "238", "239"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# New component methods, inserted just before rasterEl().
# ---------------------------------------------------------------------------------------------
CODE = r"""  // ---- Build 239: first-person helpers ----
  RAY_RES_CAP = 800;   // render width cap (canvas px) for the first-person view
  RAY_PAD = 0.35;      // glow margin around rasterised billboards (fraction of width/height each side)
  bsRayFxOf(en) {
    // Canvas filter for an enemy billboard: white flash when hit, icy tint when frozen.
    const now = performance.now();
    if (now < (en.hurtUntil || 0)) return 'brightness(2.4) saturate(0.4)';
    if (now < (en.frozenUntil || 0)) return 'saturate(0.35) brightness(1.25) sepia(0.5) hue-rotate(160deg)';
    return '';
  }
  bsRayProj(W, H, half, plane, dir, px, py, zbuf, wx, wy) {
    // World point -> screen column + perpendicular distance; null when behind the camera or a wall.
    const ddx = wx - px, ddy = wy - py, d = Math.hypot(ddx, ddy);
    let ang = Math.atan2(ddy, ddx) - dir;
    while (ang < -Math.PI) ang += 2 * Math.PI; while (ang > Math.PI) ang -= 2 * Math.PI;
    if (Math.abs(ang) > 1.2) return null;
    const pd = (d / 32) * Math.cos(ang); if (pd < 0.12) return null;
    const sx = W * (0.5 + Math.tan(ang) / (2 * plane));
    const col = Math.max(0, Math.min(W - 1, sx | 0));
    if (zbuf && pd > zbuf[col] + 0.05) return null;
    return { sx: sx, pd: pd, unit: H / pd };
  }
  bsRayGlow(ctx, x, y, r, col, a) {
    // A soft round glow (used with 'lighter' blending): white core, coloured body, clear edge.
    if (!(r > 0.5) || !(a > 0.01)) return;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r);
    g.addColorStop(0, '#ffffff'); g.addColorStop(0.3, col); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.globalAlpha = Math.min(1, a); ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill(); ctx.globalAlpha = 1;
  }
  bsRayFxAdd(x, y, r, col, ms, y0) {
    // Queue a short flash in world space (bomb blast, hit spark) for the first-person view.
    if (this.roomModeAt(this.state.roomIndex) !== 'raycast') return;
    const L = (this._rayFx = this._rayFx || []), now = performance.now();
    L.push({ x: x, y: y, r: r, col: col, until: now + ms, dur: ms, y0: y0 || 0 });
    if (L.length > 32) L.shift();
  }
  bsRayShots(ctx, W, H, half, plane, dir, px, py, zbuf) {
    // Projectiles, bombs and blasts: their DOM nodes live under the raycast canvas, so draw them here.
    const now = performance.now(), list = [];
    (this.arrows || []).forEach(a => list.push({ x: a.x + 6, y: a.y + 3, r: a.missile ? 7 : (a.thrown ? 8 : 4),
      col: a.missile ? '#ff9d5c' : (((this.WEAPONS || {})[a.weaponId] || {}).color || '#ffe07a'), y0: 0.07 }));
    (this.foeShots || []).forEach(s => {
      if (s._rc == null) { const m = /#[0-9a-fA-F]{6}/.exec((s.node && s.node.style && s.node.style.cssText) || ''); s._rc = m ? m[0] : '#ff6f4a'; }
      list.push({ x: s.x + 6, y: s.y + 6, r: 5, col: s._rc, y0: 0.05 });
    });
    (this.runActiveBombs || []).forEach(b => list.push({ x: b.px + 16, y: b.py + 16, bomb: b }));
    this._rayFx = (this._rayFx || []).filter(f => now < f.until);
    this._rayFx.forEach(f => list.push({ x: f.x, y: f.y, fx: f }));
    if (!list.length) return;
    list.forEach(o => { o.p = this.bsRayProj(W, H, half, plane, dir, px, py, o.fx ? null : zbuf, o.x, o.y); });
    const vis = list.filter(o => o.p).sort((a, b) => b.p.pd - a.p.pd);
    ctx.save();
    vis.forEach(o => {
      const u = o.p.unit, sx = o.p.sx;
      if (o.bomb) {
        // a dark ball on the floor with a blinking fuse spark
        const r = u * 0.16, cy = half + u * 0.5 - r;
        ctx.globalCompositeOperation = 'source-over';
        ctx.fillStyle = '#1d1f2e'; ctx.beginPath(); ctx.arc(sx, cy, r, 0, 6.2832); ctx.fill();
        ctx.fillStyle = 'rgba(160,170,220,0.35)'; ctx.beginPath(); ctx.arc(sx - r * 0.35, cy - r * 0.35, r * 0.3, 0, 6.2832); ctx.fill();
        const blink = ((o.bomb.fuse - now) % 300) < 150;
        ctx.globalCompositeOperation = 'lighter';
        this.bsRayGlow(ctx, sx + r * 0.5, cy - r * 1.05, r * 0.9, blink ? '#ff3b3b' : '#ffb03b', 1);
        return;
      }
      ctx.globalCompositeOperation = 'lighter';
      if (o.fx) {
        // an expanding, fading flash
        const f = o.fx, k = Math.min(1, Math.max(0, 1 - (f.until - now) / f.dur));
        this.bsRayGlow(ctx, sx, half + u * f.y0, (f.r / 32) * u * (0.45 + 0.85 * k), f.col, 1 - k);
        return;
      }
      this.bsRayGlow(ctx, sx, half + u * o.y0, Math.max(2, (o.r / 32) * u * 2.4), o.col, 1);
    });
    ctx.restore();
  }
  bsRayOverlay(ctx, W, H, half) {
    // Screen-space feedback: hit marker on the crosshair, red hurt vignette, last-heart pulse.
    const now = performance.now();
    const hm = now - (this._hitMarkAt || -1e9);
    if (hm < 170) {
      const a = W * 0.012, b = W * 0.027;
      ctx.strokeStyle = 'rgba(255,255,255,' + (1 - hm / 170).toFixed(2) + ')'; ctx.lineWidth = Math.max(1, W / 380);
      ctx.beginPath();
      [[-1, -1], [1, -1], [-1, 1], [1, 1]].forEach(q => { ctx.moveTo(W / 2 + q[0] * a, half + q[1] * a); ctx.lineTo(W / 2 + q[0] * b, half + q[1] * b); });
      ctx.stroke();
    }
    const hurt = this.bsHeroHurt(now);
    if (hurt && !this._rayHurtOn) this._rayHurtAt = now;
    this._rayHurtOn = hurt;
    const hk = (now - (this._rayHurtAt || -1e9)) / 450;
    let red = hk < 1 ? 0.75 * (1 - hk) : 0;
    if ((this.hp || 0) === 1) red = Math.max(red, 0.16 + 0.1 * Math.sin(now / 260));
    if (red > 0.01) {
      const g = ctx.createRadialGradient(W / 2, half, Math.min(W, H) * 0.22, W / 2, half, Math.max(W, H) * 0.78);
      g.addColorStop(0, 'rgba(255,40,60,0)'); g.addColorStop(1, 'rgba(255,30,50,' + red.toFixed(3) + ')');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    }
  }
"""

OCC_OLD = "      // horizontal occlusion clip against the wall depth buffer\n      ctx.save();\n      ctx.beginPath();\n      let segS = null;\n      const L = Math.max(0, Math.floor(left)), R = Math.min(W, Math.ceil(left + dw));\n      for (let col = L; col <= R; col++) {\n        const vis = col < R && pd < zbuf[col];\n        if (vis && segS === null) segS = col;\n        else if (!vis && segS !== null) { ctx.rect(segS, top, col - segS, dh); segS = null; }\n      }\n      if (segS !== null) ctx.rect(segS, top, R - segS, dh);\n      ctx.clip();\n      if (rec && rec.img && rec.img.naturalWidth) {\n        try { ctx.drawImage(rec.img, left, top, dw, dh); } catch (e) { rec.img = null; }\n      }\n      ctx.restore();\n    });\n"
OCC_NEW = r"""      // horizontal occlusion clip against the wall depth buffer
      // build 239: rasterised art carries a glow margin (rec.pad) so glows aren't cut into squares
      const pad = (rec && rec.pad) || 0, ex = dw * pad, ey = dh * pad;
      ctx.save();
      ctx.beginPath();
      let segS = null;
      const L = Math.max(0, Math.floor(left - ex)), R = Math.min(W, Math.ceil(left + dw + ex));
      for (let col = L; col <= R; col++) {
        const vis = col < R && pd < zbuf[col];
        if (vis && segS === null) segS = col;
        else if (!vis && segS !== null) { ctx.rect(segS, top - ey, col - segS, dh + 2 * ey); segS = null; }
      }
      if (segS !== null) ctx.rect(segS, top - ey, R - segS, dh + 2 * ey);
      ctx.clip();
      if (rec && rec.img && rec.img.naturalWidth) {
        if (s2.fx) ctx.filter = s2.fx;   // build 239: hit flash / frozen tint
        try { ctx.drawImage(rec.img, left - ex, top - ey, dw + 2 * ex, dh + 2 * ey); } catch (e) { rec.img = null; }
        ctx.filter = 'none';
      }
      ctx.restore();
    });
    // build 239: shots, bombs and blasts (their DOM nodes sit under this canvas)
    this.bsRayShots(ctx, W, H, half, plane, dir, px, py, zbuf);
"""

RASTER_OLD = "      const svg = '<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"' + w + '\" height=\"' + h + '\"><foreignObject width=\"100%\" height=\"100%\"><div xmlns=\"http://www.w3.org/1999/xhtml\" style=\"width:' + w + 'px;height:' + h + 'px;display:flex;align-items:center;justify-content:center\">' + html + '</div></foreignObject></svg>';\n"
RASTER_NEW = r"""      // build 239: a margin round the art so glows / shadows survive (drawn back out by rec.pad)
      const P = this.RAY_PAD, mw = Math.round(w * P), mh = Math.round(h * P), W2 = w + 2 * mw, H2 = h + 2 * mh;
      rec.pad = P;
      const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="' + W2 + '" height="' + H2 + '"><foreignObject width="100%" height="100%"><div xmlns="http://www.w3.org/1999/xhtml" style="width:' + W2 + 'px;height:' + H2 + 'px;display:flex;align-items:center;justify-content:center"><div style="width:' + w + 'px;height:' + h + 'px;display:flex;align-items:center;justify-content:center;flex:0 0 auto">' + html + '</div></div></foreignObject></svg>';
"""

SELF_TEST = r"""      // Build 239: first-person projection helper, hit / frozen filters, blasts only queue in FPS rooms.
      {
        const p = this.bsRayProj(400, 300, 150, Math.tan(Math.PI / 6), 0, 0, 0, null, 64, 0);
        const p2 = this.bsRayProj(400, 300, 150, Math.tan(Math.PI / 6), 0, 0, 0, null, -64, 0);
        const now = performance.now();
        const r = [!!p && Math.abs(p.pd - 2) < 1e-6 && Math.abs(p.sx - 200) < 1e-6 && p.unit === 150, p2 === null,
          this.bsRayFxOf({ hurtUntil: now + 500 }).indexOf('brightness') === 0, this.bsRayFxOf({ frozenUntil: now + 500 }).indexOf('hue-rotate') > 0,
          this.bsRayFxOf({}) === '', this.RAY_RES_CAP === 800];
        ok('first-person: projection, hit flash, frozen tint', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.18.0', color: '#ff9d5c', rows: [
          ['First-person: straight walls', 'The fisheye is gone \u2014 walls stay straight, their bases meet the floor, and things hide behind walls properly.'],
          ['First-person: see the action', 'Bullets, arrows, missiles, thrown weapons, enemy and turret shots, bombs (with a blinking fuse) and blasts now show in first-person.'],
          ['First-person: feel the hits', 'Enemies flash when hit and turn icy when frozen, a hit marker pops on the crosshair, a red flash when you get hurt and a pulse on your last heart. Melee hits what you look at. Sharper picture, no more square glows.']
        ] },
"""

PATCHES = [
    # fisheye: perpendicular distance from an un-normalised ray
    ("      const rl = Math.hypot(rdx, rdy) || 1;\n      const dx = rdx / rl, dy = rdy / rl;\n",
     "      // build 239: the ray is NOT normalised, so the DDA distance is perpendicular (no fisheye)\n      const dx = rdx, dy = rdy;\n"),
    # enemy billboards carry a filter (hit flash / frozen)
    ("en.color || '#e6604a', (en.scale || 1)); });", "en.color || '#e6604a', (en.scale || 1)); sp[sp.length - 1].fx = this.bsRayFxOf(en); });"),
    (OCC_OLD, OCC_NEW),
    # weapon viewmodel with its glow margin
    ("    if (wrec && wrec.img && wrec.img.naturalWidth) { try { ctx.drawImage(wrec.img, gx, gy, gunW, gunH); } catch (e) { wrec.img = null; } }\n",
     "    if (wrec && wrec.img && wrec.img.naturalWidth) { const wp = wrec.pad || 0; try { ctx.drawImage(wrec.img, gx - gunW * wp, gy - gunH * wp, gunW * (1 + 2 * wp), gunH * (1 + 2 * wp)); } catch (e) { wrec.img = null; } }\n"),
    # overlay after the crosshair
    ("    ctx.fillRect(W / 2 - 5, half, 10, 1); ctx.fillRect(W / 2, half - 5, 1, 10);\n",
     "    ctx.fillRect(W / 2 - 5, half, 10, 1); ctx.fillRect(W / 2, half - 5, 1, 10);\n    this.bsRayOverlay(ctx, W, H, half);   // build 239\n"),
    # sharper picture
    ("    const RES = Math.min(560, Math.max(240, Math.round(dispW)));\n",
     "    const RES = Math.min(this.RAY_RES_CAP, Math.max(240, Math.round(dispW)));   // build 239: was 560\n"),
    # melee aims where you look in first-person
    ("      const inFront = dist < 26 || (this.player.facing > 0 ? dx > -14 : dx < 14);\n",
     "      const _fp = this.roomModeAt(this.state.roomIndex) === 'raycast', _dr = this.player.dir || 0;\n"
     "      // build 239: first-person melee hits a 120-degree cone in front of the camera\n"
     "      const inFront = _fp ? (dist < 18 || dx * Math.cos(_dr) + dy * Math.sin(_dr) > dist * 0.5) : (dist < 26 || (this.player.facing > 0 ? dx > -14 : dx < 14));\n"),
    # hit marker + spark
    ("    en.hurtUntil = t + 200;\n",
     "    en.hurtUntil = t + 200;\n    this._hitMarkAt = performance.now(); this.bsRayFxAdd(en.px + 16, en.py + 16, 12, '#fff2c0', 160, 0);   // build 239\n"),
    # bomb blast flash
    ("    this.log('Boom! \u2738 blast cleared the area', '#ff9d5c');\n",
     "    this.bsRayFxAdd(bx, by, 52, '#ffb347', 420, 0.2);   // build 239: the blast in first-person\n    this.log('Boom! \u2738 blast cleared the area', '#ff9d5c');\n"),
    (RASTER_OLD, RASTER_NEW),
    ("  rasterEl(key, el) {\n", CODE + "  rasterEl(key, el) {\n"),
    # manual row
    ("          ['Floor & ceiling', 'Pick their colours in the FPS card; both fade into distance fog.'],\n",
     "          ['Floor & ceiling', 'Pick their colours in the FPS card; both fade into distance fog.'],\n"
     "          ['Seeing the action', 'Shots, bombs and blasts show in first-person; enemies flash when hit, a hit marker pops on the crosshair, the screen flashes red when you are hurt. Melee hits whatever is in front of the camera.'],\n"),
]

FLOOR_OLD = "      for (let y = 0; y < H; y++) {\n        const isFloor = y > half;\n        const map = isFloor ? (hasFloorTex ? D : null) : (hasCeilTex ? DTm : null);\n        if (!map) continue;\n"
FLOOR_NEW = r"""      // build 239: per-cell texture + rotation looked up once per frame, not once per pixel
      const nCell = mcols * mrows, texF = new Array(nCell), rotF = new Uint8Array(nCell), texC = new Array(nCell), rotC = new Uint8Array(nCell);
      for (let ci = 0; ci < nCell; ci++) {
        const a1 = D[ci], a2 = DTm[ci];
        if (a1) { texF[ci] = this.rayDecorTex(this.decorBase(a1) - 1) || null; rotF[ci] = this.decorRotOf(a1); }
        if (a2) { texC[ci] = this.rayDecorTex(this.decorBase(a2) - 1) || null; rotC[ci] = this.decorRotOf(a2); }
      }
      for (let y = 0; y < H; y++) {
        const isFloor = y > half;
        const map = isFloor ? (hasFloorTex ? D : null) : (hasCeilTex ? DTm : null);
        if (!map) continue;
        const texA = isFloor ? texF : texC, rotA = isFloor ? rotF : rotC;
"""
PIX_OLD = "          const dv = map[cy2 * mcols + cx2]; if (!dv) continue;\n          const tex = this.rayDecorTex(this.decorBase(dv) - 1); if (!tex) continue;\n          const tn = tex.n || 16, tm = tn - 1;\n          let tx = ((fx - cx2) * tn) | 0, ty = ((fy - cy2) * tn) | 0;\n          const rot = this.decorRotOf(dv);\n"
PIX_NEW = "          const ci = cy2 * mcols + cx2, tex = texA[ci]; if (!tex) continue;\n          const tn = tex.n || 16, tm = tn - 1;\n          let tx = ((fx - cx2) * tn) | 0, ty = ((fy - cy2) * tn) | 0;\n          const rot = rotA[ci];\n"

PATCHES += [(FLOOR_OLD, FLOOR_NEW), (PIX_OLD, PIX_NEW)]

# Floor / ceiling cast at half horizontal resolution once the view is wider than 600 px (each
# texel pair is written twice) - the floor art is 16 px per tile, so it looks the same and costs half.
XLOOP_OLD = "        for (let x = 0; x < W; x++, o += 4, fx += stx, fy += sty) {\n"
XLOOP_NEW = "        const FS = W > 600 ? 2 : 1;   // build 239: half-res floor columns on wide views\n        for (let x = 0; x < W; x += FS, o += 4 * FS, fx += stx * FS, fy += sty * FS) {\n"
WRITE_OLD = "          buf[o] = tex[ti] * shade; buf[o + 1] = tex[ti + 1] * shade; buf[o + 2] = tex[ti + 2] * shade; buf[o + 3] = a;\n"
WRITE_NEW = "          const r0 = tex[ti] * shade, g0 = tex[ti + 1] * shade, b0 = tex[ti + 2] * shade;\n          buf[o] = r0; buf[o + 1] = g0; buf[o + 2] = b0; buf[o + 3] = a;\n          if (FS === 2 && x + 1 < W) { buf[o + 4] = r0; buf[o + 5] = g0; buf[o + 6] = b0; buf[o + 7] = a; }\n"
PATCHES += [(XLOOP_OLD, XLOOP_NEW), (WRITE_OLD, WRITE_NEW)]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 239 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.17.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.17.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 238 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 239 bundle")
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
