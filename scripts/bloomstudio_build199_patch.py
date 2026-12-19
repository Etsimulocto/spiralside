"""Patch the spiralside.com BloomStudio bundle from build 198 to build 199: ice no longer jams you at corners.

  Before: on ice the hero's velocity eases toward the input. When a move was blocked (by a corner,
  or a 1-tile corridor he was a few pixels off from) the ice code zeroed that axis - which threw away
  the build-up that movePlayer's corner nudge (up to 2 px a frame) needs to slip him in. Sliding means
  he is rarely pixel-aligned, so in narrow ice corridors he looked "blocked at random" (12 of 20
  moves into the Field room's ice corridors failed from 6 px off-centre).

  Now:
  * Pushing into a wall / corner on ice gives that axis the walking speed at once, so the corner nudge
    works exactly like on normal ground. Only a coasting slide (no key that way) stops dead at a wall.
  * Grip: from (almost) standing, a key pushes off at 40% speed at once (before: started near 0 and
    crept - the real "won't walk on ice"); turning round grips harder (short skid); the glide when
    you let go is unchanged.
  * Same for side-scroll ice, and pets (they use the same code).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build199_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.90", "2.10.91"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "198", "199"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 199: pushing into a blocked spot on ice keeps the walking speed (corner nudge can work).
      {
        const keep = { p: this.player, mv: this.movePlayer, on: this._iceOn, vx: this._iceVx, vy: this._iceVy, mt: this.state.mapTiles, c: this.state.cols, rw: this.state.rows };
        let vy = null;
        try {
          this.state.cols = 2; this.state.rows = 1; this.state.mapTiles = [6, 6];
          this.player = { px: 0, py: 0 }; this.movePlayer = () => {};       // every move blocked
          this._iceOn = true; this._iceVx = 0; this._iceVy = 0;
          this.bsIceMoveTD(0, 1, 2, 0.016); vy = this._iceVy;
        } finally { this.player = keep.p; this.movePlayer = keep.mv; this._iceOn = keep.on; this._iceVx = keep.vx; this._iceVy = keep.vy; this.state.mapTiles = keep.mt; this.state.cols = keep.c; this.state.rows = keep.rw; }
        ok('ice: pushing into a corner keeps walking speed on that axis', vy != null && vy > 120, vy);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.91', color: '#a8e6ff', rows: [
          ['Fix: stuck on ice', 'From standing still the hero now pushes off straight away (before he crept for a moment, which looked like being blocked), turning round only skids briefly, and pushing into a corner slips round it like normal ground. Let go and he still glides.']
        ] },
"""

PATCHES = [
    ("    const k = Math.min(1, ((dx || dy) ? 2.4 : 0.7) * dt);\n    this._iceVx += (dx * sp - this._iceVx) * k;\n    this._iceVy += (dy * sp - this._iceVy) * k;\n",
     "    // Per axis (build 199): no key = long glide; from (almost) standing = push off at 40%;\n"
     "    // turning round grips harder (short skid); otherwise ease up to full speed.\n"
     "    const ease = (d, v) => {\n"
     "      if (!d) return v - v * Math.min(1, 0.7 * dt);\n"
     "      if (Math.abs(v) < 0.15 * sp) v = d * 0.4 * sp;\n"
     "      return v + (d * sp - v) * Math.min(1, (d * v < 0 ? 6 : 4) * dt);\n"
     "    };\n"
     "    this._iceVx = ease(dx, this._iceVx); this._iceVy = ease(dy, this._iceVy);\n"),
    ("    if (Math.abs(mx) > 0.05 && Math.abs(this.player.px - bx) < Math.abs(mx) * 0.25) this._iceVx = 0;\n    if (Math.abs(my) > 0.05 && Math.abs(this.player.py - by) < Math.abs(my) * 0.25) this._iceVy = 0;",
     "    // Blocked on an axis: pushing that way = walking speed (lets the corner nudge work); coasting = stop.\n"
     "    if (Math.abs(mx) > 0.05 && Math.abs(this.player.px - bx) < Math.abs(mx) * 0.25) this._iceVx = dx * sp;\n"
     "    if (Math.abs(my) > 0.05 && Math.abs(this.player.py - by) < Math.abs(my) * 0.25) this._iceVy = dy * sp;"),
    ("    if (Math.abs(this.player.px - bx) < Math.abs(mx) * 0.25) this._iceS = 0;", "    if (Math.abs(this.player.px - bx) < Math.abs(mx) * 0.25) this._iceS = dir * spd;"),
    ("    const k = Math.min(1, (onIce ? (dir ? 2.6 : 0.8) : (dir ? 3.5 : 0.4)) * dt);\n    this._iceS += (dir * spd - this._iceS) * k;\n",
     "    if (onIce && dir && Math.abs(this._iceS) < 0.15 * spd) this._iceS = dir * 0.4 * spd;   // push off\n"
     "    const k = Math.min(1, (onIce ? (dir ? (dir * this._iceS < 0 ? 6 : 4) : 0.8) : (dir ? 3.5 : 0.4)) * dt);\n"
     "    this._iceS += (dir * spd - this._iceS) * k;\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 199 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.90'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.90'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 198 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 199 bundle")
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
