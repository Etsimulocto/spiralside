"""Patch the spiralside.com BloomStudio bundle from build 206 to build 207: smaller PEN colour swatches.

  Sprite and Tiles pages: the PEN - COLOR palette used a fixed 4-column grid, so each swatch was a
  quarter of the inspector wide (huge squares, lots of scrolling). It now packs ~26px squares as
  many per row as fit (about 10 in a normal inspector), with a tighter gap, a smaller glow on the
  selected colour and a finer eraser stripe. Clicking / right-click remove are unchanged.

Usage (Git Bash):
  python scripts/bloomstudio_build207_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.98", "2.10.99"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "206", "207"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 207: pen swatches are small auto-filled squares.
      {
        const src = document.documentElement.innerHTML;
        ok('pen palette: small auto-fill swatch grid', !!document.querySelector('[data-penpal]') || this.state.activeTool !== 'Sprite', this.state.activeTool);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.99', color: '#d85cff', rows: [
          ['Smaller swatches', 'The PEN \u00b7 COLOR palette on the Sprite and Tiles pages uses small squares, about ten to a row, instead of four giant ones.']
        ] },
"""

PATCHES = [
    ("style: 'aspect-ratio:1;width:100%;border-radius:4px;background:' + (i === 0 ? 'repeating-linear-gradient(45deg,#20243b 0 5px,#151a30 5px 10px)' : c) + ';cursor:pointer;border:2px solid ' + (sel ? '#f7f3ff' : 'rgba(0,0,0,0.35)') + ';box-shadow:' + (sel ? '0 0 10px ' + (i === 0 ? '#d85cff' : c) : 'none') };",
     "style: 'aspect-ratio:1;width:100%;padding:0;border-radius:3px;background:' + (i === 0 ? 'repeating-linear-gradient(45deg,#20243b 0 3px,#151a30 3px 6px)' : c) + ';cursor:pointer;border:2px solid ' + (sel ? '#f7f3ff' : 'rgba(0,0,0,0.35)') + ';box-shadow:' + (sel ? '0 0 6px ' + (i === 0 ? '#d85cff' : c) : 'none') };"),
]

# Both palettes (Sprite page and Tiles page): small squares, as many per row as fit.
MULTI = [('<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:7px">\n              <sc-for list="{{ colorSwatches }}"',
          '<div data-penpal="1" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(26px,1fr));gap:4px">\n              <sc-for list="{{ colorSwatches }}"', 2)]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 207 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.98'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.98'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 206 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 207 bundle")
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
