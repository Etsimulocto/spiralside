"""Patch the spiralside.com BloomStudio bundle from build 201 to build 202: more layer EFFECTS, some that move.

  EFFECTS drawer (background, image layer, overlay) gains:
  * WAVE      - rippling heat / underwater distortion (SVG turbulence displacement, gently animated)
  * POSTER    - posterize to 2..8 colour levels per channel (SVG component transfer)
  * SCAN      - CRT scanlines over the layer (strength)
  * SPIN      - hue cycles all the way round every N seconds (animated)
  * PULSE     - the layer fades in and out every N seconds (animated)
  Layers without these effects are built exactly as before. Animations pause with the game.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build202_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.93", "2.10.94"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "201", "202"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Built before the plain return in bsMoveLayer: layers that use WAVE / POSTER / SCAN / SPIN / PULSE
# get an effects wrapper; every other layer falls through to the old, unchanged structure.
WRAP = r"""    {
      // Build 202: the moving / SVG effects need a wrapper box between the layer and the motion boxes.
      const fx = c.fx || {}, cl = (v, a, b) => Math.max(a, Math.min(b, Number(v) || 0));
      const wv = cl(fx.wave, 0, 30), po = Math.round(cl(fx.post, 0, 8)) >= 2 ? Math.round(cl(fx.post, 0, 8)) : 0;
      const scn = cl(fx.scan, 0, 1), spn = cl(fx.spin, 0, 60), pls = cl(fx.pulse, 0, 10);
      if (wv || po || scn || spn || pls) {
        const fid = 'bsfx-' + key, kids = [];
        if (wv) kids.push(h('feTurbulence', { key: 't', type: 'turbulence', baseFrequency: '0.008 0.03', numOctaves: 2, seed: 3, result: 't' },
            h('animate', { attributeName: 'baseFrequency', dur: '7s', values: '0.008 0.03;0.012 0.042;0.008 0.03', repeatCount: 'indefinite' })),
          h('feDisplacementMap', { key: 'd', in: 'SourceGraphic', in2: 't', scale: wv, xChannelSelector: 'R', yChannelSelector: 'G', result: 'w' }));
        if (po) { const tv = Array.from({ length: po }, (_, i) => (i / (po - 1)).toFixed(3)).join(' ');
          kids.push(h('feComponentTransfer', { key: 'p', in: wv ? 'w' : 'SourceGraphic' },
            h('feFuncR', { type: 'discrete', tableValues: tv }), h('feFuncG', { type: 'discrete', tableValues: tv }), h('feFuncB', { type: 'discrete', tableValues: tv }))); }
        const svgF = kids.length ? h('svg', { key: 'svg', width: 0, height: 0, 'aria-hidden': 'true', style: { position: 'absolute' } },
          h('filter', { id: fid, x: '-5%', y: '-5%', width: '110%', height: '110%', colorInterpolationFilters: 'sRGB' }, kids)) : null;
        const fullF = [svgF ? 'url(#' + fid + ')' : '', ff].filter(Boolean).join(' ');
        const anim = [];
        if (spn) anim.push('bsHS-' + key + ' ' + spn + 's linear infinite');
        if (pls) anim.push('bsPl ' + pls + 's ease-in-out infinite alternate');
        const css = '@keyframes bsMvX{from{transform:translateX(var(--m0))}to{transform:translateX(var(--m1))}}@keyframes bsMvY{from{transform:translateY(var(--n0))}to{transform:translateY(var(--n1))}}' +
          '@keyframes bsPl{from{opacity:1}to{opacity:.25}}' +
          (spn ? '@keyframes bsHS-' + key + '{from{filter:' + fullF + ' hue-rotate(0deg)}to{filter:' + fullF + ' hue-rotate(360deg)}}' : '');
        const wrapSt = { position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', filter: fullF || 'none' };
        if (anim.length) Object.assign(wrapSt, { animation: anim.join(', '), animationPlayState: run });
        return h('div', { key: 'fx-' + key, 'data-fx': key, style: Object.assign({ position: 'absolute', left: 0, top: 0, width: bw + 'px', height: bh + 'px', overflow: 'hidden', pointerEvents: 'none', zIndex: z }, extra || {}) },
          h('style', { key: 'st' }, css), svgF,
          h('div', { key: 'w', 'data-fxw': key, style: wrapSt }, h('div', { style: outer }, h('div', { style: inner }))),
          scn ? h('div', { key: 'sc', style: { position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', background: 'repeating-linear-gradient(to bottom, rgba(0,0,0,' + scn + ') 0px, rgba(0,0,0,' + scn + ') 1px, transparent 1px, transparent 3px)' } }) : null);
      }
    }
"""

SELF_TEST = r"""      // Build 202: wave / poster / scanlines / spin / pulse build the effects wrapper; plain layers do not.
      {
        const el = this.bsMoveLayer('t', 'data:image/png;base64,x', { fx: { wave: 8, post: 4, scan: 0.4, spin: 10, pulse: 2 } }, 100, 100, 1);
        const k = [].concat(el.props.children), w = k[2], plain = this.bsMoveLayer('t', 'data:image/png;base64,x', {}, 100, 100, 1);
        const r = [k[1] && k[1].type === 'svg', w && /^url\(#bsfx-t\)/.test(w.props.style.filter), w && /bsHS-t/.test(w.props.style.animation) && /bsPl/.test(w.props.style.animation),
          !!k[3], [].concat(plain.props.children).length === 2, this.bsFxOn({ spin: 5 }), this.bsFxOn({ wave: 3 })];
        ok('layer EFFECTS: wave, poster, scanlines, spin and pulse', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.94', color: '#d85cff', rows: [
          ['More effects', '\u2726 EFFECTS adds WAVE (heat haze / underwater ripple), POSTER (fewer colours), SCAN (CRT scanlines), and two that move: SPIN cycles the colours round, PULSE fades the layer in and out. One picture can now make lots of different backgrounds.']
        ] },
"""

PATCHES = [
    ("    return h('div', { key: 'fx-' + key, 'data-fx': key,", WRAP + "    return h('div', { key: 'fx-' + key, 'data-fx': key,"),
    ("fx.outline || fx.glow ||\n      Number(fx.hue)",
     "fx.outline || fx.glow ||\n      Number(fx.wave) > 0 || Number(fx.post) > 1 || Number(fx.scan) > 0 || Number(fx.spin) > 0 || Number(fx.pulse) > 0 ||\n      Number(fx.hue)"),
    ("        slider('fxs-' + id, 'COLOUR', num(fx.sat, 1), 0, 3, 0.05, pct, v => setFx({ sat: v })),\n",
     "        slider('fxs-' + id, 'COLOUR', num(fx.sat, 1), 0, 3, 0.05, pct, v => setFx({ sat: v })),\n"
     "        slider('fxwv-' + id, 'WAVE', num(fx.wave, 0), 0, 30, 1, v => v ? String(v) : 'off', v => setFx({ wave: v })),\n"
     "        slider('fxpo-' + id, 'POSTER', num(fx.post, 0), 0, 8, 1, v => v >= 2 ? v + ' lv' : 'off', v => setFx({ post: v })),\n"
     "        slider('fxsc-' + id, 'SCAN', num(fx.scan, 0), 0, 1, 0.05, v => v ? pct(v) : 'off', v => setFx({ scan: v })),\n"
     "        h('div', { key: 'fxmv-' + id, style: { fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c', margin: '6px 0 4px' } }, 'MOVING \\u00b7 seconds per loop, fewer = faster'),\n"
     "        slider('fxsp-' + id, 'SPIN', num(fx.spin, 0), 0, 30, 1, v => v ? v + 's' : 'off', v => setFx({ spin: v })),\n"
     "        slider('fxpl-' + id, 'PULSE', num(fx.pulse, 0), 0, 10, 0.5, v => v ? v + 's' : 'off', v => setFx({ pulse: v })),\n"),
    ("          ['Effects', 'BACKGROUND MOTION, IMAGE LAYER and OVERLAY each have \\u2726 EFFECTS: BLUR, PIXELATE, HUE, BRIGHT, CONTRAST, COLOUR, plus INVERT, GREY, SEPIA, OUTLINE and GLOW (pick the line colour and width). RESET EFFECTS undoes them.'],\n",
     "          ['Effects', 'BACKGROUND MOTION, IMAGE LAYER and OVERLAY each have \\u2726 EFFECTS: BLUR, PIXELATE, HUE, BRIGHT, CONTRAST, COLOUR, WAVE, POSTER, SCAN, plus INVERT, GREY, SEPIA, OUTLINE and GLOW (pick the line colour and width). RESET EFFECTS undoes them.'],\n"
     "          ['Moving effects', 'SPIN cycles every colour round and PULSE fades the layer in and out \\u2014 the number is seconds per loop (smaller = faster). WAVE ripples on its own. All of them pause with the game.'],\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 202 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.93'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.93'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 201 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 202 bundle")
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
