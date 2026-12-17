"""Patch the spiralside.com BloomStudio bundle from build 173 to build 174: a black frame around the room in play.

  * In play (not first-person) a black frame sits on top of every layer: its inner edge is 2px inside
    the room boundary, and it reaches out to the edges of the screen. Anything poking out past the
    room (enemy glows, spikes, sprites hanging over the edge, edge seams) is covered.
  * Same colour as the play screen background, so it blends into the screen edges.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build174_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.65", "2.10.66"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "173", "174"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Room frame in play (build 174) ----
  bsRoomFrame(bw, bh) {
    // A box 2px inside the room whose huge shadow paints black over everything outside it.
    return React.createElement('div', { key: 'roomframe', 'data-roomframe': '1', style: { position: 'absolute', left: '2px', top: '2px', width: (bw - 4) + 'px', height: (bh - 4) + 'px',
      boxShadow: '0 0 0 4000px #06070f', pointerEvents: 'none', zIndex: 999 } });
  }
  buildMapGrid() {"""

SELF_TEST = r"""      // Build 174: the room frame is 2px inside the room and paints outward.
      {
        const f = this.bsRoomFrame(320, 256), st = (f && f.props && f.props.style) || {};
        ok('room frame: inset 2px, 316x252, shadow reaches out, on top', st.left === '2px' && st.width === '316px' && st.height === '252px' && /4000px/.test(st.boxShadow) && st.zIndex === 999, st);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.66', color: '#59e391', rows: [
          ['Room frame', 'In play a black frame covers everything outside the room, from 2px inside its edge out to the screen edges \u2014 nothing pokes out past the room any more.']
        ] },
"""

PATCHES = [
    ("  buildMapGrid() {", CODE),
    ("    this.bsRoomFxLayers(layers, bw, bh, running);\n",
     "    this.bsRoomFxLayers(layers, bw, bh, running);\n    if (running && !rayMode) layers.push(this.bsRoomFrame(bw, bh));\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 174 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.65'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.65'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 173 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 174 bundle")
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
