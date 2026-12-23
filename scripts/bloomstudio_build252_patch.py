"""Patch the spiralside.com BloomStudio bundle from build 251 to build 252: heights for shots, pickups and flyers.

  First-person rooms with floor heights (build 250) now treat height properly for:
    - Shots. Every hero shot and monster shot carries a height. A hero shot aims up / down at the monster
      nearest the line of fire (Doom-style vertical auto-aim; with nothing to aim at it follows the look
      pitch); a monster shot aims at the hero. A shot that meets a ledge taller than itself stops there,
      and it only hits a body it is level with. Shots draw at their height and hide behind ledges.
    - Pickups. Coins, keys, hearts, potions, ammo, bombs, weapons and power-ups on a ledge (or down in a
      pit) can only be picked up from their own height (within 0.6 of a block).
    - Flyers. Flying monsters (behavior Fly, a boss phase that flies / floats, or an FPS LIFT above 0)
      cross cliffs freely; walkers still stop at edges taller than half a block.
    - Bombs sit on the floor of their cell.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build252_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.27.0", "2.28.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "251", "252"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: flyer rule, body height window, and the pickup gate restores everything it hides.
SELF_TEST = r"""      // Build 252: heights for shots, pickups and flyers.
      {
        let r = [];
        r.push(this.bsRayEnFlies({ behavior: 'fly' }) === true, this.bsRayEnFlies({ behavior: 'chase' }) === false, this.bsRayEnFlies({ ax: { mv: 'float' } }) === true);
        r.push(this.bsRayZIn(0.5, 0, 1) === true, this.bsRayZIn(1.6, 0, 1) === false, this.bsRayZIn(-0.4, 0, 1) === false);
        const keepOn = this._rayHOn; let ran = false;
        try { this._rayHOn = false; this.bsRayPickGate(() => { ran = true; }); r.push(ran); } finally { this._rayHOn = keepOn; }
        ok('first-person heights for shots, pickups and flyers', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.28.0', color: '#d85cff', rows: [
          ['Shots and ledges', 'First-person rooms with floor heights: your shots aim up or down at the monster in your sights (or follow your look), stop on a ledge in the way, and only hit what they are level with. Monster shots aim at you and are stopped by ledges too, so cover works.'],
          ['Ledge pickups', 'Items on a ledge or down in a pit can only be grabbed from their own height \u2014 climb, jump or ride the lift to get them.'],
          ['Flyers fly', 'Flying monsters (Fly behavior, flying boss phases, or an FPS LIFT above 0) cross cliffs and pits; walkers still stop at edges taller than half a block.']
        ] },
"""

# ---------------------------------------------------------------------------------------------
# New methods (placed just before bsRaySetRoom).
# ---------------------------------------------------------------------------------------------
NEW_METHODS = r"""  // ---- Build 252: heights for shots, pickups and flyers ----
  bsRayEnFlies(en) {
    // A monster that ignores ledges: Fly behavior, a flying / floating phase, or an FPS LIFT above 0.
    if (!en) return false;
    if (en.behavior === 'fly') return true;
    if (en.ax && (en.ax.mv === 'fly' || en.ax.mv === 'float')) return true;
    try { return this.bsFpsEnemyOf(en).lift > 0; } catch (e) { return false; }
  }
  bsRayZIn(z, z0, h) {
    // Is height z inside a body standing at z0 that is h tall (with a little slack)?
    return z >= z0 - 0.15 && z <= z0 + h + 0.15;
  }
  bsRayEnBody(en, F, hC) {
    // [feet, height] of a monster in a first-person room with heights.
    const f = this.bsFpsEnemyOf(en), z0 = this.bsRayCellH(F, en.px + 16, en.py + 16, hC) + f.lift;
    return [z0, Math.max(0.5, Math.min(hC - z0, (en.scale || 1) * f.size))];
  }
  bsRayArrowZ(ar, dt) {
    // Height of a hero shot; true when it runs into a ledge (or the ceiling). Aims on its first step.
    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);
    if (!F) return false;
    const hC = this.bsRayHeight(room), sp = Math.hypot(ar.dx, ar.dy) || 1;
    if (ar.rz == null) {
      const p = this.player || {}; ar.rz = (p.z || 0) + 0.43; ar.rvz = (this._rayPitch || 0) * 2 / 32;   // per px of travel; no target = follow the look
      const ux = ar.dx / sp, uy = ar.dy / sp; let best = null, bd = 1e9;
      (this.runEnemies || []).forEach(en => {
        if (en.dead) return;
        const ex = en.px + 16 - (ar.x + 10), ey = en.py + 16 - (ar.y + 3), along = ex * ux + ey * uy;
        if (along < 4 || along > 700) return;
        if (Math.abs(ex * uy - ey * ux) > 18 + along * 0.12) return;
        if (along < bd) { bd = along; best = en; }
      });
      if (best) { const b = this.bsRayEnBody(best, F, hC); ar.rvz = (b[0] + b[1] * 0.45 - ar.rz) / Math.max(16, bd); }
    }
    ar.rz += ar.rvz * sp * dt;
    return this.bsRayCellH(F, ar.x + 10, ar.y + 3, hC) > ar.rz || ar.rz > hC;
  }
  bsRayFoeZ(s, dt) {
    // Height of a monster shot (starts at the shooter's chest, aims at the hero); true when a ledge stops it.
    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);
    if (!F) return false;
    const hC = this.bsRayHeight(room), sp = Math.hypot(s.dx, s.dy) || 1, p = this.player || {};
    if (s.rz == null) {
      s.rz = this.bsRayCellH(F, s.x + 6, s.y + 6, hC) + 0.5;
      const d = Math.hypot((p.px + 16) - (s.x + 6), (p.py + 16) - (s.y + 6));
      s.rvz = ((p.z || 0) + 0.4 - s.rz) / Math.max(16, d);
    }
    s.rz += s.rvz * sp * dt;
    return this.bsRayCellH(F, s.x + 6, s.y + 6, hC) > s.rz || s.rz > hC;
  }
  bsRayPickGate(fn) {
    // Run the frame's entity update with out-of-reach items (other height, near the hero) hidden from pickup.
    if (!this._rayHOn || !this.player) return fn();
    const room = (this.state.rooms || [])[this.state.roomIndex] || {}, F = this.bsRayFH(room);
    if (!F) return fn();
    const hC = this.bsRayHeight(room), p = this.player, pz = p.z || 0, hid = [];
    [this.runCoins, this.runKeys, this.runHearts, this.runPotions, this.runPickups, this.runAmmo, this.runBombPickups, this.runPowerups].forEach(L => (L || []).forEach(it => {
      if (!it || it.got || it.cx == null) return;
      const x = it.cx * 32 + 16, y = it.cy * 32 + 16;
      if (Math.abs(x - (p.px + 16)) > 64 || Math.abs(y - (p.py + 16)) > 64) return;
      if (Math.abs(this.bsRayCellH(F, x, y, hC) - pz) > 0.6) { it.got = true; hid.push(it); }
    }));
    try { return fn(); } finally { hid.forEach(it => { it.got = false; }); }
  }
"""

PATCHES = [
    # 1. Which monster is moving (so collides() can let flyers over ledges).
    ("    (this.runEnemies || []).forEach((en, idx) => {\n      if (en.dead) return;\n      this._bsEnWater(en);",
     "    (this.runEnemies || []).forEach((en, idx) => {\n      if (en.dead) return;\n      this._rayCurEn = en;   // build 252\n      this._bsEnWater(en);"),
    ("  updateArrows(dt, t) {\n", "  updateArrows(dt, t) {\n    this._rayCurEn = null;   // build 252: monsters are done moving this frame\n"),
    ("    if (this._rayHOn && this.state.running && this.bsRayHBlock(px, py, forPlayer)) return true;",
     "    if (this._rayHOn && this.state.running && (forPlayer || !this._rayCurEn || !this.bsRayEnFlies(this._rayCurEn)) && this.bsRayHBlock(px, py, forPlayer)) return true;   // build 252: flyers cross"),
    # 2. Pickups only at their own height.
    ("      this.updateEntities(dt, t);\n      this.updateArrows(dt, t);",
     "      this.bsRayPickGate(() => this.updateEntities(dt, t));   // build 252: ledge items\n      this.updateArrows(dt, t);"),
    # 3. Hero shots: height, ledges, level hits.
    ("      const hitWall = !ar.back && (_wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy)));",
     "      const hitWall = !ar.back && (_wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy)) || (this._rayHOn && !ar.foe && this.bsRayArrowZ(ar, dt)));   // build 252"),
    ("      (this.runEnemies || []).forEach((en, idx) => {\n        if (en.dead) return;\n        if (ar.pierce && ar.hitSet",
     "      const _aF = (this._rayHOn && ar.rz != null) ? this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]) : null, _aH = _aF ? this.bsRayHeight((this.state.rooms || [])[this.state.roomIndex]) : 1;   // build 252\n"
     "      (this.runEnemies || []).forEach((en, idx) => {\n        if (en.dead) return;\n        if (_aF) { const b = this.bsRayEnBody(en, _aF, _aH); if (!this.bsRayZIn(ar.rz, b[0], b[1])) return; }   // build 252: only what it is level with\n        if (ar.pierce && ar.hitSet"),
    # 4. Monster shots: height, ledges, level hits.
    ("      const hitWall = _wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy));\n      let hitPlayer = false;",
     "      const hitWall = _wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy)) || (this._rayHOn && this.bsRayFoeZ(s, dt));   // build 252\n      let hitPlayer = false;"),
    ("        if (d < 16) { hitPlayer = true; this.hurtPlayerShot(s, t); }",
     "        if (d < 16 && (!this._rayHOn || s.rz == null || this.bsRayZIn(s.rz, this.player.z || 0, 0.9))) { hitPlayer = true; this.hurtPlayerShot(s, t); }   // build 252: level with the hero"),
    # 5. Draw shots at their height, hidden behind ledges; bombs on their cell's floor.
    ("      col: a.missile ? '#ff9d5c' : (((this.WEAPONS || {})[a.weaponId] || {}).color || '#ffe07a'), y0: 0.07 }));",
     "      col: a.missile ? '#ff9d5c' : (((this.WEAPONS || {})[a.weaponId] || {}).color || '#ffe07a'), y0: 0.07, z: (this._rayHOn && a.rz != null) ? a.rz : null }));"),
    ("      list.push({ x: s.x + 6, y: s.y + 6, r: 5, col: s._rc, y0: 0.05 });",
     "      list.push({ x: s.x + 6, y: s.y + 6, r: 5, col: s._rc, y0: 0.05, z: (this._rayHOn && s.rz != null) ? s.rz : null });"),
    ("      this.bsRayGlow(ctx, sx, half + u * o.y0, Math.max(2, (o.r / 32) * u * 2.4), o.col, 1);",
     "      const _sy = half + u * (o.z != null ? this.bsRayEyeZ() - o.z : o.y0);   // build 252: at its height\n"
     "      if (o.z != null && this._rayOcc && _sy > this.bsRayOccBot(Math.max(0, Math.min(W - 1, sx | 0)), o.p.pd)) return;   // behind a ledge\n"
     "      this.bsRayGlow(ctx, sx, _sy, Math.max(2, (o.r / 32) * u * 2.4), o.col, 1);"),
    ("        const r = u * 0.16, cy = half + u * 0.5 - r;",
     "        const _bF = this._rayHOn ? this.bsRayFH((this.state.rooms || [])[this.state.roomIndex]) : null;   // build 252\n"
     "        const r = u * 0.16, cy = half + u * (_bF ? this.bsRayEyeZ() - this.bsRayCellH(_bF, o.x, o.y, this.bsRayHeight((this.state.rooms || [])[this.state.roomIndex])) : 0.5) - r;"),
    # 6. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 252 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.27.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.27.0'")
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
