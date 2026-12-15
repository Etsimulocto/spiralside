"""Patch the spiralside.com BloomStudio bundle from build 126 to build 127: RUN starts at your Spawn flag.

The trap: every RUN in the editor silently continued the last Save Station save (that room, standing
at that station), so the start map's Spawn flag was ignored after you'd touched a Save Station once.

  * RUN in the editor always starts a new game: the start room (Settings -> Start room, or the room
    you're editing when that's "Current room") at its Spawn flag.
  * Saves still work for players: picking a FILE on the title screen continues that save as before.
    Save Stations still save.
  * The console says where play started and why, e.g.
    "Play starts in room_001 at Spawn (2, 9) - start room from Settings".
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build127_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.18", "2.10.19"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "126", "127"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# One pure helper that writes the "where did play start" console line.
START_METHODS = r"""
  // ---- Start-of-run report (build 127) ----
  bsStartNote(o) {
    // o = { room, continued, slot, spawn: {cx, cy} | null, spawns, fromSettings }
    const where = o.continued ? ('the FILE ' + o.slot + ' save point')
      : o.spawn ? ('Spawn (' + o.spawn.cx + ', ' + o.spawn.cy + ')' + (o.spawns > 1 ? ', the first of ' + o.spawns + ' Spawn flags' : ''))
      : 'the middle (this room has no Spawn flag)';
    const why = o.continued ? 'continuing a saved game'
      : o.fromSettings ? 'start room from Settings'
      : 'the room you\u2019re editing \u2014 set Settings \u2192 Start room to always begin on one map';
    return 'Play starts in ' + o.room + ' at ' + where + ' \u00b7 ' + why;
  }
"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Start-of-run report (2.10.19).
      ok('start: the report names the Spawn flag and the reason',
        this.bsStartNote({ room: 'Cave', continued: false, slot: 1, spawn: { cx: 2, cy: 9 }, spawns: 2, fromSettings: true }) ===
        'Play starts in Cave at Spawn (2, 9), the first of 2 Spawn flags \u00b7 start room from Settings', null);
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.19', color: '#59e391', rows: [
          ['RUN starts fresh', 'RUN in the editor always starts a new game at the start room\u2019s Spawn flag, even after you\u2019ve used a Save Station. Players still continue their save by picking a FILE on the title screen.'],
          ['Where am I?', 'The console says where play started and why \u2014 the start room from Settings, or the room you\u2019re editing.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 127 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- Helper method. ---
    patch("  applyStartSpawn() {", START_METHODS + "  applyStartSpawn() {")

    # --- Title-screen FILE slots mean "continue"; mark it before starting. ---
    patch("this.setState({ saveSlot: n, title: false }, () => this.startPlay());",
          "this.setState({ saveSlot: n, title: false }, () => { this._bsContinue = true; this.startPlay(); });")

    # --- startPlay: only load the save when continuing from a title-screen FILE. ---
    patch("const gs = this.loadGameSave();",
          "const bsCont = !!this._bsContinue;\n"
          "    this._bsContinue = false;\n"
          "    const gs = bsCont ? this.loadGameSave() : null;")

    # --- startPlay: report where play started, at the end of setup. ---
    patch("if (this.state.settings && this.state.settings.autoFullscreen) setTimeout(() => { if (this.state.running) this.enterFullscreen(); }, 30);",
          "if (this.state.settings && this.state.settings.autoFullscreen) setTimeout(() => { if (this.state.running) this.enterFullscreen(); }, 30);\n"
          "    this.log(this.bsStartNote({ room: r.name || ('room ' + (playIdx + 1)), continued: !!(gs && gs.cx != null && rooms[gs.room] === r), slot: this.state.saveSlot || 1,\n"
          "      spawn: (this.runSpawns || [])[0] || null, spawns: (this.runSpawns || []).length, fromSettings: sr !== 'current' && sr != null && !!rooms[sr] }), '#59e391');")

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.18'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.18'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 126 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 127 bundle")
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
