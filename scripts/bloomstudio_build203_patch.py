"""Patch the spiralside.com BloomStudio bundle from build 202 to build 203: ROTATE for every moving layer.

  * BACKGROUND MOTION, IMAGE LAYER and OVERLAY gain ROTATE (degrees per second; plus = clockwise,
    minus = anticlockwise) and ANGLE (a fixed tilt, 0-355). Rotation works with scrolling too.
  * In TILE mode the tiled sheet is made big enough (the room diagonal) that the corners never
    show while it spins; in STRETCH mode the one picture spins as it is (great for a sun or a wheel).
  * A rotating background is drawn as its own layer, like a scrolling one. Pauses with the game.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build203_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.94", "2.10.95"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "202", "203"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- ROTATE for moving layers (build 203) ----
  bsRotInfo(c, bw, bh) {
    // Rotation speed (deg/s), fixed angle and the box size: the room, or its diagonal when tiled.
    const rv = Math.max(-720, Math.min(720, Number(c && c.rot) || 0)), ra = ((Number(c && c.ang) || 0) % 360 + 360) % 360;
    const on = !!(rv || ra), D = (on && c.mode === 'tile') ? Math.ceil(Math.sqrt(bw * bw + bh * bh)) + 2 : 0;
    return { rv: rv, ra: ra, on: on, w: D || bw, h: D || bh };
  }
  bsRotWrap(key, c, el, bw, bh, run) {
    // Put the motion boxes inside a box that turns around its centre (or holds a fixed tilt).
    const R = this.bsRotInfo(c, bw, bh); if (!R.on) return el;
    const h = React.createElement;
    const st = { position: 'absolute', left: Math.round((bw - R.w) / 2) + 'px', top: Math.round((bh - R.h) / 2) + 'px', width: R.w + 'px', height: R.h + 'px', transformOrigin: '50% 50%' };
    let css = null;
    if (R.rv) {
      const nm = 'bsRot-' + key, to = R.ra + (R.rv > 0 ? 360 : -360);
      css = '@keyframes ' + nm + '{from{transform:rotate(' + R.ra + 'deg)}to{transform:rotate(' + to + 'deg)}}';
      Object.assign(st, { animation: nm + ' ' + (360 / Math.abs(R.rv)).toFixed(3) + 's linear infinite', animationPlayState: run, willChange: 'transform' });
    } else st.transform = 'rotate(' + R.ra + 'deg)';
    return h('div', { 'data-rot': key, style: st }, css ? h('style', null, css) : null, el);
  }
  bsImgSize(url) {"""

SELF_TEST = r"""      // Build 203: ROTATE spins a layer (speed + direction) or holds a fixed ANGLE.
      {
        const spin = this.bsMoveLayer('r', 'data:image/png;base64,x', { rot: -30 }, 100, 80, 1), tilt = this.bsMoveLayer('r', 'data:image/png;base64,x', { ang: 45 }, 100, 80, 1);
        const ks = [].concat(spin.props.children)[1], kt = [].concat(tilt.props.children)[1], plain = [].concat(this.bsMoveLayer('r', 'data:image/png;base64,x', {}, 100, 80, 1).props.children)[1];
        const r = [ks && /^bsRot-r 12\.000s/.test(ks.props.style.animation), kt && kt.props.style.transform === 'rotate(45deg)', plain && !plain.props['data-rot'],
          this.bsBgMoving({ bgMove: { rot: 10 } }), this.bsRotInfo({ rot: 5, mode: 'tile' }, 300, 400).w === 502];
        ok('layer ROTATE: spin speed + direction, fixed angle, tiled sheet covers the corners', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.95', color: '#d85cff', rows: [
          ['Rotate layers', 'BACKGROUND MOTION, IMAGE LAYER and OVERLAY get ROTATE (speed; plus spins clockwise, minus anticlockwise) and ANGLE (a fixed tilt). Use TILE for a spinning pattern that fills the room, STRETCH for one spinning picture \u2014 a sun, a wheel, a portal.']
        ] },
"""

PATCHES = [
    ("  bsImgSize(url) {", CODE),
    ("    const sx = Math.max(-400", "    const RI = this.bsRotInfo(c, bw, bh), rw = RI.w, rh = RI.h;\n    const sx = Math.max(-400"),
    ("width: (bw + (sx ? tw : 0)) + 'px', height: (bh + (sy ? th : 0)) + 'px'", "width: (rw + (sx ? tw : 0)) + 'px', height: (rh + (sy ? th : 0)) + 'px'"),
    ("return !!(m && (Number(m.x) || Number(m.y) || m.mode === 'tile'));", "return !!(m && (Number(m.x) || Number(m.y) || m.mode === 'tile' || Number(m.rot) || Number(m.ang)));"),
    ("v => set({ scale: v })) : null];",
     "v => set({ scale: v })) : null,\n"
     "      slider('rot', 'ROTATE', Number(cfg.rot) || 0, -180, 180, 5, v => v === 0 ? 'still' : (v > 0 ? '\\u21bb ' : '\\u21ba ') + Math.abs(v) + '\\u00b0/s', v => set({ rot: v })),\n"
     "      slider('ang', 'ANGLE', Number(cfg.ang) || 0, 0, 355, 5, v => v + '\\u00b0', v => set({ ang: v }))];"),
    ("          ['Moving effects', ",
     "          ['Rotate', 'ROTATE spins a layer \\u2014 plus is clockwise, minus anticlockwise, in degrees per second. ANGLE tilts it. TILE fills the whole room while it spins; STRETCH spins one picture (corners show what is underneath).'],\n"
     "          ['Moving effects', "),
]

# Both layer builders (plain and effects-wrapped) put the motion boxes through the rotator.
MULTI = [("h('div', { style: outer }, h('div', { style: inner }))",
          "this.bsRotWrap(key, c, h('div', { style: outer }, h('div', { style: inner })), bw, bh, run)", 2)]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 203 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.94'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.94'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 202 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 203 bundle")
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
