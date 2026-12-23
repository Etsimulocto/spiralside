"""Patch the spiralside.com BloomStudio bundle from build 239 to build 240: first-person controls.

  FPS - GAME SETTINGS (Map inspector, first-person rooms; one setting for the whole game, saved with
  the project in state.fpsCfg):
  * MOUSE LOOK - click the view to capture the mouse (Esc lets go): the mouse turns, A/D strafe,
    clicking fires. MOUSE SPEED slider, INVERT Y.
  * LOOK UP / DOWN - mouse or right stick tilts the view (y-shear: the horizon moves).
  * FOV slider 45-110 degrees (default 60 = the old view).
  * FILL SCREEN - the first-person view fills the whole play window instead of the room's shape.
  * MINIMAP - off / small / big, north-up, walls, doors, enemies, coins, keys; respects fog.
  * SHARPNESS - low 560 / med 800 / high 1120 px wide.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build240_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.18.0", "2.19.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "239", "240"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# New component methods, inserted just before bsRayFxOf().
# ---------------------------------------------------------------------------------------------
CODE = r"""  // ---- Build 240: first-person game settings, mouse look, minimap ----
  FPS_CFG_DEF = { fov: 60, sens: 50, mouse: true, pitch: true, invert: false, fill: true, map: 'off', res: 'med' };
  FPS_RES = { low: 560, med: 800, high: 1120 };
  bsFpsCfg() {
    // Clamped first-person settings (one set for the whole game).
    const o = Object.assign({}, this.FPS_CFG_DEF, this.state.fpsCfg || {});
    o.fov = Math.max(45, Math.min(110, Number(o.fov) || 60));
    o.sens = Math.max(5, Math.min(200, Number(o.sens) || 50));
    ['mouse', 'pitch', 'invert', 'fill'].forEach(k => { o[k] = !!o[k]; });
    if (['off', 'small', 'big'].indexOf(o.map) < 0) o.map = 'off';
    if (!this.FPS_RES[o.res]) o.res = 'med';
    return o;
  }
  bsFpsSet(k, v) {
    this.setState(s => { const g = Object.assign({}, s.fpsCfg || {}); g[k] = v; return { fpsCfg: g }; });
    clearTimeout(this._fpsCfgT); this._fpsCfgT = setTimeout(() => this.saveState(), 300);
  }
  bsRayResCap() { return this.FPS_RES[this.bsFpsCfg().res] || 800; }
  bsRayLocked() { return !!this._playStage && document.pointerLockElement === this._playStage; }
  bsRayLockTry(e) {
    // First click on a first-person view captures the mouse (it does not fire). True = handled.
    const c = this.bsFpsCfg(), st = this._playStage;
    if (!c.mouse || !this.state.running || this.state.paused || this.state.dialogue || this.roomModeAt(this.state.roomIndex) !== 'raycast') return false;
    if (!st || !e.target || !st.contains(e.target) || this.bsRayLocked()) return false;
    if (e.target.closest && e.target.closest('button,input,select,textarea')) return false;
    if (window.matchMedia && !window.matchMedia('(any-pointer: fine)').matches) return false;
    if (!st.requestPointerLock) return false;
    if (!this._rayMouse) { this._rayMouse = (ev) => this.bsRayMouseMove(ev); document.addEventListener('mousemove', this._rayMouse); }
    try { const p = st.requestPointerLock(); if (p && p.catch) p.catch(() => {}); } catch (err) { return false; }
    return true;
  }
  bsRayMouseMove(e) {
    // Captured mouse: X turns, Y tilts the view (when LOOK UP / DOWN is on).
    if (!this.bsRayLocked()) return;
    if (!this.state.running || this.roomModeAt(this.state.roomIndex) !== 'raycast') { try { document.exitPointerLock(); } catch (x) {} return; }
    if (this.state.paused || this.state.dialogue) return;
    const c = this.bsFpsCfg(), k = 0.0022 * c.sens / 50;
    this.player.dir = (this.player.dir || 0) + (e.movementX || 0) * k;
    if (c.pitch) this._rayPitch = Math.max(-0.5, Math.min(0.5, (this._rayPitch || 0) - (e.movementY || 0) * k * 0.6 * (c.invert ? -1 : 1)));
  }
  bsRayHud(ctx, W, H) {
    // Minimap (north-up, top-right) and the "click to aim" hint.
    const c = this.bsFpsCfg();
    if (c.map !== 'off') {
      const R = Math.round(Math.min(W, H) * (c.map === 'big' ? 0.24 : 0.15)), T = R / 6.5;
      const cx = W - R - 10, cy = R + 10, ppx = (this.player.px + 16) / 32, ppy = (this.player.py + 16) / 32;
      const cols = this.state.cols, rows = this.state.rows, span = Math.ceil(R / T) + 1;
      const fogged = (mx, my) => !!(this._fogAny && this.runFog && this.runFog[my * cols + mx]);
      ctx.save();
      ctx.beginPath(); ctx.arc(cx, cy, R, 0, 6.2832); ctx.fillStyle = 'rgba(8,10,20,0.72)'; ctx.fill(); ctx.clip();
      for (let my = Math.floor(ppy) - span; my <= Math.floor(ppy) + span; my++) {
        if (my < 0 || my >= rows) continue;
        for (let mx = Math.floor(ppx) - span; mx <= Math.floor(ppx) + span; mx++) {
          if (mx < 0 || mx >= cols || fogged(mx, my)) continue;
          const w = this.rayWallAt(mx, my); if (!w) continue;
          const col = w.col || [140, 140, 160], b = w.skin === 'door' ? 1 : 0.75;
          ctx.fillStyle = 'rgb(' + Math.min(255, col[0] * b + 40) + ',' + Math.min(255, col[1] * b + 40) + ',' + Math.min(255, col[2] * b + 50) + ')';
          ctx.fillRect(cx + (mx - ppx) * T, cy + (my - ppy) * T, T + 0.6, T + 0.6);
        }
      }
      const dot = (wx, wy, r, fill) => {
        const mx = Math.floor(wx / 32), my = Math.floor(wy / 32);
        if (mx >= 0 && my >= 0 && mx < cols && my < rows && fogged(mx, my)) return;
        const x = cx + (wx / 32 - ppx) * T, y = cy + (wy / 32 - ppy) * T;
        ctx.fillStyle = fill; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();
      };
      (this.runCoins || []).forEach(o => { if (!o.got) dot(o.cx * 32 + 16, o.cy * 32 + 16, Math.max(1.5, T * 0.16), '#f8d66d'); });
      (this.runKeys || []).forEach(o => { if (!o.got) dot(o.cx * 32 + 16, o.cy * 32 + 16, Math.max(1.8, T * 0.2), '#ffe07a'); });
      (this.runEnemies || []).forEach(en => { if (!en.dead) dot(en.px + 16, en.py + 16, Math.max(2, T * (en.boss ? 0.36 : 0.24)), '#ff5a5a'); });
      // the player: an arrow pointing where you look
      const d = this.player.dir || 0, s = Math.max(4, T * 0.55);
      ctx.fillStyle = '#7ee0ff'; ctx.beginPath();
      ctx.moveTo(cx + Math.cos(d) * s, cy + Math.sin(d) * s);
      ctx.lineTo(cx + Math.cos(d + 2.5) * s * 0.75, cy + Math.sin(d + 2.5) * s * 0.75);
      ctx.lineTo(cx + Math.cos(d - 2.5) * s * 0.75, cy + Math.sin(d - 2.5) * s * 0.75);
      ctx.closePath(); ctx.fill();
      ctx.restore();
      ctx.strokeStyle = 'rgba(255,157,92,0.55)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 6.2832); ctx.stroke();
    }
    if (c.mouse && !this.bsRayLocked() && !this._padConnected && !this.state.paused && !this.state.dialogue
        && !(window.matchMedia && !window.matchMedia('(any-pointer: fine)').matches)) {
      const fs = Math.max(8, Math.round(H * 0.024));
      ctx.font = fs + "px 'Silkscreen', ui-monospace, monospace"; ctx.textAlign = 'center'; ctx.textBaseline = 'top';
      ctx.fillStyle = 'rgba(255,214,170,' + (0.55 + 0.25 * Math.sin(performance.now() / 400)).toFixed(2) + ')';
      ctx.fillText('CLICK TO AIM WITH THE MOUSE', W / 2, Math.round(H * 0.03));
      ctx.textAlign = 'start'; ctx.textBaseline = 'alphabetic';
    }
  }
  bsFpsCfgUI() {
    // FPS - GAME SETTINGS box in the Map inspector (first-person rooms).
    const h = React.createElement, c = this.bsFpsCfg(), A = '#ff9d5c';
    const lab = (t, tip) => h('span', { title: tip, style: { flex: '0 0 auto', minWidth: '74px', fontSize: '8px', letterSpacing: '1px', color: '#8f93af', cursor: 'help' } }, t);
    const slider = (t, tip, k, mn, mx, txt) => h('div', { 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '7px' } }, lab(t, tip),
      h('input', { type: 'range', min: mn, max: mx, value: c[k], onChange: (e) => this.bsFpsSet(k, +e.target.value), style: { flex: 1, minWidth: 0, accentColor: A } }),
      h('span', { style: { flex: '0 0 auto', minWidth: '30px', textAlign: 'right', fontSize: '9px', color: '#e7e2f5' } }, txt));
    const chip = (t, tip, on, fn) => h('button', { type: 'button', title: tip, onClick: fn,
      style: { padding: '5px 4px', border: '1px solid ' + (on ? A : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(255,157,92,0.14)' : '#20243b', color: on ? A : '#7a7f9c', fontSize: '8px', letterSpacing: '0.5px', cursor: 'pointer', fontFamily: 'inherit' } }, t);
    const pick = (t, tip, k, opts) => h('div', { 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '7px' } }, lab(t, tip),
      h('div', { 'data-secskip': '1', style: { flex: 1, display: 'grid', gridTemplateColumns: 'repeat(' + opts.length + ',1fr)', gap: '4px' } },
        opts.map(o => chip(o[1], o[2], c[k] === o[0], () => this.bsFpsSet(k, o[0])))));
    return h('div', { 'data-fps-cfg': '1', 'data-secskip': '1', style: { marginTop: '14px', paddingTop: '10px', borderTop: '1px solid #5a3a1e' } },
      h('div', { 'data-secskip': '1', title: 'These apply to every first-person room in the game.', style: { fontSize: '11px', letterSpacing: '1px', color: A, marginBottom: '10px', cursor: 'help' } }, '\u25c8 FPS \u00b7 GAME SETTINGS'),
      slider('FOV', 'How wide the camera sees. 60 is the classic look; 90+ feels fast and wide.', 'fov', 45, 110, c.fov + '\u00b0'),
      slider('MOUSE SPEED', 'How fast the captured mouse turns the camera.', 'sens', 5, 200, String(c.sens)),
      h('div', { 'data-secskip': '1', style: { display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: '4px', marginBottom: '8px' } },
        chip('MOUSE LOOK', 'Click the view to capture the mouse: it turns, A/D strafe, click fires. Esc lets go.', c.mouse, () => this.bsFpsSet('mouse', !c.mouse)),
        chip('LOOK UP / DOWN', 'Mouse or right stick tilts the view up and down.', c.pitch, () => this.bsFpsSet('pitch', !c.pitch)),
        chip('INVERT Y', 'Push the mouse forward to look down (flight style).', c.invert, () => this.bsFpsSet('invert', !c.invert)),
        chip('FILL SCREEN', 'The first-person view fills the whole play window, not just the room\u2019s shape.', c.fill, () => this.bsFpsSet('fill', !c.fill))),
      pick('MINIMAP', 'A small north-up map in the corner: walls, doors, enemies, coins and keys (fog stays hidden).', 'map', [['off', 'OFF', 'No minimap'], ['small', 'SMALL', 'Small minimap'], ['big', 'BIG', 'Big minimap']]),
      pick('SHARPNESS', 'Pixels across the view. HIGH looks crisp on big screens; LOW runs on slow machines.', 'res', [['low', 'LOW', '560 px wide'], ['med', 'MED', '800 px wide'], ['high', 'HIGH', '1120 px wide']]));
  }
"""

SELF_TEST = r"""      // Build 240: first-person settings clamp and default to the old view.
      {
        const keep = this.state.fpsCfg;
        let r = [];
        try {
          this.state.fpsCfg = null; const D = this.bsFpsCfg();
          r.push(D.fov === 60 && D.map === 'off' && D.res === 'med' && this.bsRayResCap() === 800);
          this.state.fpsCfg = { fov: 500, sens: -3, map: 'huge', res: 'high' }; const C = this.bsFpsCfg();
          r.push(C.fov === 110 && C.sens === 5 && C.map === 'off' && this.bsRayResCap() === 1120);
          r.push(typeof this.bsFpsCfgUI() === 'object', this.bsRayLocked() === false);
        } finally { this.state.fpsCfg = keep; }
        ok('first-person settings: defaults, clamps, UI', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.19.0', color: '#ff9d5c', rows: [
          ['Mouse look', 'First-person: click the view to capture the mouse \u2014 it turns, A/D strafe, click fires, Esc lets go. Mouse speed + invert Y.'],
          ['Look up & down', 'The mouse or the right stick tilts the view.'],
          ['FOV, fill & sharpness', 'Map \u203a FPS \u00b7 GAME SETTINGS: field of view 45\u2013110\u00b0, fill the whole play window, and LOW / MED / HIGH sharpness.'],
          ['Minimap', 'Off, small or big \u2014 walls, doors, enemies, coins and keys, north-up. Fog stays hidden.']
        ] },
"""

PATCHES = [
    ("  bsRayFxOf(en) {\n", CODE + "  bsRayFxOf(en) {\n"),
    # pitch moves the horizon; FOV from settings; floor distance uses the screen middle
    ("    const W = cv.width, H = cv.height, half = H / 2;\n",
     "    const W = cv.width, H = cv.height, _fc = this.bsFpsCfg();\n    const half = Math.round(H / 2 + (_fc.pitch ? (this._rayPitch || 0) : 0) * H);   // build 240: look up / down moves the horizon\n"),
    ("    const fov = Math.PI / 3, plane = Math.tan(fov / 2);\n",
     "    const fov = _fc.fov * Math.PI / 180, plane = Math.tan(fov / 2);   // build 240: FOV setting\n"),
    ("        const rowDist = half / p;\n", "        const rowDist = (H / 2) / p;   // build 240: camera height stays mid-screen when the view tilts\n"),
    # minimap + hint
    ("    this.bsRayOverlay(ctx, W, H, half);   // build 239\n",
     "    this.bsRayOverlay(ctx, W, H, half);   // build 239\n    this.bsRayHud(ctx, W, H);   // build 240: minimap + mouse hint\n"),
    # sharpness
    ("    const RES = Math.min(this.RAY_RES_CAP, Math.max(240, Math.round(dispW)));   // build 239: was 560\n",
     "    const RES = Math.min(this.bsRayResCap(), Math.max(240, Math.round(dispW)));   // build 240: SHARPNESS setting\n"),
    # fill screen (static camera branch)
    ("      return rayMode ? this.rayWrap(outer, bw * scale, bh * scale) : outer;\n",
     "      if (rayMode && this.bsFpsCfg().fill) {   // build 240: FILL SCREEN\n"
     "        const fw = fs ? window.innerWidth : (availW + 24), fh = fs ? (window.innerHeight - 64) : availH;\n"
     "        return this.rayWrap(outer, Math.max(bw * scale, fw), Math.max(bh * scale, fh));\n"
     "      }\n"
     "      return rayMode ? this.rayWrap(outer, bw * scale, bh * scale) : outer;\n"),
    # first click captures the mouse
    ("      if (e && e.type === 'mousedown' && e.button === 0 && this.state.running && this._playStage && e.target && this._playStage.contains(e.target)) {\n",
     "      if (e && e.type === 'mousedown' && e.button === 0 && this.bsRayLockTry(e)) return;   // build 240: capture, don't fire\n"
     "      if (e && e.type === 'mousedown' && e.button === 0 && this.state.running && this._playStage && e.target && this._playStage.contains(e.target)) {\n"),
    # captured mouse: A/D strafe; right stick tilts
    ("        if (k.has('arrowleft') || k.has('a')) turn -= 1;\n        if (k.has('arrowright') || k.has('d')) turn += 1;\n",
     "        const _ml = this.bsRayLocked();   // build 240: with the mouse captured, A/D strafe\n"
     "        if (k.has('arrowleft') || (!_ml && k.has('a'))) turn -= 1;\n        if (k.has('arrowright') || (!_ml && k.has('d'))) turn += 1;\n"
     "        if (_ml && k.has('a')) strafe -= 1;\n        if (_ml && k.has('d')) strafe += 1;\n"),
    ("          fwd += -ly; strafe += lx; turn += rx;\n",
     "          fwd += -ly; strafe += lx; turn += rx;\n"
     "          { const _c = this.bsFpsCfg(); if (_c.pitch) { const ry = dz(this.padAxis(pad, 3), 0.34); if (ry) this._rayPitch = Math.max(-0.5, Math.min(0.5, (this._rayPitch || 0) - ry * 1.3 * dt * (_c.invert ? -1 : 1))); } }   // build 240\n"),
    # leaving play lets the mouse go
    ("    this._fogSeen = null;\n    this._mouseFire = false;\n",
     "    this._fogSeen = null;\n    this._mouseFire = false;\n    this._rayPitch = 0; if (this.bsRayLocked()) { try { document.exitPointerLock(); } catch (e) {} }   // build 240\n"),
    # the DOM crosshair is not used in first-person (the view draws its own)
    ("  updateCrosshair() {\n    const el = this._crossEl, st = this._playStage;\n    if (!el) return;\n",
     "  updateCrosshair() {\n    const el = this._crossEl, st = this._playStage;\n    if (!el) return;\n"
     "    if (this.state.running && this.roomModeAt(this.state.roomIndex) === 'raycast') { el.style.display = 'none'; if (st) st.style.cursor = this.bsRayLocked() ? '' : 'crosshair'; return; }   // build 240\n"),
    # settings box in the FPS card
    ("                  </sc-for>\n                </div>\n              </div>\n            </sc-if>\n            <div title=\"Time-scale for this room",
     "                  </sc-for>\n                </div>\n                {{ fpsCfgEl }}\n              </div>\n            </sc-if>\n            <div title=\"Time-scale for this room"),
    ("      rayCeilOptions:", "      fpsCfgEl: roomMode === 'raycast' ? this.bsFpsCfgUI() : null,\n      rayCeilOptions:"),
    # saved with the project
    ("'gearTune','powerTune','bgFloors',", "'gearTune','powerTune','bgFloors','fpsCfg',"),
    ("      bgFloors: this.state.bgFloors || [],\n", "      bgFloors: this.state.bgFloors || [],\n      fpsCfg: this.state.fpsCfg || null,\n"),
    ("          if (Array.isArray(d.bgFloors))", "          if (d.fpsCfg && typeof d.fpsCfg === 'object') next.fpsCfg = d.fpsCfg;\n          if (Array.isArray(d.bgFloors))"),
    # manual
    ("          ['Seeing the action',",
     "          ['Mouse look', 'Click the view to capture the mouse: it turns and tilts, A/D strafe, click fires, Esc lets go. FPS \\u00b7 GAME SETTINGS (Map inspector) sets FOV, mouse speed, invert Y, look up/down, fill screen, minimap and sharpness for every first-person room.'],\n"
     "          ['Seeing the action',"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 240 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.18.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.18.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 239 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 240 bundle")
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
