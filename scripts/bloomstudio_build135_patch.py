"""Patch the spiralside.com BloomStudio bundle from build 134 to build 135: hide the Blackout fog
in the editor.

Blackout (fog) cells are drawn as dark squares over the map in the editor, which hides the tiles
and entities underneath while you edit. Now:

  * Map -> Blackout brush -> BLACKOUT . BRUSH panel has a SHOW IN EDITOR / HIDDEN IN EDITOR toggle.
  * While hidden, the room header shows a BLACKOUT HIDDEN . SHOW button, so you can switch it back
    on with any brush selected.
  * Editor view only: the fog still works in play, and it stays painted in the project.
  * The choice is remembered (saved with your settings).
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build135_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.26", "2.10.27"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "134", "135"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Editor fog layer: skipped while the setting says hidden.
OLD_FOG_DRAW = "    const FG = this.state.fogMap || [];\n    if (!running && FG.some(v => v > 0)) {"
NEW_FOG_DRAW = "    const FG = this.state.fogMap || [];\n    if (!running && !this.bsFogHidden() && FG.some(v => v > 0)) {"

# Helpers (placed before initFog).
HELPERS = r"""  // ---- Blackout visibility in the editor (build 135) ----
  bsFogHidden() { return !!((this.state.settings || {}).fogHide); }
  bsToggleFogHide() {
    // Show / hide the Blackout fog in the editor only (play is unchanged). Remembered in settings.
    const hide = !this.bsFogHidden();
    this.setState(s => ({ settings: Object.assign({}, s.settings, { fogHide: hide }) }));
    setTimeout(() => this.saveState(), 0);
    this.log(hide ? 'Blackout hidden in the editor \u00b7 it still works in play.' : 'Blackout shown in the editor.', '#8a8fac');
  }
  initFog() {"""

# Panel toggle (inside BLACKOUT . BRUSH) and header badge.
OLD_PANEL_TITLE = '<div style="font-size:8px;letter-spacing:2px;color:#8a8fac;margin-bottom:9px">BLACKOUT \u00b7 BRUSH</div>'
NEW_PANEL_TITLE = (OLD_PANEL_TITLE + "\n"
                   '                <button onclick="{{ onFogHide }}" title="Editor only: hide the fog so you can see and edit what\'s under it. It still works in play." style="{{ fogHideStyle }}">{{ fogHideLabel }}</button>')
OLD_HEADER = '                  <span style="font-size:9px;color:#5b6079">{{ mapRoomSize }}</span>'
NEW_HEADER = ('                  <span style="display:flex;align-items:center;gap:8px">\n'
              '                    <sc-if value="{{ fogHiddenBadge }}" hint-placeholder-val="{{ false }}">\n'
              '                      <button onclick="{{ onFogHide }}" title="The Blackout fog is hidden in the editor \u2014 click to show it" style="padding:2px 7px;border:1px dashed #8a8fac;border-radius:3px;background:rgba(138,143,172,0.1);color:#cfd3e6;font-size:8px;letter-spacing:1px;cursor:pointer;font-family:inherit">\u25cc BLACKOUT HIDDEN \u00b7 SHOW</button>\n'
              '                    </sc-if>\n'
              '                    <span style="font-size:9px;color:#5b6079">{{ mapRoomSize }}</span>\n'
              '                  </span>')

# Context values for the markup.
OLD_CTX = "      showFogBrush: mode === 'map' && s.brushKind === 'fog',"
NEW_CTX = ("      showFogBrush: mode === 'map' && s.brushKind === 'fog',\n"
           "      onFogHide: () => this.bsToggleFogHide(),\n"
           "      fogHiddenBadge: this.bsFogHidden() && (s.fogMap || []).some(v => v > 0),\n"
           "      fogHideLabel: this.bsFogHidden() ? '\\u25cc HIDDEN IN EDITOR \\u00b7 CLICK TO SHOW' : '\\u25c9 SHOWN IN EDITOR \\u00b7 CLICK TO HIDE',\n"
           "      fogHideStyle: 'width:100%;margin-bottom:10px;padding:6px;border:1px ' + (this.bsFogHidden() ? 'dashed #8a8fac' : 'solid #2b3150') + ';border-radius:3px;background:' + (this.bsFogHidden() ? 'rgba(138,143,172,0.14)' : '#20243b') + ';color:' + (this.bsFogHidden() ? '#cfd3e6' : '#b6b0ca') + ';font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit',")

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Blackout hide (2.10.27): the editor fog layer goes away when hidden; the play fog map is untouched.
      {
        const keepSet = this.state.settings;
        this.state.settings = Object.assign({}, keepSet, { fogHide: true });
        ok('blackout: hidden in the editor when fogHide is on', this.bsFogHidden() === true, this.state.settings.fogHide);
        this.state.settings = keepSet;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.27', color: '#8a8fac', rows: [
          ['Hide Blackout in the editor', 'Map \u2192 Blackout \u2192 SHOWN / HIDDEN IN EDITOR. Hidden fog still works in play; the room header shows BLACKOUT HIDDEN \u00b7 SHOW to bring it back.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 135 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch(OLD_FOG_DRAW, NEW_FOG_DRAW)
    patch("  initFog() {", HELPERS)
    patch(OLD_PANEL_TITLE, NEW_PANEL_TITLE)
    patch(OLD_HEADER, NEW_HEADER)
    patch(OLD_CTX, NEW_CTX)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.26'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.26'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 134 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 135 bundle")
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
