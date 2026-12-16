"""Patch the spiralside.com BloomStudio bundle from build 136 to build 137: delete Blackout fog.

Blackout could only be erased one brush-square at a time (click a painted cell with the
Blackout brush). Now the BLACKOUT . BRUSH panel has:

  * CLEAR THIS ROOM  - removes every Blackout cell in the room you're editing.
  * CLEAR ALL ROOMS  - removes Blackout from every room in the project.
  Both ask to confirm first (there is no undo for map edits) and say how many cells went.
  The buttons are greyed out when there is nothing to clear.
  * The panel help text now mentions that clicking a painted cell erases it.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build137_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.28", "2.10.29"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "136", "137"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Helpers placed just before the build 135 Blackout-visibility helpers.
HELPERS = r"""  // ---- Clear Blackout (build 137) ----
  bsFogCount(all) {
    // Painted Blackout cells: this room (live map), or every room (others from their saved copy).
    const s = this.state, here = (s.fogMap || []).filter(v => v > 0).length;
    if (!all) return here;
    return (s.rooms || []).reduce((n, r, i) => n + (i === s.roomIndex ? here : (r.fog || []).filter(v => v > 0).length), 0);
  }
  bsClearFog(all, skipConfirm) {
    // Remove Blackout from this room or from every room (asks first; map edits have no undo).
    const n = this.bsFogCount(all);
    if (!n) { this.log('No Blackout to clear' + (all ? ' in any room.' : ' in this room.'), '#5b6079'); return 0; }
    if (!skipConfirm && !window.confirm('Delete ' + n + ' Blackout cell' + (n === 1 ? '' : 's') + (all ? ' from EVERY room' : ' from this room') + '? This cannot be undone.')) return 0;
    this.setState(s => {
      const next = { fogMap: new Array(s.cols * s.rows).fill(0) };
      if (all) next.rooms = (s.rooms || []).map((r, i) => i === s.roomIndex ? Object.assign({}, r, { fog: new Array(r.cols * r.rows).fill(0) }) : (r.fog ? Object.assign({}, r, { fog: null }) : r));
      return next;
    });
    setTimeout(() => this.saveState(), 0);
    this.log('Cleared ' + n + ' Blackout cell' + (n === 1 ? '' : 's') + (all ? ' from every room.' : ' from this room.'), '#8a8fac');
    return n;
  }
  // ---- Blackout visibility in the editor (build 135) ----"""

# Two buttons under the show/hide toggle in the BLACKOUT . BRUSH panel.
OLD_TOGGLE = ('                <button onclick="{{ onFogHide }}" title="Editor only: hide the fog so you can see and edit what\'s under it. '
              'It still works in play." style="{{ fogHideStyle }}">{{ fogHideLabel }}</button>')
NEW_TOGGLE = (OLD_TOGGLE + "\n"
              '                <div style="display:flex;gap:6px;margin:-4px 0 10px">\n'
              '                  <button onclick="{{ onFogClearRoom }}" title="Delete every Blackout cell in this room" style="{{ fogClearRoomStyle }}">\u2715 CLEAR THIS ROOM ({{ fogCountRoom }})</button>\n'
              '                  <button onclick="{{ onFogClearAll }}" title="Delete Blackout from every room in the project" style="{{ fogClearAllStyle }}">\u2715 CLEAR ALL ROOMS ({{ fogCountAll }})</button>\n'
              '                </div>')

# Help text: mention click-to-erase.
OLD_HELP = 'Paints a square of fog from the cell you click \u2014 black out a whole secret room in one drag. Click a painted cell to erase at the same size.'
NEW_HELP = 'Paints a square of fog from the cell you click \u2014 black out a whole secret room in one drag. Click a painted cell to erase at the same size, or use CLEAR above to remove it all.'

# Context values for the markup.
OLD_CTX = "      onFogHide: () => this.bsToggleFogHide(),"
NEW_CTX = (OLD_CTX + "\n"
           "      onFogClearRoom: () => this.bsClearFog(false),\n"
           "      onFogClearAll: () => this.bsClearFog(true),\n"
           "      fogCountRoom: s.brushKind === 'fog' ? this.bsFogCount(false) : 0,\n"
           "      fogCountAll: s.brushKind === 'fog' ? this.bsFogCount(true) : 0,\n"
           "      fogClearRoomStyle: this.bsFogClearStyle(s.brushKind === 'fog' && this.bsFogCount(false) > 0),\n"
           "      fogClearAllStyle: this.bsFogClearStyle(s.brushKind === 'fog' && this.bsFogCount(true) > 0),")

# Button style helper (placed with the helpers).
STYLE_HELPER = r"""  bsFogClearStyle(on) {
    // Red when there is something to clear, greyed out otherwise.
    return 'flex:1;padding:6px 4px;border:1px solid ' + (on ? '#ff6f91' : '#2b3150') + ';border-radius:3px;background:' + (on ? 'rgba(255,111,145,0.1)' : '#151a30')
      + ';color:' + (on ? '#ff6f91' : '#5b6079') + ';font-size:8px;letter-spacing:1px;cursor:' + (on ? 'pointer' : 'default') + ';font-family:inherit';
  }
"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Clear Blackout (2.10.29): this room and every room.
      {
        const keep = { fogMap: this.state.fogMap, rooms: this.state.rooms };
        const n = this.state.cols * this.state.rows;
        this.state.fogMap = new Array(n).fill(0).map((v, i) => i < 5 ? 1 : 0);
        this.state.rooms = (keep.rooms || []).map((r, i) => i === this.state.roomIndex ? r : Object.assign({}, r, { fog: new Array(r.cols * r.rows).fill(0).map((v, j) => j < 3 ? 1 : 0) }));
        const here = this.bsFogCount(false), all = this.bsFogCount(true);
        ok('blackout: counts this room and all rooms', here === 5 && all === 5 + 3 * Math.max(0, (keep.rooms || []).length - 1), [here, all]);
        this.state.fogMap = keep.fogMap; this.state.rooms = keep.rooms;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.29', color: '#8a8fac', rows: [
          ['Clear Blackout', 'Map \u2192 Blackout \u2192 CLEAR THIS ROOM or CLEAR ALL ROOMS deletes the fog (asks first).']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 137 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch("  // ---- Blackout visibility in the editor (build 135) ----", STYLE_HELPER + HELPERS)
    patch(OLD_TOGGLE, NEW_TOGGLE)
    patch(OLD_HELP, NEW_HELP)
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.28'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.28'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 136 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 137 bundle")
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
