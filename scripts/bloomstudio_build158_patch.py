"""Patch the spiralside.com BloomStudio bundle from build 157 to build 158: the Export tool's inspector
buttons (EXPORT / IMPORT .bloom.json, CLEAR LOCAL SAVE, version bumps, ...) are back.

  * Build 157 turned off the generic "properties" switch for the Export tool so the viewport could
    show the GAME REPORT - but the inspector's Export panel lives inside that same switch, so its
    buttons vanished. The viewport now has its own switch; the inspector is untouched.
  * Self-test check: on the Export tool the inspector panel is on and the old viewport visor is off.

Usage (Git Bash):
  python scripts/bloomstudio_build158_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.49", "2.10.50"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "157", "158"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test check (window.bloomHudTest()).
SELF_TEST = r"""      // Build 158: on the Export tool the inspector keeps its panel; only the viewport visor is swapped.
      {
        const keepT = this.state.activeTool, keepR = this.state.running;
        this.state.activeTool = 'Export'; this.state.running = false;
        let v = null; try { v = this.renderVals(); } catch (e) { v = null; }
        ok('export: inspector panel shows, viewport shows the report not the visor', !!(v && v.showProps && v.showExportPanel && !v.showPropsVp && v.showExportReport), v && [v.showProps, v.showExportPanel, v.showPropsVp, v.showExportReport]);
        this.state.activeTool = keepT; this.state.running = keepR;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.50', color: '#59e391', rows: [
          ['Export buttons are back', 'The Export inspector (EXPORT / IMPORT .bloom.json, CLEAR LOCAL SAVE, version) went missing with the GAME REPORT in 2.10.49 \u2014 fixed.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    # showProps goes back to what it was (the inspector uses it); the viewport visor gets showPropsVp.
    ("showProps: mode === 'props' && t !== 'Settings' && t !== 'Music' && t !== 'Export' && !(t === 'Run' && s.title),",
     "showProps: mode === 'props' && t !== 'Settings' && t !== 'Music' && !(t === 'Run' && s.title), showPropsVp: mode === 'props' && t !== 'Settings' && t !== 'Music' && t !== 'Export' && !(t === 'Run' && s.title),"),
    ('        <sc-if value="{{ showProps }}" hint-placeholder-val="{{ true }}">\n          <div style="width:440px',
     '        <sc-if value="{{ showPropsVp }}" hint-placeholder-val="{{ true }}">\n          <div style="width:440px'),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 158 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.49'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.49'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 157 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 158 bundle")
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
