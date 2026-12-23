"""Patch the spiralside.com BloomStudio bundle from build 243 to build 244: the minimap is a HUD badge.

  * New HUD badge kind MINIMAP: drag it anywhere, size it with Scale, colour its ring, hide it with
    the eye - like any badge. Works in every room mode (top-down and side-scroll too), north-up,
    walls, doors, enemies, coins and keys, fog stays hidden.
  * FPS - GAME SETTINGS > + PUT THE MINIMAP ON THE HUD adds one (top right). While a MINIMAP badge
    is on the HUD, the fixed first-person corner map steps aside.
  * HUD tool in a first-person room shows the first-person view (from the spawn point) instead of
    the flat map, so badges are placed over what the player will actually see.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build244_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.21.0", "2.22.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "243", "244"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The build 240-242 first-person HUD painter, replaced whole: the minimap drawing becomes a shared helper.
RAYHUD_OLD = '  bsRayHud(ctx, W, H) {\n    // Minimap (north-up, top-right) and the "click to aim" hint.\n    const c = this.bsFpsCfg();\n    if (c.map !== \'off\') {\n      const R = Math.round(Math.min(W, H) * (c.map === \'big\' ? 0.24 : 0.15)), T = R / 6.5;\n      // build 242: MAP CORNER\n      const cx = c.mapPos[1] === \'l\' ? R + 10 : W - R - 10, cy = c.mapPos[0] === \'b\' ? H - R - 10 : R + 10, ppx = (this.player.px + 16) / 32, ppy = (this.player.py + 16) / 32;\n      const cols = this.state.cols, rows = this.state.rows, span = Math.ceil(R / T) + 1;\n      const fogged = (mx, my) => !!(this._fogAny && this.runFog && this.runFog[my * cols + mx]);\n      ctx.save();\n      ctx.beginPath(); ctx.arc(cx, cy, R, 0, 6.2832); ctx.fillStyle = \'rgba(8,10,20,0.72)\'; ctx.fill(); ctx.clip();\n      for (let my = Math.floor(ppy) - span; my <= Math.floor(ppy) + span; my++) {\n        if (my < 0 || my >= rows) continue;\n        for (let mx = Math.floor(ppx) - span; mx <= Math.floor(ppx) + span; mx++) {\n          if (mx < 0 || mx >= cols || fogged(mx, my)) continue;\n          const w = this.rayWallAt(mx, my); if (!w) continue;\n          const col = w.col || [140, 140, 160], b = w.skin === \'door\' ? 1 : 0.75;\n          ctx.fillStyle = \'rgb(\' + Math.min(255, col[0] * b + 40) + \',\' + Math.min(255, col[1] * b + 40) + \',\' + Math.min(255, col[2] * b + 50) + \')\';\n          ctx.fillRect(cx + (mx - ppx) * T, cy + (my - ppy) * T, T + 0.6, T + 0.6);\n        }\n      }\n      const dot = (wx, wy, r, fill) => {\n        const mx = Math.floor(wx / 32), my = Math.floor(wy / 32);\n        if (mx >= 0 && my >= 0 && mx < cols && my < rows && fogged(mx, my)) return;\n        const x = cx + (wx / 32 - ppx) * T, y = cy + (wy / 32 - ppy) * T;\n        ctx.fillStyle = fill; ctx.beginPath(); ctx.arc(x, y, r, 0, 6.2832); ctx.fill();\n      };\n      (this.runCoins || []).forEach(o => { if (!o.got) dot(o.cx * 32 + 16, o.cy * 32 + 16, Math.max(1.5, T * 0.16), \'#f8d66d\'); });\n      (this.runKeys || []).forEach(o => { if (!o.got) dot(o.cx * 32 + 16, o.cy * 32 + 16, Math.max(1.8, T * 0.2), \'#ffe07a\'); });\n      (this.runEnemies || []).forEach(en => { if (!en.dead) dot(en.px + 16, en.py + 16, Math.max(2, T * (en.boss ? 0.36 : 0.24)), \'#ff5a5a\'); });\n      // the player: an arrow pointing where you look\n      const d = this.player.dir || 0, s = Math.max(4, T * 0.55);\n      ctx.fillStyle = \'#7ee0ff\'; ctx.beginPath();\n      ctx.moveTo(cx + Math.cos(d) * s, cy + Math.sin(d) * s);\n      ctx.lineTo(cx + Math.cos(d + 2.5) * s * 0.75, cy + Math.sin(d + 2.5) * s * 0.75);\n      ctx.lineTo(cx + Math.cos(d - 2.5) * s * 0.75, cy + Math.sin(d - 2.5) * s * 0.75);\n      ctx.closePath(); ctx.fill();\n      ctx.restore();\n      ctx.strokeStyle = \'rgba(255,157,92,0.55)\'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 6.2832); ctx.stroke();\n    }\n    if (c.mouse && !this.bsRayLocked() && !this._padConnected && !this.state.paused && !this.state.dialogue\n        && !(window.matchMedia && !window.matchMedia(\'(any-pointer: fine)\').matches)) {\n      const fs = Math.max(8, Math.round(H * 0.024));\n      ctx.font = fs + "px \'Silkscreen\', ui-monospace, monospace"; ctx.textAlign = \'center\'; ctx.textBaseline = \'top\';\n      ctx.fillStyle = \'rgba(255,214,170,\' + (0.55 + 0.25 * Math.sin(performance.now() / 400)).toFixed(2) + \')\';\n      ctx.fillText(\'CLICK TO AIM WITH THE MOUSE\', W / 2, Math.round(H * 0.03));\n      ctx.textAlign = \'start\'; ctx.textBaseline = \'alphabetic\';\n    }\n  }\n'
RAYHUD_NEW = r"""  bsRayHud(ctx, W, H) {
    // First-person corner minimap (unless the HUD has a MINIMAP badge) and the "click to aim" hint.
    const c = this.bsFpsCfg();
    if (c.map !== 'off' && !this.bsHudHasMap()) {
      const R = Math.round(Math.min(W, H) * (c.map === 'big' ? 0.24 : 0.15));
      const cx = c.mapPos[1] === 'l' ? R + 10 : W - R - 10, cy = c.mapPos[0] === 'b' ? H - R - 10 : R + 10;
      this.bsMiniMapDraw(ctx, cx, cy, R, 'rgba(255,157,92,0.55)');
    }
    if (this.state.running && c.mouse && !this.bsRayLocked() && !this._padConnected && !this.state.paused && !this.state.dialogue
        && !(window.matchMedia && !window.matchMedia('(any-pointer: fine)').matches)) {
      const fs = Math.max(8, Math.round(H * 0.024));
      ctx.font = fs + "px 'Silkscreen', ui-monospace, monospace"; ctx.textAlign = 'center'; ctx.textBaseline = 'top';
      ctx.fillStyle = 'rgba(255,214,170,' + (0.55 + 0.25 * Math.sin(performance.now() / 400)).toFixed(2) + ')';
      ctx.fillText('CLICK TO AIM WITH THE MOUSE', W / 2, Math.round(H * 0.03));
      ctx.textAlign = 'start'; ctx.textBaseline = 'alphabetic';
    }
  }
  bsMiniMapAnchor() {
    // Where the map centres when nobody is playing: the SPAWN marker, else the room's spawn point.
    const s = this.state, sp = (s.entities || []).find(e => e.type === 'spawn');
    if (sp) return { px: sp.cx * 32, py: sp.cy * 32 };
    try { return this.findSpawn(s.mapTiles, s.cols, s.rows, []); } catch (e) { return { px: 64, py: 64 }; }
  }
  bsMiniMapDraw(ctx, cx, cy, R, ring) {
    // Build 244: one round, north-up minimap (first-person corner map and the HUD MINIMAP badge).
    const T = R / 6.5, p = (this.state.running && this.player) ? this.player : (this.player || this.bsMiniMapAnchor());
    const ppx = (p.px + 16) / 32, ppy = (p.py + 16) / 32;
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
      ctx.fillStyle = fill; ctx.beginPath(); ctx.arc(cx + (wx / 32 - ppx) * T, cy + (wy / 32 - ppy) * T, r, 0, 6.2832); ctx.fill();
    };
    if (this.state.running) {
      (this.runCoins || []).forEach(o => { if (!o.got) dot(o.cx * 32 + 16, o.cy * 32 + 16, Math.max(1.5, T * 0.16), '#f8d66d'); });
      (this.runKeys || []).forEach(o => { if (!o.got) dot(o.cx * 32 + 16, o.cy * 32 + 16, Math.max(1.8, T * 0.2), '#ffe07a'); });
      (this.runEnemies || []).forEach(en => { if (!en.dead) dot(en.px + 16, en.py + 16, Math.max(2, T * (en.boss ? 0.36 : 0.24)), '#ff5a5a'); });
    } else {
      (this.state.entities || []).forEach(e => {   // editor preview: what is placed
        const col = e.type === 'coin' ? '#f8d66d' : e.type === 'key' ? '#ffe07a' : (e.type === 'slime' || e.type === 'boss') ? '#ff5a5a' : null;
        if (col) dot(e.cx * 32 + 16, e.cy * 32 + 16, Math.max(1.6, T * (e.type === 'boss' ? 0.36 : 0.2)), col);
      });
    }
    // the player: an arrow where you look (first-person) or move, else a dot
    let d = null;
    if (this.roomModeAt(this.state.roomIndex) === 'raycast') d = p.dir || 0;
    else if (this._lastDx || this._lastDy) d = Math.atan2(this._lastDy || 0, this._lastDx || 0);
    const s = Math.max(4, T * 0.55);
    ctx.fillStyle = '#7ee0ff'; ctx.beginPath();
    if (d == null) ctx.arc(cx, cy, s * 0.5, 0, 6.2832);
    else {
      ctx.moveTo(cx + Math.cos(d) * s, cy + Math.sin(d) * s);
      ctx.lineTo(cx + Math.cos(d + 2.5) * s * 0.75, cy + Math.sin(d + 2.5) * s * 0.75);
      ctx.lineTo(cx + Math.cos(d - 2.5) * s * 0.75, cy + Math.sin(d - 2.5) * s * 0.75);
      ctx.closePath();
    }
    ctx.fill();
    ctx.restore();
    ctx.strokeStyle = ring || 'rgba(255,157,92,0.55)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 6.2832); ctx.stroke();
  }
  bsHudHasMap() {
    // Is a visible MINIMAP badge on the HUD? (cached per HUD config)
    const h = this.state.hud;
    if (this._hmK === h && this._hmV != null) return this._hmV;
    const z = (this.hudCfg().zones || {});
    this._hmK = h; this._hmV = this.HUD_ZONES.some(k => (z[k] || []).some(b => b.kind === 'minimap' && !b.off));
    return this._hmV;
  }
  bsHudAddMap() {
    // FPS - GAME SETTINGS button: put a MINIMAP badge on the HUD (top right).
    if (this.bsHudHasMap()) { this.log('The minimap is already a HUD badge \u2014 tool 14 \u00b7 HUD to move or size it.', '#37d0ff'); return; }
    const id = 'b' + Math.random().toString(36).slice(2, 7);   // starts inside the screen, under the corner buttons
    this.hudMutate(cfg => { cfg.zones.topRight = (cfg.zones.topRight || []).concat([{ id: id, kind: 'minimap', color: 'electricTeal', show: 'always', pos: { x: 0.985, y: 0.09, ax: 1, ay: 0 } }]); });
    this.log('Minimap is on the HUD (top right) \u2014 drag it and size it in tool 14 \u00b7 HUD', '#37d0ff');
  }
  bsHudMapPaint(rec) {
    // HUD MINIMAP badge: a canvas in the badge, redrawn every paint.
    const b = rec.cfg, S = Math.max(48, Math.round(120 * this.bsHudScale(b)));
    rec.el.style.display = 'inline-flex'; rec.el.style.opacity = '1';
    const host = rec.valEl || rec.el;
    if (!rec.mapCv || rec.mapCv.parentNode !== host) {
      host.innerHTML = ''; const cv = document.createElement('canvas'); cv.style.display = 'block'; host.appendChild(cv); rec.mapCv = cv;
    }
    const cv = rec.mapCv, dpr = Math.min(2, window.devicePixelRatio || 1);
    if (cv.width !== Math.round(S * dpr)) { cv.width = Math.round(S * dpr); cv.height = Math.round(S * dpr); cv.style.width = S + 'px'; cv.style.height = S + 'px'; }
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, S, S);
    this.bsMiniMapDraw(g, S / 2, S / 2, S / 2 - 2, this.hudColor(b.color));
  }
  bsRayPreviewDraw() {
    // HUD tool in a first-person room: draw the view from the spawn point so badges sit over the real thing.
    if (this.state.running || !this._rayCanvas || this.roomModeAt(this.state.roomIndex) !== 'raycast') return;
    const a = this.bsMiniMapAnchor(), keepDir = this.player ? (this.player.dir || 0) : 0;
    this.player = { px: a.px, py: a.py, facing: 1, dir: keepDir };
    try { this.drawRaycaster(); } catch (e) {}
  }
"""

SELF_TEST = r"""      // Build 244: the minimap draws on any canvas; MINIMAP is a HUD badge kind.
      {
        const cv = document.createElement('canvas'); cv.width = 80; cv.height = 80; let drew = true;
        try { this.bsMiniMapDraw(cv.getContext('2d'), 40, 40, 38, '#37d0ff'); } catch (e) { drew = false; }
        const r = [drew, this.HUD_KINDS.indexOf('minimap') >= 0, typeof this.bsHudHasMap() === 'boolean', !!this.bsMiniMapAnchor()];
        ok('minimap HUD badge', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.22.0', color: '#37d0ff', rows: [
          ['Minimap on the HUD', 'New HUD badge kind MINIMAP \u2014 drag it anywhere, size it, colour its ring, hide it with the eye. Works in every room. FPS \u00b7 GAME SETTINGS \u203a + PUT THE MINIMAP ON THE HUD adds one.'],
          ['HUD tool shows first person', 'In a first-person room the HUD tool shows the first-person view, so badges land where the player will see them.']
        ] },
"""

PATCHES = [
    (RAYHUD_OLD, RAYHUD_NEW),
    ("  HUD_KINDS = ['pips', 'count', 'fraction', 'bar', 'label', 'flag', 'timer', 'list', 'button'];\n",
     "  HUD_KINDS = ['pips', 'count', 'fraction', 'bar', 'label', 'flag', 'timer', 'list', 'button', 'minimap'];   // build 244: minimap\n"),
    ("    if (b.kind === 'list') return (this.HUD_LISTS[b.of] || b.of || 'list');\n",
     "    if (b.kind === 'list') return (this.HUD_LISTS[b.of] || b.of || 'list');\n    if (b.kind === 'minimap') return 'Minimap';   // build 244\n"),
    ("    if (b.kind === 'list') return this.paintHudList(rec);\n",
     "    if (b.kind === 'list') return this.paintHudList(rec);\n    if (b.kind === 'minimap') return this.bsHudMapPaint(rec);   // build 244\n"),
    # HUD tool: first-person view in a first-person room
    ("    const rayMode = running && this.roomModeAt(this.state.roomIndex) === 'raycast';\n",
     "    const rayMode = (running || !!this._hudPreview) && this.roomModeAt(this.state.roomIndex) === 'raycast';   // build 244: HUD tool too\n"),
    ("      key: 'raycv', ref: (el) => { if (el) this._rayCanvas = el; }, width: cw, height: ch,\n",
     "      key: 'raycv', ref: (el) => { if (el) { this._rayCanvas = el; if (!this.state.running) { cancelAnimationFrame(this._rayPvRaf); this._rayPvRaf = requestAnimationFrame(() => this.bsRayPreviewDraw()); } } }, width: cw, height: ch,\n"),
    # FPS settings button
    ("      pick('MAP CORNER',",
     "      h('button', { type: 'button', 'data-hud-addmap': '1', onClick: () => this.bsHudAddMap(), title: 'A MINIMAP badge can be dragged anywhere and sized in tool 14 \\u00b7 HUD. While it is on the HUD, the corner map steps aside.',\n"
     "        style: { width: '100%', marginBottom: '7px', padding: '6px', border: '1px solid #37d0ff', borderRadius: '3px', background: 'rgba(55,208,255,0.08)', color: '#37d0ff', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } },\n"
     "        this.bsHudHasMap() ? '\\u2713 MINIMAP IS A HUD BADGE \\u00b7 tool 14 to move it' : '+ PUT THE MINIMAP ON THE HUD'),\n"
     "      pick('MAP CORNER',"),
    # manual
    ("          ['Mouse look', 'Click the view",
     "          ['Minimap badge', 'HUD kind MINIMAP (or FPS \\u00b7 GAME SETTINGS \\u203a + PUT THE MINIMAP ON THE HUD): drag and size it like any badge; it works in every room. The HUD tool shows first-person rooms in first person.'],\n"
     "          ['Mouse look', 'Click the view"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 244 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.21.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.21.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 243 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 244 bundle")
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
