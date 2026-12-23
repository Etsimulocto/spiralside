"""Patch the spiralside.com BloomStudio bundle from build 253 to build 254: MINIMAP button in the HUD editor.

  The minimap HUD badge (build 244) could only be added from Actor > FPS . GAME SETTINGS, or by changing a
  badge's kind. The HUD tool now has a MINIMAP button under HEALTH PIPS: + ADD MINIMAP puts the badge on
  the HUD (top right) and selects it for editing; once it is there the button just selects it.
  bsHudAddMap now returns the badge id. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build254_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.28.1", "2.28.2"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "253", "254"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: the button handler exists and finds / reports the minimap badge id.
SELF_TEST = r"""      // Build 254: MINIMAP button in the HUD editor.
      {
        const r = [typeof this.bsHudMapEdit === 'function', typeof this.bsHudMapId === 'function', this.bsHudHasMap() === !!this.bsHudMapId()];
        ok('HUD editor minimap button', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.28.2', color: '#d85cff', rows: [
          ['Minimap in the HUD editor', 'Tool 14 \u00b7 HUD has a MINIMAP button under HEALTH PIPS: + ADD MINIMAP puts the map on the HUD and selects it, ready to drag and size. Once it is there, the button selects it.']
        ] },
"""

NEW_METHODS = r"""  // ---- Build 254: MINIMAP button in the HUD editor ----
  bsHudMapId() {
    // The id of the minimap badge on the HUD, or null.
    const z = (this.hudCfg().zones || {});
    for (const k of this.HUD_ZONES) { const b = (z[k] || []).find(x => x.kind === 'minimap'); if (b) return b.id; }
    return null;
  }
  bsHudMapEdit() {
    // + ADD MINIMAP (or select it when it is already on the HUD), ready to drag and size.
    let id = this.bsHudMapId();
    if (!id) id = this.bsHudAddMap();
    this.hudBackfillChrome();
    this.setState({ hudEdit: true, hudSel: id || null });
  }
"""

PATCHES = [
    # 1. The button under HEALTH PIPS.
    ('              <button type="button" onclick="{{ bsEditHealthPips }}" style="display:block;width:100%;margin-top:8px;padding:8px;border:1px solid #d85cff;border-radius:3px;background:rgba(216,92,255,0.1);color:#d85cff;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">{{ bsHealthPipsLabel }}</button>\n',
     '              <button type="button" onclick="{{ bsEditHealthPips }}" style="display:block;width:100%;margin-top:8px;padding:8px;border:1px solid #d85cff;border-radius:3px;background:rgba(216,92,255,0.1);color:#d85cff;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">{{ bsHealthPipsLabel }}</button>\n'
     '              <button type="button" onclick="{{ bsHudMapBtn }}" style="display:block;width:100%;margin-top:8px;padding:8px;border:1px solid #37d0ff;border-radius:3px;background:rgba(55,208,255,0.1);color:#37d0ff;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">{{ bsHudMapLabel }}</button>\n'),
    # 2. Its handler and label.
    ("      bsHealthPipsLabel: this.",
     "      bsHudMapBtn: () => this.bsHudMapEdit(),   // build 254\n"
     "      bsHudMapLabel: this.bsHudMapId() ? 'MINIMAP \\u00b7 CLICK TO EDIT' : '+ ADD MINIMAP',\n"
     "      bsHealthPipsLabel: this."),
    # 3. bsHudAddMap returns the new badge's id.
    ("    this.log('Minimap is on the HUD (top right) \\u2014 drag it and size it in tool 14 \\u00b7 HUD', '#37d0ff');\n  }",
     "    this.log('Minimap is on the HUD (top right) \\u2014 drag it and size it in tool 14 \\u00b7 HUD', '#37d0ff');\n    return id;   // build 254\n  }"),
    # 4. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 254 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.28.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.28.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 246 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 247 bundle")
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
