"""Patch the spiralside.com BloomStudio bundle from build 244 to build 245: first-person wall faces.

  Tiles > FIRST-PERSON WALL FACE (for the tile being edited): any sprite - 16, 32 or 64 px - becomes
  what that tile looks like as a WALL in first-person rooms. Top-down / side-scroll keep the tile art.
  + DRAW A WALL FACE makes a 32 x 32 sprite (folder Walls) from the tile art and opens it in Sprite.
  Stored as state.tileWallFace = { tile: spriteId } (by id, so deleting other sprites can't break it).
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build245_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.22.0", "2.23.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "244", "245"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Build 245: first-person wall faces ----
  bsWallFaceIdx(v) {
    // Sprite index of tile v's first-person wall face (null = use the tile art).
    const id = (this.state.tileWallFace || {})[v];
    return id ? this.bsSprById(id) : null;
  }
  bsWallFaceSet(v, id) {
    this.setState(s => { const m = Object.assign({}, s.tileWallFace || {}); if (id) m[v] = id; else delete m[v]; return { tileWallFace: m }; });
    setTimeout(() => this.saveState(), 0);
    const i = id ? this.bsSprById(id) : null;
    this.log((this.TILE_NAMES[v] || 'Tile') + ' wall face \u2192 ' + (i != null ? ((this.state.sprites[i] || {}).name || 'sprite') : 'the tile art'), '#d85cff');
  }
  bsWallFaceNew(v) {
    // A 32 x 32 sprite seeded from the tile art (each art pixel doubled), assigned and opened in Sprite.
    if (this.state.sprites.length >= this.capFor('sprites')) { this.openUpgrade('sprites'); return; }
    const art = (this.state.tileArt || [])[v], src = Array.isArray(art) && art.length === 256 ? art : null;
    const px = new Array(1024).fill(0);
    if (src) for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) px[y * 32 + x] = src[(y >> 1) * 16 + (x >> 1)] || 0;
    const id = 'sp_wall_' + Date.now().toString(36);
    const sp = { id: id, name: (this.TILE_NAMES[v] || 'Tile') + ' wall', folder: 'Walls', pixels: px, frames: [px.slice()] };
    this.setState(s => ({ sprites: s.sprites.concat(sp), spriteIndex: s.sprites.length, tileWallFace: Object.assign({}, s.tileWallFace || {}, { [v]: id }) }), () => {
      this.saveState(); this.setTool('Sprite');
      this.log('New wall face \u201c' + sp.name + '\u201d \u2014 draw it here; first-person walls of that tile use it.', '#d85cff');
    });
  }
  bsWallFaceUI() {
    // Tiles inspector (normal tiles): pick or draw the first-person wall face.
    const s = this.state; if (s.tileEditKind === 'decor') return null;
    const h = React.createElement, v = s.tileEditIndex || 1, A = '#d85cff', cur = this.bsWallFaceIdx(v), sprs = s.sprites || [];
    const url = cur != null ? this.spriteDataURL(cur, 0) : (this.tileHasArt && this.tileHasArt(v) ? this.tileArtDataURL(v) : null);
    const opts = [h('option', { key: '_', value: '' }, 'Same as the tile art')];
    sprs.forEach((sp, i) => { if (sp && sp.pixels && sp.pixels.some(p => p > 0)) opts.push(h('option', { key: i, value: sp.id || ('#' + i) }, (sp.folder ? sp.folder + ' / ' : '') + (sp.name || 'sprite ' + (i + 1)))); });
    const val = cur != null ? (sprs[cur].id || '') : '';
    return h('div', { 'data-wall-face': '1', 'data-secskip': '1', style: { margin: '4px 0 14px', padding: '9px', border: '1px solid #3a2a50', borderRadius: '4px', background: 'rgba(216,92,255,0.05)' } },
      h('div', { 'data-secskip': '1', title: 'What this tile looks like as a WALL in first-person rooms. Any sprite works (16, 32 or 64 px). Top-down and side-scroll rooms keep the tile art.', style: { fontSize: '9px', letterSpacing: '1px', color: A, marginBottom: '7px', cursor: 'help' } },
        '\u25c8 FIRST-PERSON WALL FACE \u00b7 ' + String(this.TILE_NAMES[v] || 'tile').toUpperCase()),
      h('div', { 'data-secskip': '1', style: { display: 'flex', gap: '7px', alignItems: 'center' } },
        h('div', { style: { width: '34px', height: '34px', flex: '0 0 34px', border: '1px solid #2b3150', borderRadius: '3px', background: url ? 'url(' + url + ') center / 100% 100%' : (this.TILE_COLORS[v] || '#20243b'), imageRendering: 'pixelated' } }),
        h('select', { value: val, onChange: (e) => { const id = e.target.value; if (id && id.charAt(0) === '#') { const i = +id.slice(1); this.bsSprEnsureId(i); setTimeout(() => this.bsWallFaceSet(v, (this.state.sprites[i] || {}).id), 0); } else this.bsWallFaceSet(v, id || null); },
          style: { flex: 1, minWidth: 0, padding: '4px', background: '#20243b', color: '#e7e2f5', border: '1px solid #2b3150', borderRadius: '3px', fontSize: '9px', fontFamily: 'inherit' } }, opts)),
      h('button', { type: 'button', onClick: () => this.bsWallFaceNew(v), style: { width: '100%', marginTop: '7px', padding: '6px', border: '1px dashed ' + A, borderRadius: '3px', background: 'transparent', color: A, fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } },
        '+ DRAW A WALL FACE (32\u00d732, opens Sprite)'));
  }
"""

SELF_TEST = r"""      // Build 245: wall faces - no face = tile art; a face sprite replaces the wall texture.
      {
        const keep = { f: this.state.tileWallFace, s: this.state.sprites };
        let r = [];
        try {
          this.state.tileWallFace = {}; r.push(this.bsWallFaceIdx(3) === null);
          const px = new Array(256).fill(0); px[0] = 1;
          this.state.sprites = keep.s.concat([{ id: 'sp_wf_test', name: 'wf', pixels: px }]);
          this.state.tileWallFace = { 3: 'sp_wf_test' }; r.push(this.bsWallFaceIdx(3) === this.state.sprites.length - 1);
          const tex = this.rayTileTex(3); r.push(!!tex && tex.width === 16);
        } finally { this.state.tileWallFace = keep.f; this.state.sprites = keep.s; this._rttArr = []; this._rttWf = null; }
        ok('first-person wall faces', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.23.0', color: '#d85cff', rows: [
          ['Wall faces', 'Tiles \u203a FIRST-PERSON WALL FACE: give any tile its own wall art in first-person rooms \u2014 any sprite, 16, 32 or 64 px. + DRAW A WALL FACE starts one from the tile art. Top-down keeps the tile art.']
        ] },
"""

PATCHES = [
    ("  bsRaySpriteRec(si) {\n", CODE + "  bsRaySpriteRec(si) {\n"),
    ("    const art = arts[v];\n    if (Array.isArray(art) && art.some(p => p > 0)) px2 = art;\n",
     "    const art = arts[v], _wf = this.bsWallFaceIdx(v), _wsp = _wf != null ? sprs[_wf] : null;   // build 245: wall face first\n"
     "    if (_wsp && _wsp.pixels && _wsp.pixels.some(p => p > 0)) { px2 = _wsp.pixels; n = this.pxN(px2); }\n"
     "    else if (Array.isArray(art) && art.some(p => p > 0)) px2 = art;\n"),
    ("    if (this._rttArts !== arts || this._rttPcs !== pcs || this._rttSpr !== sprs || this._rttTsp !== tsp) { this._rttArts = arts; this._rttPcs = pcs; this._rttSpr = sprs; this._rttTsp = tsp; this._rttArr = []; }\n",
     "    if (this._rttArts !== arts || this._rttPcs !== pcs || this._rttSpr !== sprs || this._rttTsp !== tsp || this._rttWf !== this.state.tileWallFace) { this._rttArts = arts; this._rttPcs = pcs; this._rttSpr = sprs; this._rttTsp = tsp; this._rttWf = this.state.tileWallFace; this._rttArr = []; }\n"),
    ("    if (this._rwtDts !== dts || this._rwtPcs !== pcs || this._rwtArts !== arts || this._rwtSpr !== sprs || this._rwtTsp !== tsp) {\n      this._rwtDts = dts;",
     "    if (this._rwtDts !== dts || this._rwtPcs !== pcs || this._rwtArts !== arts || this._rwtSpr !== sprs || this._rwtTsp !== tsp || this._rwtWf !== this.state.tileWallFace) {\n      this._rwtWf = this.state.tileWallFace; this._rwtDts = dts;"),
    ("            {{ bsTileBaseRow }}\n", "            {{ bsTileBaseRow }}\n            {{ tileWallFaceEl }}\n"),
    ("      bsTileBaseRow: this.bsTileBaseRow(),\n", "      bsTileBaseRow: this.bsTileBaseRow(),\n      tileWallFaceEl: t === 'Tiles' ? this.bsWallFaceUI() : null,\n"),
    ("'gearTune','powerTune','bgFloors','fpsCfg',", "'gearTune','powerTune','bgFloors','fpsCfg','tileWallFace',"),
    ("      fpsCfg: this.state.fpsCfg || null,\n", "      fpsCfg: this.state.fpsCfg || null,\n      tileWallFace: this.state.tileWallFace || {},\n"),
    ("          if (d.fpsCfg && typeof d.fpsCfg === 'object') next.fpsCfg = d.fpsCfg;\n",
     "          if (d.fpsCfg && typeof d.fpsCfg === 'object') next.fpsCfg = d.fpsCfg;\n          if (d.tileWallFace && typeof d.tileWallFace === 'object') next.tileWallFace = d.tileWallFace;\n"),
    ("          ['Paint floor & ceiling',",
     "          ['Wall faces', 'Tiles \\u203a FIRST-PERSON WALL FACE: the art a tile shows as a wall in first-person rooms \\u2014 pick any sprite (16/32/64 px) or + DRAW A WALL FACE to start one from the tile art.'],\n          ['Paint floor & ceiling',"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 245 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.22.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.22.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 244 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 245 bundle")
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
