"""Patch the spiralside.com BloomStudio bundle from build 191 to build 192: melee swings while aiming with the right stick.

  Before (top-down rooms): the right stick, R2 and the mouse button were one combined "fire held"
  signal. Guns fire every frame it is on; melee only swung when it switched on. Holding the right
  stick kept it on, so the sword swung once and R2 presses after that did nothing.
  Also: the gamepad drift watchdog dropped ANY axis held off-centre for 6 seconds - so running in
  one direction (left stick) or aiming (right stick) for 6s+ made the stick go dead until re-centred.

  Now:
  * While the right stick, R2 or the mouse is held, melee keeps swinging at the weapon's own FIRE
    RATE, just like guns keep firing. The hookshot stays one shot per press.
  * The drift watchdog only watches small leans (between 25% and 70% of the stick's travel) - real
    drift - never a stick you are actually pushing.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build192_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.83", "2.10.84"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "191", "192"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 192: a stick pushed hard is never treated as drift.
      {
        const keepA = this._axArmed, keepD = this._axDrift, keepNow = performance.now;
        let r = [];
        try {
          this._axArmed = {}; this._axDrift = {};
          const pad = { axes: [0, 0, 0, 0] };
          this.padAxis(pad, 2);                        // centre once: arms the axis
          pad.axes[2] = 0.95;
          let fake = keepNow.call(performance); performance.now = () => fake;
          this.padAxis(pad, 2); fake += 9000;
          r.push(this.padAxis(pad, 2) === 0.95);       // still live after 9s held hard
          pad.axes[2] = 0.4; this.padAxis(pad, 2); fake += 7000;
          r.push(this.padAxis(pad, 2) === 0);          // a small lean for 7s is still drift
        } finally { performance.now = keepNow; this._axArmed = keepA; this._axDrift = keepD; }
        ok('gamepad: a held stick stays live; only small leans count as drift', JSON.stringify(r) === '[true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.84', color: '#ffd27a', rows: [
          ['Fix: swing while aiming', 'Top-down: holding the right stick (or R2, or the mouse) keeps a melee weapon swinging at its FIRE RATE, like guns keep shooting. Before, it swung once and then did nothing.'],
          ['Fix: sticks going dead', 'A stick held over for 6 seconds (a long run, or aiming) no longer gets switched off as \u201cdrifting\u201d. Only small leans count as drift now.']
        ] },
"""

PATCHES = [
    ("""        const fireHeld = aimFire || r2Held;
        const weapRanged = !!((this.WEAPONS[this.state.weaponId] || {}).ranged);
        if (fireHeld && weapRanged) this.doAttack(t);
        else if (fireHeld && !this._aimPrev) { this._aimPrev = true; this.doAttack(t); }
        if (!fireHeld) this._aimPrev = false;
""", """        const fireHeld = aimFire || r2Held;
        const wdef = this.WEAPONS[this.state.weaponId] || {};
        // Held stick / R2 / mouse repeats at the weapon's own fire rate - melee too (build 192).
        // Only the hookshot stays one shot per press.
        if (fireHeld && !wdef.hook) this.doAttack(t);
        else if (fireHeld && !this._aimPrev) { this._aimPrev = true; this.doAttack(t); }
        if (!fireHeld) this._aimPrev = false;
"""),
    ("    else if (A[n] && Math.abs(v) > 0.25) {", "    else if (A[n] && Math.abs(v) > 0.25 && Math.abs(v) < 0.7) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 192 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.83'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.83'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 191 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 192 bundle")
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
