"""Patch the spiralside.com BloomStudio bundle from build 224 to build 225: ladder top fixes (side-scroll).

  * Climbing UP a ladder now stops with the hero standing on the top rung. Before, the climb carried on
    until the hero was a whole block above the ladder and then hopped (the "invisible height").
  * Pushing the controller STICK down now grabs a ladder (from the top or on it). Before, only the
    D-pad / S / down arrow counted for down, so you couldn't climb down from the top with the stick.
  * The pet's ladder climbing gets the same top-rung stop.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build225_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.4", "2.13.5"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "224", "225"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  bsLadderSnapTop(cx) {
    // Build 225: climbing up past the top rung -> stand on it (no rising a block above the ladder).
    // Works for whoever this.player is (the hero, or the pet inside its physics swap). True = snapped.
    const cy = Math.floor((this.player.py + 16) / 32);
    const c = this.bsLadderTop(cx, cy) ? cy : (this.bsLadderTop(cx, cy + 1) ? cy + 1 : null);
    if (c == null) return false;
    const tY = c * 32;                                         // top edge of the top rung
    if (this.player.py + 32 > tY + 1) return false;            // feet not up to the rung's top yet
    if (this.collides(this.player.px, tY - 32, true)) return false;   // a tile sits on top: just stop there
    this.player.py = tY - 32; this._onLadder = false; this._vy = 0; this._jumping = false;
    return true;
  }
"""

SELF_TEST = r"""      // Build 225: climbing past the top rung snaps to standing on it.
      {
        const keep = { l: this.runLadders, ss: this._ssMode, run: this.state.running, ol: this._onLadder, vy: this._vy, p: this.player };
        let r = [];
        try {
          this.state.running = true; this._ssMode = true;
          this.runLadders = [{ cx: 2, cy: 3 }, { cx: 2, cy: 4 }];
          this.player = { px: 64, py: 3 * 32 - 31, facing: 1 }; this._onLadder = true;
          const blocked = this.collides(64, 64, true), snap = this.bsLadderSnapTop(2);
          r.push(blocked ? snap === false : (snap === true && this.player.py === 64 && this._onLadder === false));
          this.player = { px: 64, py: 3 * 32 + 4, facing: 1 }; this._onLadder = true;
          r.push(this.bsLadderSnapTop(2) === false, this._onLadder === true);
        } finally { this.runLadders = keep.l; this._ssMode = keep.ss; this.state.running = keep.run; this._onLadder = keep.ol; this._vy = keep.vy; this.player = keep.p; }
        ok('ladder: climbing past the top rung stands on it', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.5', color: '#ff75bd', rows: [
          ['Ladder tops', 'Climbing up a ladder now stops with you standing on the top rung \u2014 no more floating a block above it. Pushing the controller stick down on top of a ladder climbs down it (it used to need the D-pad). The pet climbs the same way.']
        ] },
"""

PATCHES = [
    ("  bsLadderTop(cx, cy) {", CODE + "  bsLadderTop(cx, cy) {"),
    ("const downHeld = k.has('s') || k.has('arrowdown') || (pad && pad.buttons[13] && pad.buttons[13].pressed);",
     "const downHeld = k.has('s') || k.has('arrowdown') || (pad && pad.buttons[13] && pad.buttons[13].pressed) || (pad && this.padAxis(pad, 1) > 0.5);"),
    ("            if (vy) this.moveAxisY(vy * dt);\n            this._vy = 0;\n",
     "            if (vy) this.moveAxisY(vy * dt);\n            this._vy = 0;\n            if (upHeld) this.bsLadderSnapTop(cxL);\n"),
    ("    if (up || down) this.moveAxisY((up ? -105 : 105) * dt);\n    this._vy = 0;\n",
     "    if (up || down) this.moveAxisY((up ? -105 : 105) * dt);\n    this._vy = 0;\n    if (up && this.bsLadderSnapTop(cxL)) return false;\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 225 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.4'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.4'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 224 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 225 bundle")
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
