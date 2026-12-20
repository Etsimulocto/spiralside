"""Patch the spiralside.com BloomStudio bundle from build 203 to build 204: slider resets + bigger text.

  * Every slider in BACKGROUND MOTION, IMAGE LAYER, OVERLAY, their EFFECTS drawers and the
    RANDOM background generator gets a small reset button: one click puts it back to its normal
    value (0 / still / off, or 100% for opacity, bright, contrast, colour, 1x for scale).
    It is dim when the slider is already at normal.
  * RANDOM generator: each row now shows its number, plus a RESET ALL next to REROLL PATTERN
    (keeps the pattern seed).
  * Font size: those three boxes were wrongly marked "no zoom", so Settings > font size skipped
    them. They now grow with it like the rest of the inspector, and labels no longer wrap.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build204_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.95", "2.10.96"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "203", "204"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Shared look of a small reset button (dim when already at default).
RST = "{ flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: (AT) ? '#3a3f5c' : '#f8d66d', cursor: (AT) ? 'default' : 'pointer', fontSize: '12px', lineHeight: 1, fontFamily: 'inherit' }"

NEW_RAND = r"""bgRandSliders: (() => { const cfg = this.bgRandCfg((s.rooms || [])[s.roomIndex]), D = this.BG_RAND_DEF;
        // label, key, min, max: each row resets to the generator's default.
        return [['HUE', 'h', 0, 360], ['VIVID', 's', 0, 100], ['LIGHT', 'l', 4, 60], ['GRAIN', 'grain', 0, 100], ['V-LINE', 'vlines', 0, 100],
          ['H-LINE', 'hlines', 0, 100], ['DOTS', 'dots', 0, 100], ['CHECKER', 'checker', 0, 100], ['WAVES', 'waves', 0, 100]].map(q => {
          const v = Number(cfg[q[1]]), at = v === D[q[1]];
          return { label: q[0], min: q[2], max: q[3], val: v, txt: String(v), onInput: (e) => this.setRoomBgRand(q[1], +e.target.value),
            onReset: () => { if (!at) this.setRoomBgRand(q[1], D[q[1]]); }, rStyle: """ + RST.replace('(AT)', 'at') + r""" };
        }); })("""

SELF_TEST = r"""      // Build 204: the room FX boxes follow the font-size setting and sliders have reset buttons.
      {
        const el = this.bsRoomFxUI(), rows = this.renderVals ? null : null;
        const r = [el && !(el.props && 'data-nozoom' in el.props), typeof this.bsBgRandResetAll === 'function'];
        ok('room FX panel: follows font size (no nozoom), RANDOM reset-all exists', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.96', color: '#d85cff', rows: [
          ['Slider resets', 'Every slider in BACKGROUND MOTION, IMAGE LAYER, OVERLAY, EFFECTS and the \u25c6 RANDOM generator has a \u21ba button \u2014 one click puts it back to normal. RANDOM rows show their numbers and get a RESET ALL.'],
          ['Bigger text', 'Those boxes now grow with Settings \u203a font size like the rest of the inspector.']
        ] },
"""

CODE = r"""  bsBgRandResetAll() {
    // RANDOM generator: every slider back to default, same pattern seed.
    this.setState(s => { const rooms = s.rooms.slice(), r = rooms[s.roomIndex] || {}, cfg = this.bgRandCfg(r);
      rooms[s.roomIndex] = Object.assign({}, r, { bg: 'random', bgRand: Object.assign({}, this.BG_RAND_DEF, { seed: cfg.seed }) }); return { rooms: rooms }; });
    clearTimeout(this._bgRndT); this._bgRndT = setTimeout(() => { this.saveState(); this.log('Random background \u2192 defaults', '#d85cff'); }, 300);
  }
  setRoomBgRand(k, v) {"""

PATCHES = [
    ("  setRoomBgRand(k, v) {", CODE),
    # A row marked data-secskip is never a section start (so slider rows get no arrow cluster).
    ("  _secIsStart(el, i) {\n    if (i === 0) return true;\n",
     "  _secIsStart(el, i) {\n    if (el.hasAttribute && el.hasAttribute('data-secskip')) return false;\n    if (i === 0) return true;\n"),
    ("h('div', { key: 'fxo-' + id, style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '5px' } }, lab('LINE'),",
     "h('div', { key: 'fxo-' + id, 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '5px' } }, lab('LINE'),"),
    ("bgRandSliders: (() => { const cfg = this.bgRandCfg((s.rooms || [])[s.roomIndex]); return [\n        { label: 'HUE', min: 0, max: 360, val: cfg.h, onInput: (e) => this.setRoomBgRand('h', +e.target.value) },\n        { label: 'VIVID', min: 0, max: 100, val: cfg.s, onInput: (e) => this.setRoomBgRand('s', +e.target.value) },\n        { label: 'LIGHT', min: 4, max: 60, val: cfg.l, onInput: (e) => this.setRoomBgRand('l', +e.target.value) },\n        { label: 'GRAIN', min: 0, max: 100, val: cfg.grain, onInput: (e) => this.setRoomBgRand('grain', +e.target.value) },\n        { label: 'V-LINE', min: 0, max: 100, val: cfg.vlines, onInput: (e) => this.setRoomBgRand('vlines', +e.target.value) },\n        { label: 'H-LINE', min: 0, max: 100, val: cfg.hlines, onInput: (e) => this.setRoomBgRand('hlines', +e.target.value) },\n        { label: 'DOTS', min: 0, max: 100, val: cfg.dots, onInput: (e) => this.setRoomBgRand('dots', +e.target.value) },\n        { label: 'CHECKER', min: 0, max: 100, val: cfg.checker, onInput: (e) => this.setRoomBgRand('checker', +e.target.value) },\n        { label: 'WAVES', min: 0, max: 100, val: cfg.waves, onInput: (e) => this.setRoomBgRand('waves', +e.target.value) }\n      ]; })(", NEW_RAND),
    ('                    <div style="display:flex;align-items:center;gap:8px">\n                      <span style="flex:0 0 40px;font-size:8px;letter-spacing:1px;color:#7a7f9c">{{ rs.label }}</span>\n                      <input type="range" min="{{ rs.min }}" max="{{ rs.max }}" value="{{ rs.val }}" sc-camel-on-change="{{ rs.onInput }}" style="flex:1;accent-color:#d85cff">\n                    </div>', '                    <div data-secskip="1" style="display:flex;align-items:center;gap:8px">\n                      <span style="flex:0 0 auto;min-width:54px;white-space:nowrap;font-size:8px;letter-spacing:1px;color:#7a7f9c">{{ rs.label }}</span>\n                      <input type="range" min="{{ rs.min }}" max="{{ rs.max }}" value="{{ rs.val }}" sc-camel-on-change="{{ rs.onInput }}" style="flex:1;min-width:0;accent-color:#d85cff">\n                      <span style="flex:0 0 auto;min-width:28px;font-size:9px;color:#e7e2f5;text-align:right">{{ rs.txt }}</span>\n                      <button onclick="{{ rs.onReset }}" title="Back to normal" style="{{ rs.rStyle }}">\u21ba</button>\n                    </div>'),
    ('<button onclick="{{ onBgReroll }}" style="width:100%;padding:7px;border:1px solid #d85cff;border-radius:3px;background:rgba(216,92,255,0.12);color:#d85cff;font-size:8px;letter-spacing:1px;cursor:pointer;font-family:inherit">\u27f3 REROLL PATTERN</button>', '<div style="display:flex;gap:6px"><button onclick="{{ onBgReroll }}" style="flex:2;padding:7px;border:1px solid #d85cff;border-radius:3px;background:rgba(216,92,255,0.12);color:#d85cff;font-size:8px;letter-spacing:1px;cursor:pointer;font-family:inherit">\u27f3 REROLL PATTERN</button><button onclick="{{ onBgRandResetAll }}" title="Every slider back to normal (keeps the pattern)" style="flex:1;padding:7px;border:1px solid #f8d66d;border-radius:3px;background:rgba(248,214,109,0.08);color:#f8d66d;font-size:8px;letter-spacing:1px;cursor:pointer;font-family:inherit">\u21ba RESET ALL</button></div>'),
    ("onBgReroll: ", "onBgRandResetAll: () => this.bsBgRandResetAll(),\n      onBgReroll: "),
    # Room FX panel: follow the font size, roomier labels, reset button on every slider.
    ("    return h('div', { 'data-nozoom': '0' }, bgBox, blBox, ovBox);", "    return h('div', null, bgBox, blBox, ovBox);"),
    ("    const lab = (t) => h('span', { style: { flex: '0 0 46px', fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c' } }, t);",
     "    const lab = (t) => h('span', { style: { flex: '0 0 auto', minWidth: '54px', whiteSpace: 'nowrap', fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c' } }, t);"),
    ("    const slider = (key, label, val, min, max, step, fmt, set) => h('div', { key: key, style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '5px' } }, lab(label),\n"
     "      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: e => set(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),\n"
     "      h('span', { style: { flex: '0 0 46px', fontSize: '9px', color: '#e7e2f5', textAlign: 'right' } }, fmt(val)));",
     "    const SL_DEF = { SCALE: 1, OPACITY: 1, BRIGHT: 1, CONTRAST: 1, COLOUR: 1 };\n"
     "    const slider = (key, label, val, min, max, step, fmt, set, def) => { const d = def != null ? def : (label in SL_DEF ? SL_DEF[label] : ((min <= 0 && max >= 0) ? 0 : min)), at = Number(val) === d;\n"
     "      return h('div', { key: key, 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '5px' } }, lab(label),\n"
     "      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: e => set(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),\n"
     "      h('span', { style: { flex: '0 0 auto', minWidth: '44px', whiteSpace: 'nowrap', fontSize: '9px', color: '#e7e2f5', textAlign: 'right' } }, fmt(val)),\n"
     "      h('button', { title: 'Back to normal', onClick: () => { if (!at) set(d); }, style: " + RST.replace('(AT)', 'at') + " }, '\\u21ba')); };"),
]

PATCHES.append(('<div style="display:flex;flex-direction:column;gap:7px;margin-bottom:6px;padding:9px;border:1px solid #5b2a7d',
                '<div data-secskip="1" style="display:flex;flex-direction:column;gap:7px;margin-bottom:6px;padding:9px;border:1px solid #5b2a7d'))

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 204 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.95'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.95'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 203 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 204 bundle")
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
