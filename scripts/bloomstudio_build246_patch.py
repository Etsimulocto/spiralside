"""Patch the spiralside.com BloomStudio bundle from build 245 to build 246: first-person actor settings.

  Actor > ENEMY > FIRST-PERSON: LIFT (how high it floats above the floor - Lost Souls, cacodemons;
  a lifted enemy bobs gently) and FPS SIZE (its size in first-person only).
  Actor > PLAYER > FIRST-PERSON (game-wide, in state.fpsCfg): TURN SPEED, HEAD BOB (now only while
  walking), GUN SIZE / GUN X / GUN Y for the weapon in hand.
  Weapon looks get a FIRST-PERSON slot: a sprite drawn as the gun in hand (crisp pixels); empty = the
  in-hand look as before.
  Defaults reproduce the old view exactly.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build246_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.23.0", "2.24.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "245", "246"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Build 246: first-person actor settings ----
  bsFpsEnemyOf(en) {
    // An enemy's first-person lift (0-0.8 of a tile) and size multiplier, from its blueprint.
    const bp = (en && en.enemyId && this.enemyById) ? (this.enemyById(en.enemyId) || {}) : {};
    return { lift: Math.max(0, Math.min(80, Number(bp.fpsLift) || 0)) / 100, size: Math.max(50, Math.min(200, Number(bp.fpsSize) || 100)) / 100 };
  }
  bsFpsSlider(label, tip, val, mn, mx, txt, fn, A) {
    // One labelled slider row for the first-person boxes.
    const h = React.createElement;
    return h('div', { 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '7px' } },
      h('span', { title: tip, style: { flex: '0 0 auto', minWidth: '74px', fontSize: '8px', letterSpacing: '1px', color: '#8f93af', cursor: 'help' } }, label),
      h('input', { type: 'range', min: mn, max: mx, value: val, onChange: (e) => fn(+e.target.value), style: { flex: 1, minWidth: 0, accentColor: A } }),
      h('span', { style: { flex: '0 0 auto', minWidth: '34px', textAlign: 'right', fontSize: '9px', color: '#e7e2f5' } }, txt));
  }
  bsFpsEnemyUI(en) {
    // Actor > enemy: how it shows in first-person rooms.
    if (!en) return null;
    const h = React.createElement, A = '#ff9d5c', lift = Math.max(0, Math.min(80, Number(en.fpsLift) || 0)), size = Math.max(50, Math.min(200, Number(en.fpsSize) || 100));
    return h('div', { 'data-fps-enemy': '1', 'data-secskip': '1', style: { margin: '14px 0 4px', padding: '9px', border: '1px solid #5a3a1e', borderRadius: '4px', background: 'rgba(255,157,92,0.05)' } },
      h('div', { 'data-secskip': '1', title: 'How this enemy shows in first-person rooms. Top-down and side-scroll are not changed.', style: { fontSize: '9px', letterSpacing: '1px', color: A, marginBottom: '8px', cursor: 'help' } }, '\u25c8 FIRST-PERSON'),
      this.bsFpsSlider('LIFT', 'How high it floats above the floor. Floating enemies bob gently.', lift, 0, 80, lift + '%', (v) => this.setEnemyField('fpsLift', v || null), A),
      this.bsFpsSlider('FPS SIZE', 'Its size in first-person only.', size, 50, 200, size + '%', (v) => this.setEnemyField('fpsSize', v === 100 ? null : v), A));
  }
  bsFpsPlayerUI() {
    // Actor > player: turn speed, head bob and the gun in hand (game-wide, stored in fpsCfg).
    const h = React.createElement, c = this.bsFpsCfg(), A = '#ff9d5c';
    const sl = (label, tip, k, mn, mx, txt) => this.bsFpsSlider(label, tip, c[k], mn, mx, txt, (v) => this.bsFpsSet(k, v), A);
    return h('div', { 'data-fps-player': '1', 'data-secskip': '1', style: { margin: '14px 0 4px', padding: '9px', border: '1px solid #5a3a1e', borderRadius: '4px', background: 'rgba(255,157,92,0.05)' } },
      h('div', { 'data-secskip': '1', title: 'The player in first-person rooms (every first-person room). The gun picture is the weapon\u2019s FIRST-PERSON look (WEAPON SPRITE below), else its in-hand look.', style: { fontSize: '9px', letterSpacing: '1px', color: A, marginBottom: '8px', cursor: 'help' } }, '\u25c8 FIRST-PERSON'),
      sl('TURN SPEED', 'How fast keys and the stick turn the view.', 'turn', 30, 250, c.turn + '%'),
      sl('HEAD BOB', 'How much the gun sways while walking (0 = still).', 'bob', 0, 200, c.bob + '%'),
      sl('GUN SIZE', 'How big the gun in hand is.', 'gunSize', 40, 200, c.gunSize + '%'),
      sl('GUN X', 'Left / right: 0 = centred.', 'gunX', -40, 40, String(c.gunX)),
      sl('GUN Y', 'Up / down: higher numbers sit lower.', 'gunY', -30, 40, String(c.gunY)));
  }
"""

SELF_TEST = r"""      // Build 246: first-person actor settings default to the old view.
      {
        const keep = this.state.fpsCfg;
        let r = [];
        try {
          this.state.fpsCfg = null; const c = this.bsFpsCfg();
          r.push(c.turn === 100 && c.bob === 100 && c.gunSize === 100 && c.gunX === 14 && c.gunY === 0);
          r.push(this.bsFpsEnemyOf({}).lift === 0 && this.bsFpsEnemyOf({}).size === 1);
          r.push(this.WEAPON_SLOTS.some(sl => sl[0] === 'fp'), typeof this.bsFpsPlayerUI() === 'object');
        } finally { this.state.fpsCfg = keep; }
        ok('first-person actor settings', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.24.0', color: '#ff9d5c', rows: [
          ['Floating enemies', 'Actor \u203a enemy \u203a FIRST-PERSON: LIFT floats it off the floor (with a gentle bob) and FPS SIZE resizes it in first-person only.'],
          ['Gun in hand', 'Weapons get a FIRST-PERSON look (Actor \u203a Player \u203a WEAPON SPRITE) drawn crisp as the gun in hand, plus GUN SIZE / X / Y, TURN SPEED and HEAD BOB under Actor \u203a Player \u203a FIRST-PERSON. Head bob now only sways while walking.']
        ] },
"""

PATCHES = [
    ("  bsWallFaceIdx(v) {\n", CODE + "  bsWallFaceIdx(v) {\n"),
    # settings
    ("  FPS_CFG_DEF = { fov: 60, sens: 50, mouse: true, pitch: true, invert: false, fill: true, map: 'off', res: 'med', mapPos: 'tr' };   // build 242: mapPos\n",
     "  FPS_CFG_DEF = { fov: 60, sens: 50, mouse: true, pitch: true, invert: false, fill: true, map: 'off', res: 'med', mapPos: 'tr', turn: 100, bob: 100, gunSize: 100, gunX: 14, gunY: 0 };   // 242 mapPos, 246 player\n"),
    ("    o.sens = Math.max(5, Math.min(200, Number(o.sens) || 50));\n",
     "    o.sens = Math.max(5, Math.min(200, Number(o.sens) || 50));\n"
     "    const num = (k, mn, mx) => { const v = Number(o[k]); o[k] = Math.max(mn, Math.min(mx, isFinite(v) ? v : this.FPS_CFG_DEF[k])); };   // build 246\n"
     "    num('turn', 30, 250); num('bob', 0, 200); num('gunSize', 40, 200); num('gunX', -40, 40); num('gunY', -30, 40);\n"),
    # turn speed
    ("        this.player.dir += turn * 2.7 * dt;\n", "        this.player.dir += turn * 2.7 * dt * this.bsFpsCfg().turn / 100;   // build 246: TURN SPEED\n"),
    # walking flag for head bob
    ("        if (mvx || mvy) this.movePlayer(mvx * spd, mvy * spd);\n",
     "        if (mvx || mvy) this.movePlayer(mvx * spd, mvy * spd);\n        this._rayWalk = Math.max(0, Math.min(1, (this._rayWalk || 0) + ((mvx || mvy) ? 4 : -4) * dt));   // build 246: bob only while walking\n"),
    ("    const bobX = Math.sin((this._elapsed || 0) * 6) * (W * 0.012);\n    const bobY = Math.abs(Math.cos((this._elapsed || 0) * 6)) * (H * 0.012);\n",
     "    const _gc = this.bsFpsCfg(), _bob = (_gc.bob / 100) * (0.25 + 0.75 * (this._rayWalk || 0));   // build 246: HEAD BOB\n"
     "    const bobX = Math.sin((this._elapsed || 0) * 6) * (W * 0.012) * _bob;\n    const bobY = Math.abs(Math.cos((this._elapsed || 0) * 6)) * (H * 0.012) * _bob;\n"),
    ("    const gunH = H * 0.5, gunW = gunH;\n    const gx = W / 2 - gunW / 2 + bobX + W * 0.14, gy = H - gunH * (firing ? 0.86 : 0.78) + bobY;\n",
     "    const gunH = H * 0.5 * _gc.gunSize / 100, gunW = gunH;   // build 246: GUN SIZE / X / Y\n"
     "    const gx = W / 2 - gunW / 2 + bobX + W * _gc.gunX / 100, gy = H - gunH * (firing ? 0.86 : 0.78) + bobY + H * _gc.gunY / 100;\n"),
    ("    if (wrec && wrec.img && wrec.img.naturalWidth) { const wp = wrec.pad || 0;",
     "    const _fpi = (this.state.entitySkins || {})['weapon:' + weapId + ':fp'], _fpr = (_fpi != null && _fpi >= 0) ? this.bsRaySpriteRec(_fpi) : null;   // build 246\n"
     "    if (_fpr && _fpr.img && _fpr.img.naturalWidth) { ctx.imageSmoothingEnabled = false; try { ctx.drawImage(_fpr.img, gx, gy, gunW, gunH); } catch (e) {} ctx.imageSmoothingEnabled = true; }\n"
     "    else if (wrec && wrec.img && wrec.img.naturalWidth) { const wp = wrec.pad || 0;"),
    # enemies: lift + size (+ a gentle bob when lifted)
    ("      _s.rec = this.bsRaySpriteRec(en.sprite);   // build 242: straight from the sprite's pixels\n",
     "      _s.rec = this.bsRaySpriteRec(en.sprite);   // build 242: straight from the sprite's pixels\n"
     "      { const _f = this.bsFpsEnemyOf(en); _s.sc *= _f.size; if (_f.lift) _s.yb = _f.lift + 0.04 * Math.sin((this._elapsed || 0) * 2.4 + i); }   // build 246: LIFT / FPS SIZE\n"),
    # weapon FIRST-PERSON look slot
    ("  WEAPON_SLOTS = [['', 'WEAPON \\u00b7 IN HAND'], ['swing', 'FIRE \\u00b7 SWING'], ['shot', 'BULLET'], ['hit', 'HIT']];\n",
     "  WEAPON_SLOTS = [['', 'WEAPON \\u00b7 IN HAND'], ['fp', 'FIRST-PERSON \\u00b7 GUN IN HAND'], ['swing', 'FIRE \\u00b7 SWING'], ['shot', 'BULLET'], ['hit', 'HIT']];   // build 246: fp\n"),
    ("    const WSK_HINT = { '': 'in hand, pickups & first-person', swing: 'the arc / muzzle flash', shot: 'the projectile', hit: 'the impact puff' };\n",
     "    const WSK_HINT = { '': 'in hand, pickups & first-person', fp: 'first-person only: the gun at the bottom of the screen', swing: 'the arc / muzzle flash', shot: 'the projectile', hit: 'the impact puff' };\n"),
    # actor inspector boxes
    ("                <button onclick=\"{{ toggleEnemyAdv }}\"", "                {{ fpsEnemyEl }}\n                <button onclick=\"{{ toggleEnemyAdv }}\""),
    ("                {{ powerTuneEl }}\n", "                {{ powerTuneEl }}\n                {{ fpsPlayerEl }}\n"),
    ("      powerTuneEl: this.bsPowerTuneUI(),\n",
     "      powerTuneEl: this.bsPowerTuneUI(),\n      fpsPlayerEl: t === 'Actor' && isPlayerActor ? this.bsFpsPlayerUI() : null,\n      fpsEnemyEl: t === 'Actor' && isEnemyActor ? this.bsFpsEnemyUI(curEnemy) : null,\n"),
    ("          ['Wall faces', 'Tiles \\u203a FIRST-PERSON WALL FACE: the art",
     "          ['First-person actors', 'Actor \\u203a enemy \\u203a FIRST-PERSON: LIFT (floats + bobs) and FPS SIZE. Actor \\u203a Player \\u203a FIRST-PERSON: TURN SPEED, HEAD BOB, GUN SIZE / X / Y. A weapon\\u2019s FIRST-PERSON look is the gun drawn in hand.'],\n          ['Wall faces', 'Tiles \\u203a FIRST-PERSON WALL FACE: the art"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 246 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.23.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.23.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 245 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 246 bundle")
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
