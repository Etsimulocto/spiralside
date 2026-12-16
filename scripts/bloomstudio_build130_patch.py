"""Patch the spiralside.com BloomStudio bundle from build 129 to build 130: tile base colours.

Every preset tile (Grass, Water, Stone, Sand, Lava, Path) always painted its fixed colour under its art,
so a tile could never be recoloured or see-through.

  * Tiles tool -> TILE ART: under the tile buttons, the tile being edited gets a BASE COLOUR row:
      - a colour picker for the base colour under the art,
      - SEE-THROUGH: no base colour at all, so empty pixels show the room background (and an
        assigned sprite's transparent parts stay transparent),
      - RESET: back to the built-in colour.
  * Gameplay doesn't change: Water is still water and Lava still hurts, whatever they look like.
  * Saved with the project (tileBase). One table drives every place a tile is drawn (editor, play,
    first-person walls, minimap).
  * Two new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build130_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.21", "2.10.22"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "129", "130"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The built-in colours stay as BS_TILE_COLORS; TILE_COLORS becomes a getter that applies overrides.
OLD_TABLE = "  TILE_COLORS = ['#0e1120','#59e391','#78a9ff','#6b6f8a','#f8d66d','#ff6f91','#d85cff','#8d92b0','#8d92b0','#8d92b0','#8d92b0'];"
NEW_TABLE = r"""  BS_TILE_COLORS = ['#0e1120','#59e391','#78a9ff','#6b6f8a','#f8d66d','#ff6f91','#d85cff','#8d92b0','#8d92b0','#8d92b0','#8d92b0'];
  get TILE_COLORS() {
    // Built-in tile colours with the project's overrides: a '#hex' colour, or 'none' = see-through.
    // Cached on the override array's identity, so drawing loops stay as cheap as the old constant.
    const o = (this.state && this.state.tileBase) || null;
    if (this._bsTcSrc === o && this._bsTc) return this._bsTc;
    this._bsTcSrc = o;
    this._bsTc = this.BS_TILE_COLORS.map((c, i) => (o && o[i] === 'none') ? 'transparent' : ((o && typeof o[i] === 'string' && /^#[0-9a-f]{6}$/i.test(o[i])) ? o[i] : c));
    return this._bsTc;
  }"""

# Component methods: the BASE COLOUR row and its setter.
BASE_METHODS = r"""
  // ---- Tile base colours (build 130) ----
  bsSetTileBase(v, c) {
    // c = '#hex', 'none' (see-through) or null (built-in colour).
    this.setState(s => { const tb = (s.tileBase || []).slice(); while (tb.length <= v) tb.push(null); tb[v] = c == null ? null : c; return { tileBase: tb }; });
    // First-person wall textures are cached per tile; make them redraw with the new base.
    this._rttArts = null; this._rwtDts = null; this._tileUrlCache = {};
    setTimeout(() => this.saveState(), 0);
    const now = performance.now();
    if (now > (this._bsTbLog || 0)) {
      this._bsTbLog = now + 600;
      this.log(this.TILE_NAMES[v] + ' base \u2192 ' + (c === 'none' ? 'see-through' : c == null ? 'built-in colour' : c.toUpperCase()), '#78a9ff');
    }
  }
  bsTileBaseRow() {
    // BASE COLOUR row for the tile being edited (Tiles tool, standard tiles only).
    const s = this.state;
    if (s.activeTool !== 'Tiles' || s.tileEditKind === 'decor') return null;
    const v = s.tileEditIndex || 1, o = (s.tileBase || [])[v], def = this.BS_TILE_COLORS[v];
    const h = React.createElement, see = o === 'none';
    const btn = (label, onClick, title, hot) => h('button', { onClick, title, style: { flex: 1, padding: '6px 4px', border: '1px solid ' + (hot ? '#78a9ff' : '#2b3150'), borderRadius: '3px', background: hot ? 'rgba(120,169,255,0.16)' : '#20243b', color: hot ? '#f7f3ff' : '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const chip = see
      ? { background: 'repeating-conic-gradient(#2b3150 0 25%, #0e1120 0 50%) 0 0/8px 8px' }
      : { background: (typeof o === 'string' ? o : def) };
    return h('div', { style: { border: '1px solid #2b3150', borderRadius: '4px', padding: '8px', margin: '2px 0 12px' } },
      h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: '#8f93af', marginBottom: '6px' } }, this.TILE_NAMES[v].toUpperCase() + ' \u00b7 BASE COLOUR'),
      h('div', { style: { display: 'flex', gap: '6px', alignItems: 'stretch' } },
        h('label', { title: 'Pick the colour under this tile\u2019s art', style: Object.assign({ position: 'relative', flex: '0 0 34px', minHeight: '28px', borderRadius: '3px', border: '1px solid #2b3150', cursor: 'pointer', overflow: 'hidden' }, chip) },
          h('input', { type: 'color', value: (typeof o === 'string' && o !== 'none') ? o : def, onChange: e => this.bsSetTileBase(v, e.target.value), style: { position: 'absolute', inset: 0, width: '100%', height: '100%', opacity: 0, cursor: 'pointer' } })),
        btn((see ? '\u2713 ' : '') + 'SEE-THROUGH', () => this.bsSetTileBase(v, see ? null : 'none'), 'No base colour: empty pixels show the room background', see),
        o != null ? btn('RESET', () => this.bsSetTileBase(v, null), 'Back to the built-in ' + this.TILE_NAMES[v] + ' colour') : null),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginTop: '6px' } },
        see ? 'No base colour: empty pixels show the room background. ' + this.TILE_NAMES[v] + ' still plays the same.'
            : 'Empty art pixels show this colour. SEE-THROUGH removes it; the tile still plays the same.'));
  }
"""

# Two checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Tile base colours (2.10.22): overrides apply, see-through is transparent, the cache follows changes.
      {
        const keep = this.state.tileBase;
        this.state.tileBase = [null, null, '#123456', null, null, 'none'];
        ok('tiles: a base colour override replaces the built-in colour', this.TILE_COLORS[2] === '#123456' && this.TILE_COLORS[1] === this.BS_TILE_COLORS[1], this.TILE_COLORS.slice(0, 6));
        ok('tiles: see-through draws no base colour', this.TILE_COLORS[5] === 'transparent', this.TILE_COLORS[5]);
        this.state.tileBase = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.22', color: '#78a9ff', rows: [
          ['Tile base colours', 'Tiles tool \u2192 TILE ART: every preset tile has a BASE COLOUR. Pick any colour, or SEE-THROUGH to drop it so the room background shows through your art. RESET brings the built-in colour back.'],
          ['Looks only', 'Water stays water and Lava still hurts \u2014 only how they look changes.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 130 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- Colour table becomes override-aware. ---
    patch(OLD_TABLE, NEW_TABLE)
    # --- New methods. ---
    patch("  setTileEdit(v) {", BASE_METHODS + "  setTileEdit(v) {")

    # --- BASE COLOUR row right under the TILE ART buttons. ---
    patch('              <sc-for list="{{ tileEditSwatches }}" as="tw" hint-placeholder-count="6">\n'
          '                <button onclick="{{ tw.onClick }}" style="{{ tw.style }}">{{ tw.label }}</button>\n'
          '              </sc-for>\n'
          '            </div>\n',
          '              <sc-for list="{{ tileEditSwatches }}" as="tw" hint-placeholder-count="6">\n'
          '                <button onclick="{{ tw.onClick }}" style="{{ tw.style }}">{{ tw.label }}</button>\n'
          '              </sc-for>\n'
          '            </div>\n'
          '            {{ bsTileBaseRow }}\n')
    patch("      tileEditSwatches: [1, 2, 3, 4, 5, 6].map(v => {",
          "      bsTileBaseRow: this.bsTileBaseRow(),\n      tileEditSwatches: [1, 2, 3, 4, 5, 6].map(v => {")

    # --- Saving: tileBase is a project key, exported and imported. ---
    patch("'heroPoses','petPoses','bsRecipes',", "'heroPoses','petPoses','bsRecipes','tileBase',")
    patch("      bsRecipes: this.state.bsRecipes || null,", "      bsRecipes: this.state.bsRecipes || null,\n      tileBase: this.state.tileBase || null,")
    patch("            if (d.bsRecipes && typeof d.bsRecipes === 'object') next.bsRecipes = d.bsRecipes;",
          "            if (d.bsRecipes && typeof d.bsRecipes === 'object') next.bsRecipes = d.bsRecipes;\n"
          "            if (Array.isArray(d.tileBase)) next.tileBase = d.tileBase.slice(0, 11);")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.21'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.21'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 129 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 130 bundle")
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
