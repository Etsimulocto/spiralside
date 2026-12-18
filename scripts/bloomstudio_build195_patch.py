"""Patch the spiralside.com BloomStudio bundle from build 194 to build 195: ice for pets, enemies and push blocks.

  Build 191 made Ice slide only for the hero. Checked everything else that moves:
  * Pets: they borrow the hero's movement code by swapping in their own physics state, but that
    state had no ice fields, so pets never slid (and side-scroll skipped ice for them on purpose).
    Now the pet has its own ice state and slides like the hero, top-down and side-scroll. Flying,
    phasing and hovering pets don't slide.
  * Enemies: walking enemies (both the newer movement-axes enemies and the older simple walkers)
    now slide on ice - they ease toward where they want to go and overshoot when they turn. Flyers,
    floaters, swimmers, crawlers and bosses are unaffected. Ice is solid ground for side-scroll
    enemies, as for the hero (from build 191).
  * Push blocks: a block pushed onto ice keeps sliding the same way until it is blocked or leaves
    the ice - the classic ice-block puzzle. In side-scroll, a block standing on ice slides sideways.
    A Block Reset (or anything else that moves the block) stops the slide.
  * Pet ice slides are not reported as "hero moving by itself" in the console probe.
  * Manual catch-up for builds 190-194: teleport GOES TO, timer WHEN IT ENDS, bow aim, hold to keep
    swinging, demo rows / two people on one game, and these ice rules.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build195_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.86", "2.10.87"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "194", "195"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Ice for enemies and push blocks (build 195) ----
  bsEnIce(en, nx, ny, dt, side) {
    // An enemy wants to step to (nx, ny). On ice it eases toward that instead (slides / overshoots).
    if (!(dt > 0)) return [nx, ny];
    const T = this.state.mapTiles, cols = this.state.cols;
    const vx = (nx - en.px) / dt, vy = (ny - en.py) / dt;
    const on = side
      ? (T[Math.floor((en.py + 34) / 32) * cols + Math.floor((en.px + 16) / 32)] === 6 && this.collides(en.px, en.py + 2))
      : T[Math.floor((en.py + 16) / 32) * cols + Math.floor((en.px + 16) / 32)] === 6;
    if (!on) { en.ivx = vx; en.ivy = vy; en.onIce = false; return [nx, ny]; }
    if (!en.onIce) { en.onIce = true; if (en.ivx == null) { en.ivx = vx; en.ivy = vy; } }
    const k = Math.min(1, 2.2 * dt);
    en.ivx += (vx - en.ivx) * k;
    if (!side) en.ivy += (vy - en.ivy) * k;
    return [en.px + en.ivx * dt, side ? ny : en.py + en.ivy * dt];
  }
  bsPbOnIce(b) {
    // A push block rests on ice: the cell it is in (top-down) or the cell under it (side-scroll).
    const side = this.roomModeAt(this.state.roomIndex) === 'sidescroll', cols = this.state.cols;
    const y = side ? b.cy + 1 : b.cy;
    if (y < 0 || y >= this.state.rows) return false;
    return this.state.mapTiles[y * cols + b.cx] === 6;
  }
  stepPushBlockIce() {
    // Blocks pushed onto ice keep sliding one cell at a time until blocked or off the ice.
    const blocks = this.runPushBlocks;
    if (!blocks || !blocks.length) return;
    const now = performance.now();
    if (this._pbIceCd && now < this._pbIceCd) return;
    let moved = false;
    blocks.forEach((b, i) => {
      const sl = b.slide;
      if (!sl) return;
      if (b.cx !== sl[2] || b.cy !== sl[3]) { b.slide = null; return; }   // something else moved it (reset, fall)
      const nx = b.cx + sl[0], ny = b.cy + sl[1];
      if (!this.pbCanGo(b, nx, ny)) { b.slide = null; this.sfx('hit'); return; }
      b.cx = nx; b.cy = ny; moved = true;
      this.pbPlace(b, i, 85);
      b.slide = this.bsPbOnIce(b) ? [sl[0], sl[1], nx, ny] : null;
    });
    if (moved) this._pbIceCd = now + 90;
  }
  stepPushBlockGravity(dt) {"""

SELF_TEST = r"""      // Build 195: walking enemies and push blocks slide on ice.
      {
        const keep = { mt: this.state.mapTiles, c: this.state.cols, rw: this.state.rows, pb: this.runPushBlocks, cd: this._pbIceCd, place: this.pbPlace, can: this.pbCanGo };
        let r = [];
        try {
          this.state.cols = 6; this.state.rows = 1; this.state.mapTiles = [1, 6, 6, 6, 1, 3];
          const en = { px: 32, py: 0 };
          this.bsEnIce(en, 32 + 2, 0, 0.016, false);            // moving right on ice
          const st = this.bsEnIce(en, 32, 0, 0.016, false);      // now wants to stop: still slides
          r.push(st[0] > 32.5);
          this.pbPlace = () => {}; this.pbCanGo = (b, x) => x >= 0 && x < 5;
          const b = { cx: 1, cy: 0 }; b.slide = [1, 0, 1, 0]; this.runPushBlocks = [b];
          for (let k = 0; k < 6; k++) { this._pbIceCd = 0; this.stepPushBlockIce(); }
          r.push(b.cx === 4 && !b.slide);                          // slid over the ice, stopped on the grass after it
        } finally { this.state.mapTiles = keep.mt; this.state.cols = keep.c; this.state.rows = keep.rw; this.runPushBlocks = keep.pb; this._pbIceCd = keep.cd; this.pbPlace = keep.place; this.pbCanGo = keep.can; }
        ok('ice: walking enemies keep sliding; a pushed block slides until it leaves the ice', JSON.stringify(r) === '[true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.87', color: '#a8e6ff', rows: [
          ['Everyone slides on ice', 'Pets and walking enemies now slide on ice too \u2014 they take a moment to grip and overshoot when they turn. Flying, floating and swimming ones don\u2019t.'],
          ['Ice block puzzles', 'Push a block onto ice and it keeps sliding until it hits something or leaves the ice.'],
          ['Manual', 'The MANUAL now covers teleports to other rooms, timer WHEN IT ENDS, aiming the bow, holding to keep swinging, and two people working on one game.']
        ] },
"""

PATCHES = [
    ("  stepPushBlockGravity(dt) {", CODE),
    # Pets: own ice state, slide in both modes (not flying / phasing / hovering).
    ("this._petPhys = { _vy: 0, _coyote: 0, _airJumps: 0, _jumping: false, _jHeld: false, _jumpBuf: 0, _kickT: 0, _kickVx: 0, _morph: false, _onLadder: false };",
     "this._petPhys = { _vy: 0, _coyote: 0, _airJumps: 0, _jumping: false, _jHeld: false, _jumpBuf: 0, _kickT: 0, _kickVx: 0, _morph: false, _onLadder: false, _iceSOn: false, _iceS: 0, _iceOn: false, _iceVx: 0, _iceVy: 0 };"),
    ("    if (!this._petMove && ((wasGrounded && this.bsIceUnder()) || (!wasGrounded && this._iceSOn))) this.bsIceMoveSS(dir, spd, dt, wasGrounded);\n    else { if (!this._petMove) { this._iceSOn = false; this._iceS = 0; } if (dir !== 0) this.moveAxisX(dir * spd * dt); }\n",
     "    const iceOk = !(this._petMove && (this._petFly || this._petPhase));\n"
     "    if (iceOk && ((wasGrounded && this.bsIceUnder()) || (!wasGrounded && this._iceSOn))) this.bsIceMoveSS(dir, spd, dt, wasGrounded);\n"
     "    else { this._iceSOn = false; this._iceS = 0; if (dir !== 0) this.moveAxisX(dir * spd * dt); }\n"),
    ("        if (!PC.phase && !PC.fly && PC.push) this.tryPushBlocks(dx, dy);\n        if (dx || dy) this.movePlayer(dx * speed, dy * speed);",
     "        if (!PC.phase && !PC.fly && PC.push) this.tryPushBlocks(dx, dy);\n        if (PC.fly || PC.phase || PC.hover) { if (dx || dy) this.movePlayer(dx * speed, dy * speed); } else this.bsIceMoveTD(dx, dy, speed, dt);"),
    ("    if (!dx && !dy) this._mvSrc = 'ICE slide';", "    if (!dx && !dy && !this._petMove) this._mvSrc = 'ICE slide';"),
    ("    if (!dir) this._mvSrc = 'ICE slide';", "    if (!dir && !this._petMove) this._mvSrc = 'ICE slide';"),
    # Enemies (movement-axes stepper).
    ("    else if (!grav && ax.mv !== 'still') ny = en.py + dy * spd;\n",
     "    else if (!grav && ax.mv !== 'still') ny = en.py + dy * spd;\n"
     "    if (['fly', 'float', 'floatsine', 'still'].indexOf(ax.mv) < 0 && !swimNow) { const ic = this.bsEnIce(en, nx, ny, dt, side && grav); nx = ic[0]; ny = ic[1]; }\n"),
    ("    en.px = nx; en.py = ny; en.dx = dx; en.dy = dy;",
     "    if (en.onIce) { if (nx === en.px) en.ivx = 0; if (ny === en.py && !grav) en.ivy = 0; }\n    en.px = nx; en.py = ny; en.dx = dx; en.dy = dy;"),
    # Enemies (older simple walkers, top-down).
    ("      let nx = en.px + en.dx * spd, ny = en.py + en.dy * spd;\n",
     "      let nx = en.px + en.dx * spd, ny = en.py + en.dy * spd;\n"
     "      if (!this._ssMode) { const ic = this.bsEnIce(en, nx, ny, dt, false); nx = ic[0]; ny = ic[1]; }\n"),
    ("      en.px = nx; en.py = ny;\n      if (en.behavior === 'wander') {",
     "      if (en.onIce) { if (nx === en.px) en.ivx = 0; if (ny === en.py) en.ivy = 0; }\n      en.px = nx; en.py = ny;\n      if (en.behavior === 'wander') {"),
    # Push blocks.
    ("    b.cx = nx; b.cy = ny;\n    this._pushCd = performance.now() + 150;",
     "    b.cx = nx; b.cy = ny;\n    b.slide = this.bsPbOnIce(b) ? [sdx, sdy, nx, ny] : null;\n    this._pushCd = performance.now() + 150;"),
    ("      this.stepPushBlockGravity(dt);\n", "      this.stepPushBlockGravity(dt);\n      this.stepPushBlockIce();\n"),
    ("          ['Teleport', 'Pads on the same channel link up. WAY: BOTH, ENTRY (sends only, \\u25bc) or EXIT (arrive only, \\u25b2). Click a placed pad to apply the brush\\u2019s channel and way.'],\n",
     "          ['Teleport', 'Pads on the same channel link up. WAY: BOTH, ENTRY (sends only, \\u25bc) or EXIT (arrive only, \\u25b2). GOES TO: THIS ROOM, or another room \\u2014 you land on its pad of the same channel (or its Spawn flag). Click a placed pad to give it the brush\\u2019s settings.'],\n"),
    ("          ['Ice', 'Slippery floor. Top-down: you slide and take a moment to grip. Side-scroll: solid ground you skid on \\u2014 a jump keeps the slide\\u2019s speed.'],\n",
     "          ['Ice', 'Slippery floor. Top-down: you slide and take a moment to grip. Side-scroll: solid ground you skid on \\u2014 a jump keeps the slide\\u2019s speed. Pets and walking enemies slide too (flyers don\\u2019t), and a push block shoved onto ice keeps going until it hits something or leaves the ice.'],\n"),
    ("          ['Timer Pad', 'Starts, pauses or resets a timer on touch.'],\n",
     "          ['Timer Pad', 'Starts, pauses or resets a timer on touch. What the timer does when it ends is set in Logic \\u203a TIMERS.'],\n"),
    ("          ['Size & look', 'The Logic header has SIZE (AUTO or 50\\u2013300%) and LOOK (colours and font).']\n",
     "          ['Timers', 'Logic \\u203a TIMERS: count down or up, AUTO-START, LOOP, SHOW ON HUD. WHEN IT ENDS: GIVE any prize a chest can hold, and open, close or toggle each gate colour in the room the player is in. Rules can still react with WHEN \\u203a A timer finishes.'],\n          ['Size & look', 'The Logic header has SIZE (AUTO or 50\\u2013300%) and LOOK (colours and font).']\n"),
    ("          ['Aim', 'Right stick = free 360\\xb0 aim in every mode \\u2014 shots and the hookshot follow it'],\n",
     "          ['Aim', 'Right stick = free 360\\xb0 aim in every mode \\u2014 guns, the bow and the hookshot follow it. Holding it (or R2) keeps firing, and keeps a sword swinging, at the weapon\\u2019s FIRE RATE.'],\n"),
    ("          ['Attack', 'Space / F / J \\u2014 or LEFT CLICK: a \\u2295 crosshair follows the mouse and shots aim straight at it (360\\xb0, all modes). When the pet is out, J belongs to the pet, so attack with Space, F or the mouse.'],\n",
     "          ['Attack', 'Space / F / J \\u2014 or LEFT CLICK: a \\u2295 crosshair follows the mouse and shots aim straight at it (360\\xb0, all modes). Standing still, shots go the way you last moved. When the pet is out, J belongs to the pet, so attack with Space, F or the mouse.'],\n"),
    ("          ['DEMO games', 'Project \\u203a FILES starts with gold DEMO rows: published games anyone can LOAD, always the maker\\u2019s newest save.'],\n",
     "          ['DEMO games', 'Project \\u203a FILES starts with gold DEMO rows: published games anyone can LOAD, always the maker\\u2019s newest save (their SAVE on that FILE updates it). Two people can work on one game this way \\u2014 each saves their own FILE, the other LOADs it.'],\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 195 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.86'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.86'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 194 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 195 bundle")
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
