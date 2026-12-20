"""Patch the spiralside.com BloomStudio bundle from build 200 to build 201: layer EFFECTS + full IMAGE LAYER.

  * IMAGE LAYER gets everything the OVERLAY has: IMAGE... or a project SPRITE as its picture,
    X / Y speed, STRETCH / TILE + SCALE, OPACITY, BLEND modes, SHOWN / HIDDEN IN EDITOR, REMOVE.
  * New EFFECTS drawer on the room BACKGROUND (generated RANDOM, preset, colour or image), the
    IMAGE LAYER and the OVERLAY: BLUR, PIXELATE, HUE, BRIGHTNESS, CONTRAST, SATURATION, plus
    INVERT, GREY, SEPIA, OUTLINE (colour + width) and GLOW. RESET puts it back.
  * A background with effects is drawn as its own layer, so the effects never touch the tiles.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build201_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.92", "2.10.93"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "200", "201"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Layer EFFECTS for background / image layer / overlay (build 201) ----
  bsFxOn(fx) {
    // True when any effect is switched away from its normal value.
    if (!fx) return false;
    return !!(Number(fx.blur) > 0 || Number(fx.pix) > 1 || fx.inv || fx.gray || fx.sepia || fx.outline || fx.glow ||
      Number(fx.hue) || (fx.bri != null && Number(fx.bri) !== 1) || (fx.con != null && Number(fx.con) !== 1) || (fx.sat != null && Number(fx.sat) !== 1));
  }
  bsFxFilter(fx) {
    // The CSS filter chain for one layer's effects ('' when none).
    if (!fx) return '';
    const p = [], n = (v, d) => (v == null || v === '' || isNaN(Number(v))) ? d : Number(v);
    if (n(fx.blur, 0) > 0) p.push('blur(' + Math.min(20, n(fx.blur, 0)) + 'px)');
    if (fx.inv) p.push('invert(1)');
    if (fx.gray) p.push('grayscale(1)');
    if (fx.sepia) p.push('sepia(1)');
    if (n(fx.hue, 0)) p.push('hue-rotate(' + n(fx.hue, 0) + 'deg)');
    if (n(fx.bri, 1) !== 1) p.push('brightness(' + n(fx.bri, 1) + ')');
    if (n(fx.con, 1) !== 1) p.push('contrast(' + n(fx.con, 1) + ')');
    if (n(fx.sat, 1) !== 1) p.push('saturate(' + n(fx.sat, 1) + ')');
    const col = /^#[0-9a-fA-F]{3,8}$/.test(fx.ocol || '') ? fx.ocol : '#ffffff', w = Math.max(1, Math.min(6, n(fx.ow, 1)));
    if (fx.outline) p.push('drop-shadow(' + w + 'px 0 0 ' + col + ')', 'drop-shadow(-' + w + 'px 0 0 ' + col + ')', 'drop-shadow(0 ' + w + 'px 0 ' + col + ')', 'drop-shadow(0 -' + w + 'px 0 ' + col + ')');
    if (fx.glow) p.push('drop-shadow(0 0 ' + (w * 4) + 'px ' + col + ')');
    return p.join(' ');
  }
  bsPixURL(url, n) {
    // Pixelate: the picture shrunk by n (cached); drawn back at full size with hard pixels.
    this._bsPix = this._bsPix || new Map();
    const k = n + '|' + url, c = this._bsPix.get(k);
    if (c) return c.url || null;
    this._bsPix.set(k, {});
    const im = new Image();
    im.onload = () => {
      try {
        const cv = document.createElement('canvas');
        cv.width = Math.max(1, Math.round(im.naturalWidth / n)); cv.height = Math.max(1, Math.round(im.naturalHeight / n));
        cv.getContext('2d').drawImage(im, 0, 0, cv.width, cv.height);
        this._bsPix.set(k, { url: cv.toDataURL('image/png') });
        this.forceUpdate();
      } catch (e) { this._bsPix.set(k, { url: url }); }
    };
    im.src = url;
    return null;
  }
  bsBgAsLayer(r) {
    // The background gets its own layer when it moves OR has effects (so effects skip the tiles).
    return this.bsBgMoving(r) || !!(r && this.roomBgURL(r) && this.bsFxOn(r.bgFx));
  }
  bsBgLayerURL(r) {
    // IMAGE LAYER picture: an imported image or a project sprite.
    const L = r && r.bgLayer; if (!L) return null;
    if (L.src === 'sprite') return (L.sprite != null && this.spriteHasArt(L.sprite)) ? this.spriteDataURL(L.sprite) : null;
    return L.img || null;
  }
  bsImgSize(url) {"""

SELF_TEST = r"""      // Build 201: layer effects build a filter chain and lift the background onto its own layer.
      {
        const f = this.bsFxFilter({ inv: 1, blur: 2, outline: 1, ocol: '#ff0000', ow: 2, hue: 90 });
        const r = [/invert\(1\)/.test(f), /blur\(2px\)/.test(f), /drop-shadow\(2px 0 0 #ff0000\)/.test(f), /hue-rotate\(90deg\)/.test(f),
          this.bsFxFilter({ bri: 1, con: 1, sat: 1, pix: 1 }) === '', this.bsFxOn({ pix: 4 }), !this.bsFxOn({}),
          this.bsBgAsLayer({ bg: 'color', bgColor: '#223344', bgFx: { inv: 1 } }), !this.bsBgAsLayer({ bg: 'color', bgColor: '#223344' })];
        ok('layer EFFECTS: filter chain, pixelate flag, background lifted onto its own layer', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.93', color: '#d85cff', rows: [
          ['Layer effects', 'The room BACKGROUND (even \u25c6 RANDOM), the IMAGE LAYER and the OVERLAY each get an \u2726 EFFECTS drawer: BLUR, PIXELATE, HUE, BRIGHTNESS, CONTRAST, SATURATION, plus INVERT, GREY, SEPIA, OUTLINE and GLOW.'],
          ['Image layer = overlay tools', 'The IMAGE LAYER now has everything the OVERLAY has: an image or a SPRITE, X / Y speed, STRETCH / TILE, opacity, blend modes and SHOWN / HIDDEN IN EDITOR.']
        ] },
"""

PATCHES = [
    ("  bsImgSize(url) {", CODE),
    # bsMoveLayer: pixelate swaps in the shrunk picture; the effects filter goes on the layer box.
    ("    const inner = { width: '100%', height: '100%', backgroundImage: 'url(' + url + ')',",
     "    const pn = c.fx && Number(c.fx.pix) > 1 ? Math.min(32, Math.round(Number(c.fx.pix))) : 0;\n"
     "    const iu = pn ? (this.bsPixURL(url, pn) || url) : url, ff = this.bsFxFilter(c.fx);\n"
     "    const inner = { width: '100%', height: '100%', backgroundImage: 'url(' + iu + ')',"),
    ("style: Object.assign({ position: 'absolute', left: 0, top: 0, width: bw + 'px', height: bh + 'px', overflow: 'hidden', pointerEvents: 'none', zIndex: z }, extra || {}) },",
     "style: Object.assign({ position: 'absolute', left: 0, top: 0, width: bw + 'px', height: bh + 'px', overflow: 'hidden', pointerEvents: 'none', zIndex: z }, ff ? { filter: ff } : {}, extra || {}) },"),
    # Still backgrounds with effects leave the grid and become a layer.
    ("const bgSt = (hasBg && !this.bsBgMoving((this.state.rooms || [])[this.state.roomIndex])) ?",
     "const bgSt = (hasBg && !this.bsBgAsLayer((this.state.rooms || [])[this.state.roomIndex])) ?"),
    ("    const BL = this.bsBgLayerEl(bw, bh); if (BL) layers.unshift(BL);\n"
     "    if (this.bsBgMoving(r)) { const L = this.bsMoveLayer('bg', this.roomBgURL(r), r.bgMove, bw, bh, -1); if (L) layers.unshift(L); }\n",
     "    const BL = this.bsBgLayerEl(bw, bh, running); if (BL) layers.unshift(BL);\n"
     "    if (this.bsBgAsLayer(r)) { const L = this.bsMoveLayer('bg', this.roomBgURL(r), Object.assign({}, r.bgMove || {}, { fx: r.bgFx }), bw, bh, -1); if (L) layers.unshift(L); }\n"),
    # Image layer element: sprite source, blend, hide in editor.
    ("    const L = this.bsRoomNow().bgLayer;\n    if (!L || !L.img) return null;\n    return this.bsMoveLayer('bgl', L.img, L, bw, bh, -1, { opacity: Math.max(0, Math.min(1, L.opacity == null ? 1 : Number(L.opacity))) });",
     "    const rr = this.bsRoomNow(), L = rr.bgLayer, u = this.bsBgLayerURL(rr);\n    if (!u || (running === false && L.hideEd)) return null;\n    return this.bsMoveLayer('bgl', u, L, bw, bh, -1, { opacity: Math.max(0, Math.min(1, L.opacity == null ? 1 : Number(L.opacity))), mixBlendMode: L.blend || 'normal' });"),
    ("  bsBgLayerEl(bw, bh) {", "  bsBgLayerEl(bw, bh, running) {"),
    ("this.bsRoomFxSet('bgLayer', { img: url, opacity: old.opacity == null ? 1 : old.opacity });",
     "this.bsRoomFxSet('bgLayer', { src: 'upload', img: url, opacity: old.opacity == null ? 1 : old.opacity });"),
    ("!!(_rr.bgLayer && _rr.bgLayer.img);", "!!(_rr.bgLayer && (_rr.bgLayer.img || _rr.bgLayer.src === 'sprite'));"),
    # Panel: the EFFECTS drawer helper.
    ("    const bgSet = p => this.bsRoomFxSet('bgMove', p);\n",
     r"""    const fxRows = (id, fx, setFx, col) => {
      // A fold-out EFFECTS drawer; setFx(patch) merges, setFx(null) resets.
      fx = fx || {}; this._fxOpen = this._fxOpen || {};
      const open = !!this._fxOpen[id], on = this.bsFxOn(fx);
      const tg = () => { this._fxOpen[id] = !open; this.forceUpdate(); };
      const head = h('div', { key: 'fxh-' + id, style: { display: 'flex', marginBottom: '5px' } }, btn((open ? '\u25be' : '\u25b8') + ' \u2726 EFFECTS' + (on ? ' \u00b7 ON' : ''), on, tg, 'Blur, pixelate, invert, outline, colour\u2026', col));
      if (!open) return [head];
      const flip = (k, label, tip) => btn(label, !!fx[k], () => setFx({ [k]: !fx[k] }), tip, col);
      const pct = v => Math.round(v * 100) + '%', num = (v, d) => v == null ? d : Number(v);
      return [head,
        h('div', { key: 'fxt-' + id, style: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '3px', marginBottom: '5px' } },
          flip('inv', 'INVERT', 'Flip every colour'), flip('gray', 'GREY', 'Black and white'), flip('sepia', 'SEPIA', 'Old-photo brown'),
          flip('outline', 'OUTLINE', 'A line around the shapes (best on transparent PNGs and sprites)'), flip('glow', 'GLOW', 'A soft halo in the outline colour')),
        slider('fxb-' + id, 'BLUR', num(fx.blur, 0), 0, 12, 0.5, v => v ? v + 'px' : 'off', v => setFx({ blur: v })),
        slider('fxp-' + id, 'PIXELATE', num(fx.pix, 1), 1, 16, 1, v => v > 1 ? v + '\u00d7' : 'off', v => setFx({ pix: v })),
        slider('fxhu-' + id, 'HUE', num(fx.hue, 0), 0, 360, 5, v => v ? v + '\u00b0' : 'off', v => setFx({ hue: v })),
        slider('fxbr-' + id, 'BRIGHT', num(fx.bri, 1), 0, 2, 0.05, pct, v => setFx({ bri: v })),
        slider('fxc-' + id, 'CONTRAST', num(fx.con, 1), 0, 2, 0.05, pct, v => setFx({ con: v })),
        slider('fxs-' + id, 'COLOUR', num(fx.sat, 1), 0, 3, 0.05, pct, v => setFx({ sat: v })),
        (fx.outline || fx.glow) ? h('div', { key: 'fxo-' + id, style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '5px' } }, lab('LINE'),
          h('input', { type: 'color', value: /^#[0-9a-fA-F]{6}$/.test(fx.ocol || '') ? fx.ocol : '#ffffff', onChange: e => setFx({ ocol: e.target.value }), style: { width: '34px', height: '20px', padding: 0, border: '1px solid #2b3150', background: 'none', cursor: 'pointer' } }),
          h('input', { type: 'range', min: 1, max: 6, step: 1, value: num(fx.ow, 1), onChange: e => setFx({ ow: Number(e.target.value) }), title: 'Line width', style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
          h('span', { style: { flex: '0 0 30px', fontSize: '9px', color: '#e7e2f5', textAlign: 'right' } }, num(fx.ow, 1) + 'px')) : null,
        on ? h('div', { key: 'fxr-' + id, style: { display: 'flex', marginBottom: '5px' } }, btn('\u21ba RESET EFFECTS', false, () => setFx(null), 'All effects back to normal')) : null];
    };
    const subFx = (cfg, set) => p => set({ fx: p == null ? null : Object.assign({}, cfg.fx || {}, p) });
    const bgSet = p => this.bsRoomFxSet('bgMove', p);
"""),
    # Background box: effects.
    ("      this.bsBgMoving(r) ? h('div', { key: 'stop', style: { display: 'flex' } }, btn('\\u25a0 STOP / RESET', false, () => this.bsRoomFxSet('bgMove', null), 'Back to a still background')) : null]) : null;",
     "      this.bsBgMoving(r) ? h('div', { key: 'stop', style: { display: 'flex', marginBottom: '5px' } }, btn('\\u25a0 STOP / RESET', false, () => this.bsRoomFxSet('bgMove', null), 'Back to a still background')) : null,\n"
     "      ...fxRows('bg', r.bgFx, p => this.bsRoomFxSet('bgFx', p), '#ff75bd')]) : null;"),
    # Overlay box: effects after the blend modes.
    ("this.BS_FX_BLENDS.map(b => btn(b[1], (o.blend || 'normal') === b[0], () => ovSet({ blend: b[0] }), 'How the overlay mixes with the room', '#78a9ff'))),\n",
     "this.BS_FX_BLENDS.map(b => btn(b[1], (o.blend || 'normal') === b[0], () => ovSet({ blend: b[0] }), 'How the overlay mixes with the room', '#78a9ff'))),\n"
     "        ...fxRows('ov', o.fx, subFx(o, ovSet), '#78a9ff'),\n"),
]

PATCHES.append(("    const bl = r.bgLayer || {}, blSet = p => this.bsRoomFxSet('bgLayer', p);\n    const blBox = box('IMAGE LAYER', '#d85cff', 'A picture drawn OVER the room background (RANDOM, preset or colour) and under the tiles. Move it, tile it, fade it.', bl.img ? [\n      ...moveRows(bl, blSet),\n      slider('op', 'OPACITY', bl.opacity == null ? 1 : Number(bl.opacity), 0, 1, 0.05, v => Math.round(v * 100) + '%', v => blSet({ opacity: v })),\n      h('div', { key: 'ac', style: { display: 'flex', gap: '4px' } },\n        btn('\\u21bb REPLACE IMAGE', false, () => this.pickBgLayerImage(), 'Pick a different picture (keeps these settings)'),\n        btn('\\u2715 REMOVE', false, () => { if (window.confirm('Remove this room\\u2019s image layer? The background stays.')) this.bsRoomFxSet('bgLayer', null); }, 'Take the image layer off this room', '#ff6f91'))\n    ] : h('div', { key: 'none', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.6 } }, 'No image layer yet \\u2014 press IMAGE\\u2026 above to put a picture over this background.'));\n", r"""    const bl = r.bgLayer || {}, blSet = p => this.bsRoomFxSet('bgLayer', p), hasBl = !!this.bsBgLayerURL(r);
    const blBox = box('IMAGE LAYER', '#d85cff', 'A picture drawn OVER the room background (RANDOM, preset or colour) and under the tiles. Move it, tile it, fade it, add effects.', [
      h('div', { key: 'src', style: { display: 'flex', gap: '4px', marginBottom: '6px' } },
        btn('IMAGE\u2026', bl.src !== 'sprite' && !!bl.img, () => this.pickBgLayerImage(), 'Import a picture for this layer (keeps these settings)'),
        h('select', { value: bl.src === 'sprite' && bl.sprite != null ? String(bl.sprite) : '', onKeyDown: e => e.stopPropagation(),
          onChange: e => { if (e.target.value === '') return; blSet({ src: 'sprite', sprite: Number(e.target.value), mode: bl.mode || 'tile', scale: bl.scale || 2 }); },
          title: 'Use a project sprite (stars, clouds, bricks\u2026)', style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid ' + (bl.src === 'sprite' ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
          [h('option', { key: 'n', value: '' }, 'SPRITE\u2026')].concat(sprites.map(s => h('option', { key: s[0], value: String(s[0]) }, s[1]))))),
      hasBl ? [
        ...moveRows(bl, blSet),
        slider('op', 'OPACITY', bl.opacity == null ? 1 : Number(bl.opacity), 0, 1, 0.05, v => Math.round(v * 100) + '%', v => blSet({ opacity: v })),
        h('div', { key: 'blend', style: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '3px', marginBottom: '5px' } }, this.BS_FX_BLENDS.map(b => btn(b[1], (bl.blend || 'normal') === b[0], () => blSet({ blend: b[0] }), 'How the layer mixes with the background'))),
        ...fxRows('bgl', bl.fx, subFx(bl, blSet), '#d85cff'),
        h('div', { key: 'ac', style: { display: 'flex', gap: '4px' } },
          btn(bl.hideEd ? '\u25cc HIDDEN IN EDITOR' : '\u25c9 SHOWN IN EDITOR', !!bl.hideEd, () => blSet({ hideEd: !bl.hideEd }), 'Hide it while you paint (it always shows in play)', '#f8d66d'),
          btn('\u2715 REMOVE', false, () => { if (window.confirm('Remove this room\u2019s image layer? The background stays.')) this.bsRoomFxSet('bgLayer', null); }, 'Take the image layer off this room', '#ff6f91'))
      ] : h('div', { key: 'none', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.6 } }, 'No image layer yet \u2014 import an image or pick a sprite. It sits over the background and under the tiles.')]);
"""))

PATCHES.append(("          ['Image layer', 'IMAGE\\u2026 puts your picture OVER the background (the background stays). IMAGE LAYER: X and Y SPEED, STRETCH or TILE + SCALE, OPACITY, REPLACE, REMOVE.'],\n", "          ['Image layer', 'IMAGE\\u2026 puts your picture OVER the background (the background stays). IMAGE LAYER: an image or a SPRITE, X and Y SPEED, STRETCH or TILE + SCALE, OPACITY, BLEND, SHOWN / HIDDEN IN EDITOR, REMOVE.'],\n          ['Effects', 'BACKGROUND MOTION, IMAGE LAYER and OVERLAY each have \\u2726 EFFECTS: BLUR, PIXELATE, HUE, BRIGHT, CONTRAST, COLOUR, plus INVERT, GREY, SEPIA, OUTLINE and GLOW (pick the line colour and width). RESET EFFECTS undoes them.'],\n"))

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 201 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.92'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.92'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 200 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 201 bundle")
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
