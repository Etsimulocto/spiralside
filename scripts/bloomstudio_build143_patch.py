"""Patch the spiralside.com BloomStudio bundle from build 142 to build 143: the pause menu's CARDS
panel always shows in play when it is switched on.

Build 142 hid the CARDS panel in the game while no Card pickups were placed anywhere, so a menu
designed with CARDS on showed no CARDS panel when paused. Now:
  * CARDS shows whenever it is on in Menu -> PANELS (switch it off there to hide it).
  * With no cards placed it says "No cards to find yet." in play (the editor preview keeps the
    how-to hint).
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build143_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.34", "2.10.35"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "142", "143"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')


PATCHES = [
    # CARDS is shown whenever it is switched on (it used to hide in play with no cards placed).
    ("    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id] && (x.id !== 'cards' || preview || this.bsCardsTotal() > 0));",
     "    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id]);"),
    # Empty message: editor hint in the preview, plain words in the game.
    ("        : h('div', { style: Object.assign({}, textSt, { opacity: 0.5 }) }, 'Place Card pickups on the map (Map \\u2192 ENTITIES \\u2192 Card).'));",
     "        : h('div', { style: Object.assign({}, textSt, { opacity: 0.5 }) }, preview ? 'Place Card pickups on the map (Map \\u2192 ENTITIES \\u2192 Card).' : 'No cards to find yet.'));"),
]

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // CARDS panel (2.10.35): shown in play when it is on, even with no cards placed.
      {
        const keep = this.state.menuDesign;
        this.state.menuDesign = { panels: [{ id: 'cards', on: true }, { id: 'menu', on: true }] };
        let shown = false;
        try { const el = this.bsPauseScreen(false); shown = JSON.stringify(el, (k, v) => (k === '_owner' || k === '_store') ? undefined : v).indexOf('CARDS') >= 0; } catch (e) { shown = false; }
        ok('cards: the CARDS panel shows in play even with no cards placed', shown, shown);
        this.state.menuDesign = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.35', color: '#e7c6ff', rows: [
          ['CARDS in the pause menu', 'The CARDS panel now always shows in play when it\u2019s on in Menu \u2192 PANELS, even before any cards are placed.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 143 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.34'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.34'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 142 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 143 bundle")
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
