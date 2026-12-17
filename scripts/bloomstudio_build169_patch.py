"""Patch the spiralside.com BloomStudio bundle from build 168 to build 169: attacking no longer shows the hurt pose.

  The bug: every attack (swing, shot, cast, throw) set the same short flash timer that taking damage sets.
  The hero pose code reads that flash as "hurt", so the DAMAGED sprite played on every attack.

  The fix: doAttack remembers which flash it started; the hurt pose shows only for a flash it did not
  start (a real hit). The gold attack glow stays.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build169_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.60", "2.10.61"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "168", "169"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Is the hero flashing because they got hurt (not because they attacked)? Inserted before doAttack.
CODE = r"""  // ---- Hurt pose only on a real hit (build 169) ----
  bsHeroHurt(t) { return t < (this._flashUntil || 0) && this._flashUntil !== this._atkFlashAt; }
  doAttack(t) {"""

SELF_TEST = r"""      // Build 169: an attack flash is not a hurt flash; a hit after it is.
      {
        const keep = { f: this._flashUntil, a: this._atkFlashAt };
        let r = [];
        try {
          this._flashUntil = 1160; this._atkFlashAt = 1160; r.push(this.bsHeroHurt(1000));
          this._flashUntil = 1200; r.push(this.bsHeroHurt(1000));
          r.push(this.bsHeroHurt(1300));
        } finally { this._flashUntil = keep.f; this._atkFlashAt = keep.a; }
        ok('hurt pose: not on an attack flash, yes on a hit, not after the flash ends', JSON.stringify(r) === '[false,true,false]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.61', color: '#ff75bd', rows: [
          ['Fix: hurt pose on attack', 'Swinging, shooting, casting or throwing no longer plays the hero\u2019s DAMAGED sprite. It only shows when you actually get hit. The gold attack glow stays.']
        ] },
"""

PATCHES = [
    ("  doAttack(t) {", CODE),
    ("    this._attackUntil = t + 180;\n    this._flashUntil = t + 160;\n",
     "    this._attackUntil = t + 180;\n    this._flashUntil = t + 160;\n    this._atkFlashAt = this._flashUntil;\n"),
    ("        else if (flash) pose = 'hurt';", "        else if (this.bsHeroHurt(t)) pose = 'hurt';"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 169 changes to the app document."""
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
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.60'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.60'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 168 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 169 bundle")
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
