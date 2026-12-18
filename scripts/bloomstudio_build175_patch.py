"""Patch the spiralside.com BloomStudio bundle from build 174 to build 175: never start the hero off the map.

  The bug: continuing a FILE save puts the hero at the saved spot with no check. If the room was made
  smaller or redrawn since that save, the spot can be off the map or inside a wall, so the hero
  started outside the room even though the room has a Spawn flag.

  The fix: after the start spot is decided (Spawn flag, save, or room centre), check it. If it is off
  the map or inside a wall, move the hero to the room's first Spawn flag (and make that the
  checkpoint), or to the nearest open tile if the room has no flag, and say so in the console.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build175_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.66", "2.10.67"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "174", "175"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Safe start spot (build 175) ----
  bsSafeStart(r) {
    // If the hero's start spot is off the room or inside a wall, use the Spawn flag (or the nearest open tile).
    if (!r || !this.player) return null;
    const cols = r.cols, rows = r.rows, T = r.tiles || [];
    const cx = Math.round(this.player.px / 32), cy = Math.round(this.player.py / 32);
    const bad = !isFinite(cx) || !isFinite(cy) || cx < 0 || cy < 0 || cx >= cols || cy >= rows || T[cy * cols + cx] === 3;
    if (!bad) return null;
    const s0 = (this.runSpawns || []).find(s => s.cx < cols && s.cy < rows);
    if (s0) {
      (this.runSpawns || []).forEach(o => { o.active = false; }); s0.active = true;
      this.player.px = s0.cx * 32; this.player.py = s0.cy * 32;
      this._checkpoint = { cx: s0.cx, cy: s0.cy };
      return 'Start spot (' + cx + ', ' + cy + ') was off the map or in a wall \u2014 started at the Spawn flag (' + s0.cx + ', ' + s0.cy + ') instead.';
    }
    const sp = this.findSpawn(T, cols, rows, this.runDoors);
    this.player.px = sp.px; this.player.py = sp.py;
    return 'Start spot (' + cx + ', ' + cy + ') was off the map or in a wall \u2014 started at the nearest open tile. Add a Spawn flag to choose.';
  }
  bsStartNote(o) {"""

SELF_TEST = r"""      // Build 175: an off-map start spot falls back to the Spawn flag; a good spot is left alone.
      {
        const keep = { p: this.player, s: this.runSpawns, c: this._checkpoint };
        let r = [];
        try {
          const room = { cols: 4, rows: 3, tiles: [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1] };
          this.runSpawns = [{ cx: 1, cy: 2, active: false }];
          this.player = { px: 640, py: 320 }; r.push(!!this.bsSafeStart(room), this.player.px === 32 && this.player.py === 64, this._checkpoint && this._checkpoint.cx === 1);
          this.player = { px: 64, py: 32 }; r.push(this.bsSafeStart(room) === null, this.player.px === 64);
        } finally { this.player = keep.p; this.runSpawns = keep.s; this._checkpoint = keep.c; }
        ok('safe start: off-map save spot -> Spawn flag + checkpoint, good spot unchanged', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.67', color: '#59e391', rows: [
          ['Fix: hero starting off the map', 'If a continued save (or anything else) would start the hero off the map or inside a wall, play now starts at the room\u2019s Spawn flag instead and says so in the console.']
        ] },
"""

PATCHES = [
    ("  bsStartNote(o) {", CODE),
    ("      this.log('\u271a Save loaded \u00b7 resuming at your last save station.', '#59e391');\n    }\n    this.stopClock();",
     "      this.log('\u271a Save loaded \u00b7 resuming at your last save station.', '#59e391');\n    }\n"
     "    { const _fix = this.bsSafeStart(r); if (_fix) this.log(_fix, '#f8d66d'); }\n"
     "    this.stopClock();"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 175 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.66'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.66'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 174 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 175 bundle")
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
