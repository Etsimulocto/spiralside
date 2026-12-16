"""Patch the spiralside.com BloomStudio bundle from build 137 to build 138: bombs (and missiles)
in the pause menu's EQUIPMENT panel.

  * EQUIPMENT gets an ITEMS section under POWER-UPS: Bombs and Missiles with their icons
    (your own Bomb / Missile Pack sprites if you've set them) and how many you're carrying.
    Bombs are always listed; Missiles only once you have some.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build138_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.29", "2.10.30"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "137", "138"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ITEMS section after the power-ups in bsMenuEquip.
OLD_GEAR_NONE = "    if (!gear.length) rows.push(this.bsMenuLine('g-none', null, 'None yet', null, textSt, { opacity: 0.5 }));"
NEW_GEAR_NONE = (OLD_GEAR_NONE + "\n"
                 "    // ITEMS (build 138): bombs always, missiles once you have some.\n"
                 "    rows.push(this.bsMenuSub('ITEMS', textSt));\n"
                 "    this.bsMenuItems(preview).forEach(it => rows.push(this.bsMenuLine('i-' + it.id, it.icon, it.label, String(it.count), textSt, it.count ? null : { opacity: 0.5 })));")

# Helper: the item list (placed before bsMenuEquip).
HELPERS = r"""  bsMenuItems(preview) {
    // Carried items for the EQUIPMENT panel: [{ id, icon, label, count }].
    const n = k => Math.max(0, Math.round(Number(this.getVar(k)) || 0));
    const out = [{ id: 'bombs', icon: this.bombGlyph(20), label: 'Bombs', count: n('bombs') }];
    const m = n('missiles');
    if (m > 0 || preview) out.push({ id: 'missiles', icon: this.missilePackGlyph(20), label: 'Missiles', count: m });
    return out;
  }
  bsMenuEquip(d, preview, panelStyle, h2, textSt, hasStats) {"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Menu items (2.10.30): bombs listed in EQUIPMENT with the live count.
      {
        const keepB = this.bombCount;
        this.bombCount = 4;
        const it = this.bsMenuItems(false);
        ok('menu: EQUIPMENT lists bombs with their count', it[0] && it[0].id === 'bombs' && it[0].count === 4, it.map(x => x.id + ':' + x.count));
        this.bombCount = keepB;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.30', color: '#ff9d5c', rows: [
          ['Pause menu: items', 'EQUIPMENT now has an ITEMS section \u2014 Bombs (and Missiles once you have some) with their icons and counts.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 138 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch(OLD_GEAR_NONE, NEW_GEAR_NONE)
    patch("  bsMenuEquip(d, preview, panelStyle, h2, textSt, hasStats) {", HELPERS)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.29'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.29'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 137 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 138 bundle")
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
