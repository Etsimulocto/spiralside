"""Patch the spiralside.com BloomStudio bundle from build 196 to build 197: things in water (and on see-through tiles) block again.

  Before: solidAt answered the TILE first and returned early in four cases, so placed things on those
  cells (bomb walls, doors, gates, push blocks, hook blocks, boulders, barricades, missile doors,
  solid props, signs, ball vents, pet doors) never got checked:
  * a water cell when the hero can swim (fins, cape, a swimming pet) - you swam through bomb walls
  * a water cell for a swimming enemy
  * a tile set to COLLISION > NO MASK
  * a FLY OVER tile with the cape
  Now the "things on this cell" check is its own method, bsEntSolid, and those four cases ask it
  instead of saying "passable". Everything else is unchanged.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build197_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.88", "2.10.89"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "196", "197"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The old tail of solidAt: "things placed on this cell" (only while playing), then "passable".
OLD_ENT = r"""    if (this.state.running) {
      if (this.runDoors && this.runDoors.some(d => !d.opened && this.inFoot(d, cx, cy))) return true;
      if (this.runBoulders && this.runBoulders.some(b => !b.broken && this.inFoot(b, cx, cy))) return true;
      if (this.runPushBlocks && this.runPushBlocks.some(b => this.inFoot(b, cx, cy))) return true;
      if (this.runHookBlocks && this.runHookBlocks.some(b => b.cx === cx && b.cy === cy)) return true;
      if (this.runGates && this.runGates.some(g => !(this._gatesOpen || {})[g.ch || 0] && this.inFoot(g, cx, cy))) return true;
      if (this.runBombWalls && this.runBombWalls.some(b => !b.broken && this.inFoot(b, cx, cy))) return true;
      if (this.runBarricades && this.runBarricades.some(b => !b.broken && this.inFoot(b, cx, cy))) return true;
      if (this.runMissileDoors && this.runMissileDoors.some(b => !b.open && b.cx === cx && b.cy === cy)) return true;
      if (this.state.entities.some(e => e.type === 'prop' && e.cx === cx && e.cy === cy && this.propBlockMode(e) !== 'none')) return true;
      if (this.state.entities.some(e => e.type === 'ballvent' && e.cx === cx && e.cy === cy)) return !((forPlayer && this._morph) || this._petMove);
      if (this.state.entities.some(e => e.type === 'petdoor' && e.cx === cx && e.cy === cy)) return !this._petMove;
      if ((this.runSigns || []).some(sg => sg.cx === cx && sg.cy === cy)) return true;
    }
    return false;
  }
"""

NEW_ENT = r"""    return this.state.running ? this.bsEntSolid(cx, cy, forPlayer) : false;
  }
  bsEntSolid(cx, cy, forPlayer) {
    // Things placed on a cell that block (build 197: its own method, so water / NO MASK / FLY OVER
    // tiles still get checked instead of saying "passable" early).
      if (this.runDoors && this.runDoors.some(d => !d.opened && this.inFoot(d, cx, cy))) return true;
      if (this.runBoulders && this.runBoulders.some(b => !b.broken && this.inFoot(b, cx, cy))) return true;
      if (this.runPushBlocks && this.runPushBlocks.some(b => this.inFoot(b, cx, cy))) return true;
      if (this.runHookBlocks && this.runHookBlocks.some(b => b.cx === cx && b.cy === cy)) return true;
      if (this.runGates && this.runGates.some(g => !(this._gatesOpen || {})[g.ch || 0] && this.inFoot(g, cx, cy))) return true;
      if (this.runBombWalls && this.runBombWalls.some(b => !b.broken && this.inFoot(b, cx, cy))) return true;
      if (this.runBarricades && this.runBarricades.some(b => !b.broken && this.inFoot(b, cx, cy))) return true;
      if (this.runMissileDoors && this.runMissileDoors.some(b => !b.open && b.cx === cx && b.cy === cy)) return true;
      if (this.state.entities.some(e => e.type === 'prop' && e.cx === cx && e.cy === cy && this.propBlockMode(e) !== 'none')) return true;
      if (this.state.entities.some(e => e.type === 'ballvent' && e.cx === cx && e.cy === cy)) return !((forPlayer && this._morph) || this._petMove);
      if (this.state.entities.some(e => e.type === 'petdoor' && e.cx === cx && e.cy === cy)) return !this._petMove;
      if ((this.runSigns || []).some(sg => sg.cx === cx && sg.cy === cy)) return true;
    return false;
  }
"""

SELF_TEST = r"""      // Build 197: a bomb wall in water blocks a swimmer.
      {
        const keep = { mt: this.state.mapTiles, c: this.state.cols, rw: this.state.rows, run: this.state.running, bw: this.runBombWalls, gear: this.state.gear };
        let r = [];
        try {
          this.state.cols = 2; this.state.rows = 1; this.state.mapTiles = [2, 2]; this.state.running = true;
          this.state.gear = Object.assign({}, keep.gear, { fins: true });
          this.runBombWalls = [{ cx: 0, cy: 0, w: 1, h: 1, broken: false }];
          r = [this.solidAt(0, 0, true) === true, this.solidAt(1, 0, true) === false];
          this.runBombWalls[0].broken = true; r.push(this.solidAt(0, 0, true) === false);
        } finally { this.state.mapTiles = keep.mt; this.state.cols = keep.c; this.state.rows = keep.rw; this.state.running = keep.run; this.runBombWalls = keep.bw; this.state.gear = keep.gear; }
        ok('water: a bomb wall blocks a swimmer; open water and a blown wall do not', JSON.stringify(r) === '[true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.89', color: '#78a9ff', rows: [
          ['Fix: swimming through walls', 'Bomb walls, doors, gates, push blocks and other blocking things placed in water now block a swimmer. The same goes for things on NO MASK tiles and on FLY OVER tiles with the cape.']
        ] },
"""

PATCHES = [
    (OLD_ENT, NEW_ENT),
    ("    if (_ew) { if (_ew.fish && v !== 2) return true; if (v === 2 && (_ew.swim || _ew.wet)) return false; }",
     "    if (_ew) { if (_ew.fish && v !== 2) return true; if (v === 2 && (_ew.swim || _ew.wet)) return this.state.running ? this.bsEntSolid(cx, cy, false) : false; }"),
    ("    if (ov === 'none') return false;", "    if (ov === 'none') return this.state.running ? this.bsEntSolid(cx, cy, forPlayer) : false;"),
    ("((this.state.tileFly || [])[v])) return false;", "((this.state.tileFly || [])[v])) return this.bsEntSolid(cx, cy, forPlayer);"),
    ("    if (v === 2) { const cross = forPlayer && this.state.running && (((this.state.gear || {}).fins) || this.hasCape() || (this._petMove && (this._petSwim || this._petFly))); return !cross; }",
     "    if (v === 2) { const cross = forPlayer && this.state.running && (((this.state.gear || {}).fins) || this.hasCape() || (this._petMove && (this._petSwim || this._petFly))); return cross ? this.bsEntSolid(cx, cy, forPlayer) : true; }"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 197 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.88'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.88'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 196 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 197 bundle")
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
