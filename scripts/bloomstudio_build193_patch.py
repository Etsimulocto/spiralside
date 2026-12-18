"""Patch the spiralside.com BloomStudio bundle from build 192 to build 193: the bow aims like the guns.

  Before: fireArrow only used the hero's left/right facing, so arrows always flew sideways - the
  right stick, the mouse crosshair and walking up/down were all ignored. Also in top-down rooms the
  aim direction reset to "none" the moment you stopped moving, so every ranged weapon fired sideways
  from a standstill (walk up, stop, shoot = sideways shot).

  Now:
  * Arrows fly along the same aim as bullets (right stick, mouse, movement; facing if nothing yet),
    and the arrow sprite turns to point where it flies.
  * Top-down keeps the last direction you moved while you stand still, so a shot from a standstill
    goes the way you were heading.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build193_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.84", "2.10.85"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "192", "193"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 193: an arrow follows the aim vector (straight up here), not just left/right.
      {
        const keep = { fx: this.fxEl, ar: this.arrows, dx: this._lastDx, dy: this._lastDy, p: this.player };
        let a = null;
        try {
          this.fxEl = document.createElement('div'); this.arrows = [];
          this.player = { px: 64, py: 64, facing: 1 }; this._lastDx = 0; this._lastDy = -1;
          this.fireArrow(0, { id: 'bow', speed: 300, dmg: 1, accent: '#fff', color: '#fff' });
          a = this.arrows[0];
        } finally { this.fxEl = keep.fx; this.arrows = keep.ar; this._lastDx = keep.dx; this._lastDy = keep.dy; this.player = keep.p; }
        ok('bow: arrows fly along the aim (up)', !!a && Math.abs(a.dx) < 0.01 && a.dy < -299 && a.ang != null, a && [a.dx, a.dy]);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.85', color: '#ffd27a', rows: [
          ['Fix: bow aims', 'Arrows now fly where you aim \u2014 right stick, mouse crosshair or the way you walk \u2014 in every direction, and the arrow points where it flies. Before, the bow only shot left or right.'],
          ['Fix: shooting from a standstill', 'Top-down: stop walking and shoot, and the shot goes the way you were heading (not sideways). Works for every ranged weapon.']
        ] },
"""

PATCHES = [
    ("""    const face = this.player.facing;
    const node = document.createElement('div');
    node.style.cssText = this.shotCss(weap.id || 'bow', 20, 6,""",
     """    const face = this.player.facing || 1;
    // Aim like the guns (build 193): right stick / mouse / movement, else facing.
    let ax = this._lastDx || 0, ay = this._lastDy || 0;
    if (!ax && !ay) { ax = face; ay = 0; }
    const al = Math.hypot(ax, ay) || 1; ax /= al; ay /= al;
    const ang = Math.atan2(ay, ax), asp = weap.speed || 360;
    const node = document.createElement('div');
    node.style.cssText = this.shotCss(weap.id || 'bow', 20, 6,"""),
    ("""    this.weaponFx(this.player.px + 16 + face * 14, this.player.py + 16, weap.id || 'bow', 'swing', 28);""",
     """    this.weaponFx(this.player.px + 16 + ax * 14, this.player.py + 16 + ay * 14, weap.id || 'bow', 'swing', 28);"""),
    ("""    const arrow = { node: node, x: this.player.px + 6, y: this.player.py + 13, dx: face * (weap.speed || 360), dy: 0, dmg: weap.dmg, weaponId: weap.id || 'bow', life: 2.4 };
    node.style.transform = 'translate(' + arrow.x + 'px,' + arrow.y + 'px) scaleX(' + face + ')';""",
     """    const arrow = { node: node, x: this.player.px + 6, y: this.player.py + 13, dx: ax * asp, dy: ay * asp, ang: ang, dmg: weap.dmg, weaponId: weap.id || 'bow', life: 2.4 };
    node.style.transform = 'translate(' + arrow.x + 'px,' + arrow.y + 'px) rotate(' + ang + 'rad)';"""),
    # Top-down: keep the last direction you moved while standing still.
    ("this.bsIceMoveTD(dx, dy, speed, dt);\n        this._lastDx = dx; this._lastDy = dy;",
     "this.bsIceMoveTD(dx, dy, speed, dt);\n        if (dx || dy) { this._lastDx = dx; this._lastDy = dy; }"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 193 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.84'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.84'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 192 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 193 bundle")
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
