"""Patch the spiralside.com BloomStudio bundle from build 171 to build 172: the play tile layer is one canvas.

  The bug: in play the floor was hundreds of separate 32px boxes. At some browser zoom levels (and
  Windows display scales) their edges land between screen pixels and the GPU paints a 1px seam
  between tiles - it came and went with each zoom step. Snapping and a 1px overlap did not cover
  every graphics card.

  The fix: in play (not first-person), the whole tile layer is painted into ONE canvas and scaled
  with crisp (pixelated) scaling. One image has no edges between tiles, so no seam at any zoom.
  * Draws tile colours, tile art (with variants), tile sprites, ramps, static decor and the AUTO
    EDGES bevels exactly as before. Animated decor moves to its own overlay so it keeps animating.
  * Repaints only when the map, its art or its decor change (e.g. digging, breaking a tile).
  * Canvas is 2x resolution (keeps 64px tile art sharp); huge rooms drop to 1x to save memory.
  * The editor still uses the old per-cell grid (painting, grid lines).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build172_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.63", "2.10.64"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "171", "172"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Canvas tile layer helpers. Inserted before buildMapGrid.
CODE = r"""  // ---- One-canvas tile layer in play (build 172) ----
  _bsTcImg(url) {
    // Cached <img> per data URL; when one finishes loading, repaint.
    const C = (this._tcImgs = this._tcImgs || new Map());
    let im = C.get(url);
    if (!im) {
      im = new Image();
      im.onload = () => { this._tcSig = null; this._bsTcPaint(); };
      im.src = url; C.set(url, im);
      if (C.size > 800) C.delete(C.keys().next().value);
    }
    return im;
  }
  _bsTcPaint() {
    // Paint every cell of the play map into the canvas (skips when nothing changed).
    const cv = this._tcEl, L = this._tcList;
    if (!cv || !L) return;
    if (this._tcSigNext && this._tcSig === this._tcSigNext) return;
    this._tcSig = this._tcSigNext;
    const K = this._tcK || 1, cols = this._tcCols, rows = this._tcRows, T = this._tcT || [];
    if (cv.width !== cols * 32 * K) cv.width = cols * 32 * K;
    if (cv.height !== rows * 32 * K) cv.height = rows * 32 * K;
    const ctx = cv.getContext('2d');
    ctx.setTransform(K, 0, 0, K, 0, 0);
    ctx.imageSmoothingEnabled = false;
    ctx.clearRect(0, 0, cols * 32, rows * 32);
    const draw = (url, x, y) => { if (!url) return; const im = this._bsTcImg(url); if (im.complete && im.naturalWidth) ctx.drawImage(im, x, y, 32, 32); };
    const under = this._tcHasBg ? null : this.TILE_COLORS[0];
    for (let i = 0; i < L.length; i++) {
      const c = L[i];
      if (!c) continue;
      const x = (i % cols) * 32, y = ((i / cols) | 0) * 32;
      if (c.tri) {
        // Ramps: the empty half shows the void colour (or the room background), the filled half the tile colour.
        if (under) { ctx.fillStyle = under; ctx.fillRect(x, y, 32, 32); }
        ctx.fillStyle = c.col; ctx.beginPath();
        if (c.v === 7) { ctx.moveTo(x, y); ctx.lineTo(x + 32, y + 32); ctx.lineTo(x, y + 32); }
        else if (c.v === 8) { ctx.moveTo(x + 32, y); ctx.lineTo(x + 32, y + 32); ctx.lineTo(x, y + 32); }
        else if (c.v === 9) { ctx.moveTo(x, y); ctx.lineTo(x + 32, y); ctx.lineTo(x, y + 32); }
        else { ctx.moveTo(x, y); ctx.lineTo(x + 32, y); ctx.lineTo(x + 32, y + 32); }
        ctx.closePath(); ctx.fill();
      } else {
        if (!c.clear) { ctx.fillStyle = c.col; ctx.fillRect(x, y, 32, 32); }
        draw(c.url, x, y);
      }
      draw(c.decor, x, y);
      if (this._tcShade && c.v > 0 && !c.tri) {
        // AUTO EDGES bevels, same sizes and shades as the old per-cell shadows.
        const cx = i % cols, cy = (i / cols) | 0;
        const diff = (nx, ny) => (nx < 0 || ny < 0 || nx >= cols || ny >= rows) ? true : T[ny * cols + nx] !== c.v;
        if (diff(cx, cy - 1)) { ctx.fillStyle = 'rgba(255,255,255,0.16)'; ctx.fillRect(x, y, 32, 3); }
        if (diff(cx, cy + 1)) { ctx.fillStyle = 'rgba(0,0,0,0.32)'; ctx.fillRect(x, y + 29, 32, 3); }
        if (diff(cx - 1, cy)) { ctx.fillStyle = 'rgba(255,255,255,0.09)'; ctx.fillRect(x, y, 3, 32); }
        if (diff(cx + 1, cy)) { ctx.fillStyle = 'rgba(0,0,0,0.22)'; ctx.fillRect(x + 29, y, 3, 32); }
      }
    }
  }
  _bsTcElement(list, T, cols, rows, hasBg, shadeOn) {
    // The canvas element that replaces the per-cell grid in play.
    const K = (cols * rows * 1024 * 4 > 24e6) ? 1 : 2;
    this._tcList = list; this._tcT = T; this._tcCols = cols; this._tcRows = rows; this._tcK = K; this._tcHasBg = hasBg; this._tcShade = shadeOn;
    const tag = (u) => u ? (u.length + u.slice(-16)) : '';
    this._tcSigNext = K + ':' + cols + 'x' + rows + ':' + (hasBg ? 1 : 0) + (shadeOn ? 1 : 0) + ':' + list.map(c => c ? (c.v + c.col + tag(c.url) + '/' + tag(c.decor) + (c.clear ? 'c' : '')) : '').join('|');
    setTimeout(() => this._bsTcPaint(), 0);
    return React.createElement('canvas', {
      key: 'grid', 'data-tilecanvas': '1',
      ref: (el) => { if (el && el !== this._tcEl) { this._tcEl = el; this._tcSig = null; this._bsTcPaint(); } },
      style: { display: 'block', width: (cols * 32) + 'px', height: (rows * 32) + 'px', imageRendering: 'pixelated', borderRadius: '5px' }
    });
  }
  buildMapGrid() {"""

SELF_TEST = r"""      // Build 172: the play tile canvas paints colours, ramps and AUTO EDGES.
      {
        const keep = { el: this._tcEl, l: this._tcList, s: this._tcSig };
        let r = [];
        try {
          const cv = document.createElement('canvas');
          this._tcEl = cv; this._tcSig = null;
          this._bsTcElement([{ v: 3, col: '#ff0000', url: null, decor: null, tri: false, clear: false }, { v: 7, col: '#00ff00', url: null, decor: null, tri: true, clear: false }], [3, 7], 2, 1, true, false);
          this._bsTcPaint();
          const px = (x, y) => Array.from(cv.getContext('2d').getImageData(x * 2, y * 2, 1, 1).data);
          r.push(cv.width === 128 && cv.height === 64, px(5, 5).join() === '255,0,0,255', px(36, 29)[1] === 255, px(61, 3)[3] === 0);
        } finally { this._tcEl = keep.el; this._tcList = keep.l; this._tcSig = keep.s; }
        ok('tile canvas: 2x size, plain tile colour, ramp filled half, ramp empty half clear over a background', JSON.stringify(r) === '[true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.64', color: '#59e391', rows: [
          ['Fix: tile seams at some zooms', 'In play the floor is now painted as one image instead of hundreds of separate tiles, so no thin line can show between tiles at any browser zoom or display scale. Animated decor keeps animating on its own layer.']
        ] },
"""

PATCHES = [
    ("  buildMapGrid() {", CODE),
    # In play (not first-person): collect each cell for the canvas instead of building a DOM cell.
    ("    const cellPrev = this._cellPrev, cellEls = this._cellEls;\n    const cells = T.map((v, i) => {",
     "    const cellPrev = this._cellPrev, cellEls = this._cellEls;\n"
     "    const tcList = (running && !rayMode) ? new Array(T.length) : null;\n"
     "    const cells = T.map((v, i) => {"),
    ("      const cellCol = this.TILE_COLORS[v];\n      const gridOn =",
     "      if (tcList) {\n"
     "        // Animated decor keeps its own element (it animates by swapping images); everything else goes on the canvas.\n"
     "        if (decorAnimRef) this._sdArr.push({ i: i, di: this.decorBase(dv) - 1, rot: this.decorRotOf(dv), url: decorUrl, gx: {} });\n"
     "        tcList[i] = { v: v, col: this.TILE_COLORS[v], url: url, decor: decorAnimRef ? null : decorUrl, tri: this.isTri(v), clear: voidClear };\n"
     "        return null;\n"
     "      }\n"
     "      const cellCol = this.TILE_COLORS[v];\n      const gridOn ="),
    ("    const grid = React.createElement('div', { key: 'grid',",
     "    const grid = tcList ? this._bsTcElement(tcList, T, cols, rows, hasBg, shadeOn) : React.createElement('div', { key: 'grid',"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 172 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.63'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.63'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 171 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 172 bundle")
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
