"""Patch the spiralside.com BloomStudio bundle from build 144 to build 145: in the FREE menu layout,
a panel that has no saved place yet (QUESTS, added in build 144) starts right under the panel above
it in the PANELS list, instead of on the side-by-side default spot (which could sit on top of a
panel you had already moved, e.g. CARDS).

  * New panel, FREE layout: x = the panel above's x, y = just under it (auto-height panels are
    reckoned at 240px), same width, height AUTO. Drag it anywhere after that, as usual.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build145_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.36", "2.10.37"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "144", "145"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

PATCHES = [
    # bsMenuFreeBoxes: after saved boxes are applied, unplaced panels go under the panel above.
    ("      if (x.h != null) o.h = Math.max(0, Number(x.h) || 0);\n    });",
     "      if (x.h != null) o.h = Math.max(0, Number(x.h) || 0);\n    });\n"
     "    // A panel with no saved place yet, below a panel that has one, starts right under it\n"
     "    // (build 145) - a panel added later never lands on top of one you already moved.\n"
     "    let prevBox = null;\n"
     "    (d.panels || []).forEach(x => {\n"
     "      if (!x || !x.id || !out[x.id]) return;\n"
     "      if (x.x == null && x.y == null && prevBox && prevBox.saved) {\n"
     "        const nb = { x: prevBox.x, y: prevBox.y + (prevBox.h > 0 ? prevBox.h : 240) + gap, w: prevBox.w, h: 0 };\n"
     "        // Slide down past any moved panel it would sit on (reckoning 240px for itself).\n"
     "        for (let tries = 0; tries < 12; tries++) {\n"
     "          const hit = (d.panels || []).find(o => o && o.id !== x.id && o.x != null && out[o.id] && o.on !== false && nb.x < out[o.id].x + out[o.id].w && out[o.id].x < nb.x + nb.w && nb.y < out[o.id].y + (out[o.id].h > 0 ? out[o.id].h : 240) && out[o.id].y < nb.y + 240);\n"
     "          if (!hit) break;\n"
     "          nb.y = out[hit.id].y + (out[hit.id].h > 0 ? out[hit.id].h : 240) + gap;\n"
     "        }\n"
     "        out[x.id] = nb;\n"
     "      }\n"
     "      prevBox = Object.assign({ saved: x.x != null || (prevBox && prevBox.saved && x.x == null) }, out[x.id]);\n"
     "    });"),
]

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // FREE layout (2.10.37): a new panel starts under the moved panel above it.
      {
        const keep = this.state.menuDesign;
        this.state.menuDesign = { layout: 'free', panels: [{ id: 'menu', on: true, x: 864, y: 140, w: 280, h: 0 }, { id: 'quests', on: true }, { id: 'cards', on: true, x: 844, y: 460, w: 280, h: 405 }] };
        const b = this.bsMenuFreeBoxes(this.bsMenuDesign()).quests;
        ok('menu free: a new panel starts under the panel above it, clear of moved panels', b && b.x === 864 && b.y === 460 + 405 + 10 && b.w === 280, b);
        this.state.menuDesign = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.37', color: '#78a9ff', rows: [
          ['Menu FREE layout', 'A newly added panel (like QUESTS) starts right under the panel above it in PANELS (sliding past any panel you already moved) instead of on top of one.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 145 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.36'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.36'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 144 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 145 bundle")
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
