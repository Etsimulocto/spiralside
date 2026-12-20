"""Patch the spiralside.com BloomStudio bundle from build 199 to build 200: background IMAGE becomes a layer.

  Before: Map > BACKGROUND > IMAGE... replaced the room's background, so the RANDOM generated
  background (or a preset / colour) was lost.

  Now:
  * IMAGE... adds an IMAGE LAYER on top of whatever background the room has (RANDOM, a preset, a
    colour or none) - still under the tiles, showing through Void tiles like the background does.
  * New IMAGE LAYER box (under BACKGROUND MOTION): X SPEED, Y SPEED, STRETCH / TILE (+ SCALE),
    OPACITY, REPLACE IMAGE and REMOVE. Same moving-layer engine as background motion and overlays.
  * Rooms that already used an image AS their background keep it exactly as before.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build200_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.91", "2.10.92"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "199", "200"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Background IMAGE LAYER over the room background (build 200) ----
  pickBgLayerImage() {
    // Import a picture as this room's IMAGE LAYER (kept settings survive a replace).
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*';
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => {
        const img = new Image();
        img.onload = () => {
          const MAX = 1024;
          const sc = Math.min(1, MAX / Math.max(img.width, img.height));
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(img.width * sc));
          cv.height = Math.max(1, Math.round(img.height * sc));
          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
          let url = cv.toDataURL('image/png');
          if (url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }
          const old = this.bsRoomNow().bgLayer || {};
          this.bsRoomFxSet('bgLayer', { img: url, opacity: old.opacity == null ? 1 : old.opacity });
          this.log('Background \u2192 image layer added (' + cv.width + '\u00d7' + cv.height + ') over the room background', '#d85cff');
          this.bsSizeNote('Background image layer added');
        };
        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');
        img.src = rd.result;
      };
      rd.readAsDataURL(f);
    };
    inp.click();
  }
  bsBgLayerEl(bw, bh) {
    // The IMAGE LAYER itself: above the background, below the tiles.
    const L = this.bsRoomNow().bgLayer;
    if (!L || !L.img) return null;
    return this.bsMoveLayer('bgl', L.img, L, bw, bh, -1, { opacity: Math.max(0, Math.min(1, L.opacity == null ? 1 : Number(L.opacity))) });
  }
  pickBgImage() {"""

SELF_TEST = r"""      // Build 200: the IMAGE LAYER draws over the background with its own opacity.
      {
        const keep = this.state.rooms, ri = this.state.roomIndex;
        let r = [];
        try {
          const rooms = (keep || []).slice(); rooms[ri] = Object.assign({}, rooms[ri] || {}, { bg: 'random', bgLayer: { img: 'data:image/png;base64,iVBORw0KGgo=', opacity: 0.5, x: 10 } });
          this.state.rooms = rooms;
          const el = this.bsBgLayerEl(320, 200);
          r = [!!el, el && el.props.style.opacity === 0.5, el && el.props.style.zIndex === -1, (this.state.rooms[ri] || {}).bg === 'random'];
        } finally { this.state.rooms = keep; }
        ok('background IMAGE LAYER: drawn over a kept RANDOM background, with its opacity', JSON.stringify(r) === '[true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.92', color: '#d85cff', rows: [
          ['Background image layer', 'Map \u203a BACKGROUND \u203a IMAGE\u2026 now adds your picture as a layer OVER the background, so a \u25c6 RANDOM (or preset / colour) background stays. The IMAGE LAYER box gives it X and Y speed, STRETCH / TILE, scale and opacity.']
        ] },
"""

PATCHES = [
    ("  pickBgImage() {", CODE),
    # IMAGE... button: add / replace the layer instead of replacing the background.
    ("onBgImagePick: () => this.pickBgLayerImage(),".replace('pickBgLayerImage', 'pickBgImage'), "onBgImagePick: () => this.pickBgLayerImage(),"),
    ("bgImageBtnStyle: (() => { const sel = (((s.rooms || [])[s.roomIndex] || {}).bg) === 'image';",
     "bgImageBtnStyle: (() => { const _rr = ((s.rooms || [])[s.roomIndex] || {}); const sel = _rr.bg === 'image' || !!(_rr.bgLayer && _rr.bgLayer.img);"),
    # Draw it: right above the (moving or still) background, under everything else.
    ("    if (this.bsBgMoving(r)) { const L = this.bsMoveLayer('bg', this.roomBgURL(r), r.bgMove, bw, bh, -1); if (L) layers.unshift(L); }\n",
     "    const BL = this.bsBgLayerEl(bw, bh); if (BL) layers.unshift(BL);\n"
     "    if (this.bsBgMoving(r)) { const L = this.bsMoveLayer('bg', this.roomBgURL(r), r.bgMove, bw, bh, -1); if (L) layers.unshift(L); }\n"),
    # Panel: IMAGE LAYER box between BACKGROUND MOTION and OVERLAY.
    ("    return h('div', { 'data-nozoom': '0' }, bgBox, ovBox);\n",
     "    const bl = r.bgLayer || {}, blSet = p => this.bsRoomFxSet('bgLayer', p);\n"
     "    const blBox = box('IMAGE LAYER', '#d85cff', 'A picture drawn OVER the room background (RANDOM, preset or colour) and under the tiles. Move it, tile it, fade it.', bl.img ? [\n"
     "      ...moveRows(bl, blSet),\n"
     "      slider('op', 'OPACITY', bl.opacity == null ? 1 : Number(bl.opacity), 0, 1, 0.05, v => Math.round(v * 100) + '%', v => blSet({ opacity: v })),\n"
     "      h('div', { key: 'ac', style: { display: 'flex', gap: '4px' } },\n"
     "        btn('\\u21bb REPLACE IMAGE', false, () => this.pickBgLayerImage(), 'Pick a different picture (keeps these settings)'),\n"
     "        btn('\\u2715 REMOVE', false, () => { if (window.confirm('Remove this room\\u2019s image layer? The background stays.')) this.bsRoomFxSet('bgLayer', null); }, 'Take the image layer off this room', '#ff6f91'))\n"
     "    ] : h('div', { key: 'none', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.6 } }, 'No image layer yet \\u2014 press IMAGE\\u2026 above to put a picture over this background.'));\n"
     "    return h('div', { 'data-nozoom': '0' }, bgBox, blBox, ovBox);\n"),
    # Manual: background row.
    ("          ['Background', 'NONE, a scene preset, a flat COLOUR, your own IMAGE, or \\u25c6 RANDOM. BACKGROUND MOTION scrolls it on X and Y, STRETCH or TILE + SCALE \\u2014 rolling lava, drifting stars.'],\n",
     "          ['Background', 'NONE, a scene preset, a flat COLOUR, or \\u25c6 RANDOM. BACKGROUND MOTION scrolls it on X and Y, STRETCH or TILE + SCALE \\u2014 rolling lava, drifting stars.'],\n"
     "          ['Image layer', 'IMAGE\\u2026 puts your picture OVER the background (the background stays). IMAGE LAYER: X and Y SPEED, STRETCH or TILE + SCALE, OPACITY, REPLACE, REMOVE.'],\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 200 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.91'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.91'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 199 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 200 bundle")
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
