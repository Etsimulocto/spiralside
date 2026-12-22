"""Patch the spiralside.com BloomStudio bundle from build 233 to build 234: HUD tool fixes.

  * The HUD no longer rebuilds every badge each second (in the HUD tool AND in play): every editor
    redraw detached and re-attached the zones, and each re-attach rebuilt the whole HUD: the boss bar refilled from empty every
    time (the "cycling / flashing") and a rebuild could land in the middle of a drag.
  * Badges in the BANNER zone (the boss bar) can be dragged and nudged too. Before, a nudge saved a
    spot the banner never used, so nothing moved.
  * The nudge box showed the text \u21ba instead of the arrow. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build234_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.16.0", "2.16.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "233", "234"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 234: a banner badge with a hand-placed spot goes to the free layer.
      {
        const src = String(this.buildHudZones);
        const r = [src.indexOf("b.pos && _fh)") >= 0, src.indexOf("z !== 'banner') { rec.el.onpointerdown") < 0];
        ok('HUD: banner badges can be dragged', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.16.1', color: '#00F6D6', rows: [
          ['HUD tool fixes', 'The boss bar no longer flashes and refills in the HUD tool, and badges in the banner (the boss bar) can be dragged and nudged like the rest.']
        ] },
"""

PATCHES = [
    ("hudRowBotRef: (el) => { if (this._hudRowBotEl !== el) { this._hudRowBotEl = el; if (el) { this._hudSig = null; this.paintHud(); } } },",
     "hudRowBotRef: (el) => { if (el && this._hudRowBotEl !== el) { this._hudRowBotEl = el; this._hudSig = null; this.paintHud(); } },   // build 234: ignore the detach of each redraw"),
    ("    this._hudZoneEls = this._hudZoneEls || {};\n    if (this._hudZoneEls[zone] === el) return;\n",
     "    this._hudZoneEls = this._hudZoneEls || {};\n    // build 234: every editor redraw detaches (null) and re-attaches the same zone; rebuilding the HUD\n    // on that made it flash once a second. Ignore the detach; a real new element still rebuilds.\n    if (!el || this._hudZoneEls[zone] === el) return;\n"),
    ("if (this._hudDrag) return; this._hudSig = null; this.paintHud();", "if (this._hudDrag) return; this.paintHud();"),
    ("        if (b.pos && _fh && z !== 'banner') {", "        if (b.pos && _fh) {"),
    ("          if (z !== 'banner') { rec.el.onpointerdown", "          { rec.el.onpointerdown"),
    ("\\u21ba puts it back in its zone.</div>", "\u21ba puts it back in its zone.</div>"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 234 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 233 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 234 bundle")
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
