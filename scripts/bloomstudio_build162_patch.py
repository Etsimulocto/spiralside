"""Patch the spiralside.com BloomStudio bundle from build 161 to build 162: enemies and water.

  The bug: water (tile 2) was a solid wall to every enemy. An enemy placed IN water was boxed in on
  all four sides and froze; one knocked into water froze too.

  The fix:
  * New WATER setting per enemy (Tool 03 Actor > inspector, under DROPS):
      AUTO  - swims if you place it in water, walks if you place it on land (the default, so old
              land enemies behave exactly as before).
      SWIM  - goes in and out of water freely.
      FISH  - water only; never leaves it (only if it starts in water).
      LAND  - stays out of water.
  * Any enemy that ends up in water (knocked in, spawned in) can always move through it, so it
    never freezes; land enemies just walk back out.
  * Bosses use the AUTO rule.
  * Sidescroll: a swimming enemy moves up / down in water instead of falling; leaving the water
    it falls back in. Crawlers sink slowly in water.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build162_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.53", "2.10.54"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "161", "162"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Helpers: decide once whether a foe swims, then each frame whether it is wet. Inserted before updateEntities.
CODE = r"""  // ---- Enemies and water (build 162) ----
  ENEMY_WATER = [['auto', 'AUTO', 'Swims if you place it in water, walks if you place it on land.'],
    ['swim', 'SWIM', 'Goes in and out of water freely.'],
    ['fish', 'FISH', 'Water only \u2014 never leaves it. Place it in water.'],
    ['land', 'LAND', 'Stays out of water (walks back out if knocked in).']];
  _bsWaterAt(px, py) {
    // Is the centre of a 32px body at (px, py) on a water tile?
    const cx = Math.floor((px + 16) / 32), cy = Math.floor((py + 16) / 32), cols = this.state.cols;
    if (cx < 0 || cy < 0 || cx >= cols || cy >= this.state.rows) return false;
    return (this.state.mapTiles || [])[cy * cols + cx] === 2;
  }
  _bsEnWater(en) {
    // Called before each enemy moves. solidAt() reads this._enW to let swimmers through water.
    if (en._wMode === undefined) {
      let mode = 'auto';
      try { const bp = en.boss ? null : this.enemyById(en.enemyId); mode = (bp && bp.water) || 'auto'; } catch (e) { mode = 'auto'; }
      const startWet = this._bsWaterAt(en.hx != null ? en.hx : en.px, en.hy != null ? en.hy : en.py);
      en._wMode = mode;
      en.swim = mode === 'swim' || mode === 'fish' || (mode === 'auto' && startWet);
      en.fish = mode === 'fish' && startWet;   // a FISH placed on land would be stuck, so it acts like SWIM
    }
    en.wet = this._bsWaterAt(en.px, en.py);
    this._enW = en;
  }
  updateEntities(dt, t) {"""

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Build 162: enemies and water - swimmers pass water, fish stay in it, land foes escape it.
      {
        const keep = { t: this.state.mapTiles, c: this.state.cols, r: this.state.rows, w: this._enW };
        this.state.mapTiles = [1, 2, 1]; this.state.cols = 3; this.state.rows = 1;
        const mk = (mode, cx) => { const e = { px: cx * 32, py: 0, hx: cx * 32, hy: 0, _wMode: undefined }; this._bsEnWater(e); if (mode) { e._wMode = mode; e.swim = mode === 'swim' || mode === 'fish'; e.fish = mode === 'fish'; } this._enW = e; return e; };
        let r = [];
        try {
          mk(null, 0); r.push(this.solidAt(1, 0, false));          // auto on land: water blocks
          mk(null, 1); r.push(this.solidAt(1, 0, false), this.solidAt(0, 0, false)); // auto in water: swims, can leave
          mk('fish', 1); r.push(this.solidAt(1, 0, false), this.solidAt(0, 0, false)); // fish: water open, land shut
          mk('land', 1); r.push(this.solidAt(1, 0, false));         // land foe knocked in: can move out
          this._enW = null; r.push(this.solidAt(1, 0, false));     // nobody stepping: water is solid as before
        } finally { this.state.mapTiles = keep.t; this.state.cols = keep.c; this.state.rows = keep.r; this._enW = keep.w; }
        ok('enemies + water: auto-land blocked, auto-water swims + leaves, fish stays, land escapes, default solid',
          JSON.stringify(r) === '[true,false,false,false,true,false,true]', r);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.54', color: '#78a9ff', rows: [
          ['Enemies in water', 'Enemies no longer freeze in water. New WATER setting in Tool 03 Actor (under DROPS): AUTO swims if placed in water, SWIM goes in and out, FISH stays in water, LAND stays out. In sidescroll, swimmers move up and down in water instead of falling.']
        ] },
"""

# The WATER picker in the enemy inspector, placed after the DROPS buttons.
WATER_MARKUP = """                <div title="How this enemy handles water. AUTO swims if you place it in water. SWIM goes in and out. FISH never leaves water. LAND stays out." style="display:flex;align-items:baseline;gap:8px;margin:16px 0 9px;cursor:help"><span style="font-size:12px;letter-spacing:1px;color:#78a9ff">WATER</span><span style="font-size:8px;color:#5b6079;border:1px solid #2b3150;border-radius:50%;width:13px;height:13px;flex:0 0 13px;display:inline-flex;align-items:center;justify-content:center;line-height:1">?</span></div>
                <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:7px">
                  <sc-for list="{{ enemyWaterPicks }}" as="wp" hint-placeholder-count="4">
                    <button onclick="{{ wp.onClick }}" title="{{ wp.help }}" style="{{ wp.style }}">{{ wp.label }}</button>
                  </sc-for>
                </div>
                <div style="margin-top:6px;font-size:9px;color:#8f93af;line-height:1.4">{{ enemyWaterHelp }}</div>
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    # Each enemy: work out its water state before it moves; clear it after the loop.
    ("  updateEntities(dt, t) {\n    (this.runEnemies || []).forEach((en, idx) => {\n      if (en.dead) return;\n",
     "  updateEntities(dt, t) {\n    this._enW = null;\n    (this.runEnemies || []).forEach((en, idx) => {\n      if (en.dead) return;\n      this._bsEnWater(en);\n"),
    ("      this._enemyPost(en, idx, t);\n    });\n    (this.runCoins || []).forEach",
     "      this._enemyPost(en, idx, t);\n    });\n    this._enW = null;\n    (this.runCoins || []).forEach"),
    # Collision: water opens for swimmers and wet foes; fish treat every non-water tile as a wall.
    ("    const ov = (this.state.tileSolid || [])[v];\n    if (ov === 'none') return false;",
     "    // Enemies and water (build 162): only while an enemy is stepping (this._enW), never for the hero.\n"
     "    const _ew = !forPlayer && this._enW;\n"
     "    if (_ew) { if (_ew.fish && v !== 2) return true; if (v === 2 && (_ew.swim || _ew.wet)) return false; }\n"
     "    const ov = (this.state.tileSolid || [])[v];\n    if (ov === 'none') return false;"),
    # Sidescroll: a swimmer in water moves up / down and does not fall.
    ("    if (side && ax.mv !== 'fly' && ax.mv !== 'floatsine') dy = 0;",
     "    const swimNow = !!(en.swim && en.wet);\n"
     "    if (side && ax.mv !== 'fly' && ax.mv !== 'floatsine' && !swimNow) dy = 0;"),
    ("    const grav = side && (ax.mv === 'walk' || ax.mv === 'bounce' || ax.mv === 'jump');",
     "    const grav = side && !swimNow && (ax.mv === 'walk' || ax.mv === 'bounce' || ax.mv === 'jump');"),
    # Crawlers sink slowly in water instead of dropping like a stone.
    ("    en.vy = Math.min(MAXFALL, (en.vy || 0) + GRAV * dt);",
     "    en.vy = (en.swim && en.wet) ? Math.min(60, (en.vy || 0) + GRAV * 0.12 * dt) : Math.min(MAXFALL, (en.vy || 0) + GRAV * dt);"),
    # Inspector props for the WATER picker.
    ("      enemyColorSwatches: enemyColorSwatches,",
     "      enemyWaterPicks: isEnemyActor ? this.ENEMY_WATER.map(([id, label, help]) => { const sel = (curEnemy.water || 'auto') === id; return { label, help, onClick: () => this.setEnemyField('water', id), style: 'padding:7px 3px;border-radius:4px;border:1px solid ' + (sel ? '#78a9ff' : '#2b3150') + ';background:' + (sel ? 'rgba(120,169,255,0.14)' : '#181c30') + ';color:' + (sel ? '#78a9ff' : '#8f93af') + ';font-size:9px;cursor:pointer;font-family:inherit' }; }) : [],\n"
     "      enemyWaterHelp: isEnemyActor ? ((this.ENEMY_WATER.find(w => w[0] === (curEnemy.water || 'auto')) || this.ENEMY_WATER[0])[2]) : '',\n"
     "      enemyColorSwatches: enemyColorSwatches,"),
    # The WATER picker markup, between DROPS and COLOUR.
    ("                  </sc-for>\n                </div>\n                                <div title=\"body tint\"",
     "                  </sc-for>\n                </div>\n" + WATER_MARKUP + "                                <div title=\"body tint\""),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 162 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    # Helpers go in front of updateEntities (after the loop hook above, so its anchor stays unique).
    patch("  updateEntities(dt, t) {\n    this._enW = null;", CODE + "\n    this._enW = null;")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.53'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.53'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 161 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 162 bundle")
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
