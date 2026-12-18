"""Patch the spiralside.com BloomStudio bundle from build 182 to build 183: stand on top of a ladder.

  The bug: in sidescroll, the top of a ladder had nothing to stand on. Climbing off the top, the hero
  hopped up and then fell - beside the ledge if the ladder ran past it.

  The fix: the TOP RUNG of every ladder is a one-way ledge for the hero (like a one-way tile):
  * You land on it after climbing up, and can stand / walk on it.
  * Jumping up through it from below still works (only something falling onto the lip lands).
  * Pressing down while standing on it still climbs you down (on the ladder it is not solid).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build183_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.74", "2.10.75"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "182", "183"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Ladder tops are one-way ledges (build 183) ----
  bsLadderTop(cx, cy) {
    // Is (cx, cy) the top rung of a ladder (a ladder cell with no ladder directly above)?
    const L = this.runLadders || [];
    if (this._ladTopSrc !== L) {
      this._ladTopSrc = L;
      const all = new Set(L.map(l => l.cx + ',' + l.cy));
      this._ladTops = new Set(L.filter(l => !all.has(l.cx + ',' + (l.cy - 1))).map(l => l.cx + ',' + l.cy));
    }
    return this._ladTops.has(cx + ',' + cy);
  }
  pointSolid(x, y, forPlayer) {"""

SELF_TEST = r"""      // Build 183: the top rung of a ladder holds the hero up (not while climbing, not when rising).
      {
        const keep = { l: this.runLadders, ss: this._ssMode, run: this.state.running, ol: this._onLadder, vy: this._vy, p: this.player };
        let r = [];
        try {
          this.state.running = true; this._ssMode = true; this._onLadder = false; this._vy = 0;
          this.runLadders = [{ cx: 2, cy: 3 }, { cx: 2, cy: 4 }];
          this.player = { px: 64, py: 64, facing: 1 };
          r.push(this.bsLadderTop(2, 3), !this.bsLadderTop(2, 4), this.pointSolid(80, 98, true));
          this._onLadder = true; const climbing = this.pointSolid(80, 98, true);
          this.runLadders = []; const plain = this.pointSolid(80, 98, true); this.runLadders = [{ cx: 2, cy: 3 }, { cx: 2, cy: 4 }];
          r.push(climbing === plain);
          this._onLadder = false; this._vy = -200; r.push(this.pointSolid(80, 98, true) === plain);
        } finally { this.runLadders = keep.l; this._ssMode = keep.ss; this.state.running = keep.run; this._onLadder = keep.ol; this._vy = keep.vy; this.player = keep.p; }
        ok('ladder top: top rung found, lip holds a hero above it, not while climbing or rising', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.75', color: '#d8b26a', rows: [
          ['Fix: top of ladders', 'In sidescroll the top rung of a ladder is now a ledge: climb up and you stand on it instead of falling off. Jump up through it, or press down on it to climb back down.']
        ] },
"""

PATCHES = [
    ("  pointSolid(x, y, forPlayer) {", CODE),
    ("    if (cx >= 0 && cy >= 0 && cx < cols && cy < rows) {\n      const v = this.state.mapTiles[cy * cols + cx];\n      // One-way ledge:",
     "    if (cx >= 0 && cy >= 0 && cx < cols && cy < rows) {\n"
     "      // Ladder top = one-way ledge for the hero in sidescroll (build 183).\n"
     "      if (forPlayer && this._ssMode && this.state.running && !this._onLadder && this.runLadders && this.runLadders.length && this.bsLadderTop(cx, cy)\n"
     "        && y - cy * 32 <= 10 && (this._vy || 0) >= 0 && this.player && this.player.py + 30 <= cy * 32 + 10) return true;\n"
     "      const v = this.state.mapTiles[cy * cols + cx];\n      // One-way ledge:"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 183 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.74'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.74'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 182 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 183 bundle")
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
