"""Patch the spiralside.com BloomStudio bundle from build 259 to build 260: the crosshair follows your aim.

  Bug: the first-person crosshair was drawn on the horizon line (eye level), so with LOOK UP / DOWN it slid up
  and down the screen with the horizon instead of staying where you look, and shots always flew level.
  Now, in every first-person room (flat ones too):
    - the crosshair, hit marker and hurt vignette sit at the centre of the screen,
    - a shot leaves along the look: with nothing in the sights it flies up / down exactly through the
      crosshair (slope = look pitch); with a monster near the line of fire it auto-aims at it (as before
      in height rooms), so aiming stays forgiving,
    - shots only hit what they are level with, and draw at their real height.
  Height-room ledges / pickups stay as they were. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build260_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.29.4", "2.29.5"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "259", "260"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: an untargeted shot climbs with the look pitch at the rate that keeps it on the crosshair.
SELF_TEST = r"""      // Build 260: shots follow the look; the crosshair is the screen centre.
      {
        const keep = { en: this.runEnemies, p: this.player, pitch: this._rayPitch, rooms: this.state.rooms, ri: this.state.roomIndex };
        let r = [];
        try {
          this.runEnemies = []; this.player = Object.assign({}, this.player || {}, { z: 0 }); this._rayPitch = 0.1;
          const ar = { x: 0, y: 0, dx: 320, dy: 0 };
          this.bsRayArrowZ(ar, 0);
          const on = !!this.bsFpsCfg().pitch;
          r.push(Math.abs(ar.rvz - (on ? 0.1 / 32 : 0)) < 1e-9, Math.abs(ar.rz - 0.43) < 1e-9);
        } finally { this.runEnemies = keep.en; this.player = keep.p; this._rayPitch = keep.pitch; }
        r.push(String(this.drawRaycaster).indexOf('ctx.fillRect(W / 2 - 5, H / 2, 10, 1)') >= 0);
        ok('crosshair at screen centre, shots follow the look', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.29.5', color: '#d85cff', rows: [
          ['Aim up and down', 'First-person: the crosshair now stays in the middle of the screen and your shots go where it points \u2014 look up to shoot up, down to shoot down. A monster close to the crosshair is still auto-aimed, so you do not have to be exact.']
        ] },
"""

PATCHES = [
    # 1. Crosshair + overlay at the screen centre (not the horizon).
    ("    ctx.fillRect(W / 2 - 5, half, 10, 1); ctx.fillRect(W / 2, half - 5, 1, 10);\n    this.bsRayOverlay(ctx, W, H, half);   // build 239\n",
     "    ctx.fillRect(W / 2 - 5, H / 2, 10, 1); ctx.fillRect(W / 2, H / 2 - 5, 1, 10);   // build 260: the crosshair is where you look\n    this.bsRayOverlay(ctx, W, H, H / 2);   // build 239 (260: centred on the crosshair)\n"),
    # 2. First-person on/off flag next to the heights flag.
    ("      this._rayHOn = this.roomModeAt(this.state.roomIndex) === 'raycast' && !!this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]);   // build 250\n",
     "      this._rayHOn = this.roomModeAt(this.state.roomIndex) === 'raycast' && !!this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]);   // build 250\n"
     "      this._rayOn = this.roomModeAt(this.state.roomIndex) === 'raycast';   // build 260: shots carry height in every first-person room\n"),
    # 3. Shot height works in flat rooms too (floor 0), and its climb matches the crosshair.
    ("    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);\n    if (!F) return false;\n    const hC = this.bsRayHeight(room), sp = Math.hypot(ar.dx, ar.dy) || 1;\n",
     "    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);   // build 260: F null = flat room (floor 0)\n    const hC = this.bsRayHeight(room), sp = Math.hypot(ar.dx, ar.dy) || 1;\n"),
    ("      const p = this.player || {}; ar.rz = (p.z || 0) + 0.43; ar.rvz = (this._rayPitch || 0) * 2 / 32;   // per px of travel; no target = follow the look\n",
     "      const p = this.player || {}; ar.rz = (p.z || 0) + 0.43; ar.rvz = (this.bsFpsCfg().pitch ? (this._rayPitch || 0) : 0) / 32;   // per px of travel; no target = straight through the crosshair (build 260)\n"),
    ("    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);\n    if (!F) return false;\n    const hC = this.bsRayHeight(room), sp = Math.hypot(s.dx, s.dy) || 1, p = this.player || {};\n",
     "    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);   // build 260: F null = flat room\n    const hC = this.bsRayHeight(room), sp = Math.hypot(s.dx, s.dy) || 1, p = this.player || {};\n"),
    # 4. Use the first-person flag (not the heights flag) for shot height, hits and drawing.
    ("      const hitWall = !ar.back && (_wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy)) || (this._rayHOn && !ar.foe && this.bsRayArrowZ(ar, dt)));   // build 252",
     "      const hitWall = !ar.back && (_wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy)) || (this._rayOn && !ar.foe && this.bsRayArrowZ(ar, dt)));   // build 252 / 260"),
    ("      const _aF = (this._rayHOn && ar.rz != null) ? this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]) : null, _aH = _aF ? this.bsRayHeight((this.state.rooms || [])[this.state.roomIndex]) : 1;   // build 252\n",
     "      const _aOn = this._rayOn && ar.rz != null, _aF = _aOn ? this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]) : null, _aH = _aOn ? this.bsRayHeight((this.state.rooms || [])[this.state.roomIndex]) : 1;   // build 252 / 260\n"),
    ("        if (_aF) { const b = this.bsRayEnBody(en, _aF, _aH); if (!this.bsRayZIn(ar.rz, b[0], b[1])) return; }",
     "        if (_aOn) { const b = this.bsRayEnBody(en, _aF, _aH); if (!this.bsRayZIn(ar.rz, b[0], b[1])) return; }"),
    ("(this._rayHOn && this.bsRayFoeZ(s, dt));   // build 252\n",
     "(this._rayOn && this.bsRayFoeZ(s, dt));   // build 252 / 260\n"),
    ("        if (d < 16 && (!this._rayHOn || s.rz == null || this.bsRayZIn(s.rz, this.player.z || 0, 0.9))) {",
     "        if (d < 16 && (!this._rayOn || s.rz == null || this.bsRayZIn(s.rz, this.player.z || 0, 0.9))) {"),
    ("y0: 0.07, z: (this._rayHOn && a.rz != null) ? a.rz : null }));",
     "y0: 0.07, z: (this._rayOn && a.rz != null) ? a.rz : null }));"),
    ("      list.push({ x: s.x + 6, y: s.y + 6, r: 5, col: s._rc, y0: 0.05, z: (this._rayHOn && s.rz != null) ? s.rz : null });",
     "      list.push({ x: s.x + 6, y: s.y + 6, r: 5, col: s._rc, y0: 0.05, z: (this._rayOn && s.rz != null) ? s.rz : null });"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 260 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.4'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.4'")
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
