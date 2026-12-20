"""Patch the spiralside.com BloomStudio bundle from build 215 to build 216: ice glide with a controller.

  On top-down ice, letting go of the left stick sometimes killed the glide on one axis ("stops dead
  sideways, one time then not the next"): a released stick springs back PAST centre for a moment,
  and that flick read as "turn around", which grips hard. Keyboards never do it.
  On ice now:
  * a reverse input against the slide is ignored for its first 0.12 s (a real turn still turns);
  * a barely-tilted stick (under 35% after the dead zone) counts as let go, so it glides.
  The pet (same ice code) gets the same. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build216_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.7", "2.11.8"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "215", "216"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 216: a short reverse flick (stick spring-back) does not brake an ice glide.
      {
        const keep = { p: this.player, mv: this.movePlayer, on: this._iceOn, vx: this._iceVx, vy: this._iceVy, rx: this._iceRevX, ry: this._iceRevY, oi: this.bsOnIce };
        let r = [];
        try {
          this.player = { px: 100, py: 100 }; this.movePlayer = (x, y) => { this.player.px += x; this.player.py += y; }; this.bsOnIce = () => true;
          this._iceOn = true; this._iceVx = 120; this._iceVy = 0; this._iceRevX = 0; this._iceRevY = 0;
          this.bsIceMoveTD(-0.6, 0, 2, 0.016); const v1 = this._iceVx;        // spring-back flick: ignored
          this.bsIceMoveTD(0.2, 0, 2, 0.016); const v2 = this._iceVx;         // barely tilted: glides
          r = [v1 > 110, v2 > 105];
        } finally { this.player = keep.p; this.movePlayer = keep.mv; this._iceOn = keep.on; this._iceVx = keep.vx; this._iceVy = keep.vy; this._iceRevX = keep.rx; this._iceRevY = keep.ry; this.bsOnIce = keep.oi; }
        ok('ice: stick spring-back flick and a barely-tilted stick keep the glide', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.8', color: '#d85cff', rows: [
          ['Fix: controller on ice', 'Letting go of the stick on top-down ice no longer stops the glide dead now and then \u2014 the stick\u2019s spring-back flick past centre is ignored on ice. Holding the other way still turns you round.']
        ] },
"""

PATCHES = [
    ("    this._iceVx = ease(dx, this._iceVx); this._iceVy = ease(dy, this._iceVy);",
     "    // Build 216: controller release. A let-go stick springs back past centre for a moment, which read\n"
     "    // as 'turn round' (hard grip). On ice: a barely-tilted input = no input, and a reverse against the\n"
     "    // slide only counts once it has been held 0.12 s.\n"
     "    const nowI = performance.now();\n"
     "    const gate = (d, v, key) => {\n"
     "      if (Math.abs(d) < 0.35) { this[key] = 0; return 0; }\n"
     "      if (d * v < 0 && Math.abs(v) > 0.3 * sp) { if (!this[key]) this[key] = nowI; if (nowI - this[key] < 120) return 0; }\n"
     "      else this[key] = 0;\n"
     "      return d;\n"
     "    };\n"
     "    dx = gate(dx, this._iceVx, '_iceRevX'); dy = gate(dy, this._iceVy, '_iceRevY');\n"
     "    this._iceVx = ease(dx, this._iceVx); this._iceVy = ease(dy, this._iceVy);"),
    ("_iceSOn: false, _iceS: 0, _iceOn: false, _iceVx: 0, _iceVy: 0 }", "_iceSOn: false, _iceS: 0, _iceOn: false, _iceVx: 0, _iceVy: 0, _iceRevX: 0, _iceRevY: 0 }"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 216 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.7'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.7'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 215 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 216 bundle")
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
