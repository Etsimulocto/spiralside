"""Patch the spiralside.com BloomStudio bundle from build 148 to build 149: the Logic viewport gets
SIZE and LOOK, like the Actor viewport (build 146/147), built as a reusable viewport-look kit.

  * Logic header bar: SIZE  AUTO / - / slider / +   and   LOOK.
      AUTO (default) grows the rule editor with the viewport; - / + / slider set 50% - 300%.
  * LOOK: background, border, field colour (the boxes and drop-downs), field text, and a font
    for the whole Logic editor - each with a revert; RESET LOOK. The coloured section labels
    (WHEN / THEN / ...) keep their colours.
  * Saved with the project (vpLook.logic). The kit (bsVp*) takes any viewport key, so more
    viewports can get the same controls quickly.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build149_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.40", "2.10.41"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "148", "149"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The Logic viewport's outer box (opening tag) and its header's tab group.
OUTER_OPEN = ('<sc-if value="{{ showLogic }}" hint-placeholder-val="{{ true }}">\n'
              '          <div style="width:calc(100% + 52px);height:calc(100% + 52px);margin:-26px;display:flex;flex-direction:column;background:#0b0e1a;border:none;border-top:1px solid #5b2a7d">\n'
              '            <div style="display:flex;align-items:center;gap:10px;padding:10px 14px;background:#151a30;border-bottom:1px solid #5b2a7d">')
OUTER_NEW = ('<sc-if value="{{ showLogic }}" hint-placeholder-val="{{ true }}">\n'
             '          <div ref="{{ logicVpRef }}" style="{{ logicVpOuter }}">\n'
             '            <div style="display:flex;align-items:center;gap:10px;padding:10px 14px;background:#151a30;border-bottom:1px solid #5b2a7d">')
TABS = ('              <div style="margin-left:auto;flex:0 0 auto;display:flex;border:1px solid #2b3150;border-radius:4px;overflow:hidden">\n'
        '                <button onclick="{{ setViewVisual }}"')
TABS_NEW = ('              <div style="margin-left:auto;flex:0 0 auto;display:flex;align-items:center">{{ logicVpBar }}</div>\n'
            '              <div style="flex:0 0 auto;display:flex;border:1px solid #2b3150;border-radius:4px;overflow:hidden">\n'
            '                <button onclick="{{ setViewVisual }}"')

PATCHES = [
    ("      showLogic: mode === 'logic',",
     "      showLogic: mode === 'logic',\n"
     "      logicVpRef: this.bsMenuMeasure('_bsVp_logic'),\n"
     "      logicVpOuter: 'width:calc(100% + 52px);height:calc(100% + 52px);margin:-26px;display:flex;flex-direction:column;background:' + this.bsVpLook('logic').bg + ';border:none;border-top:1px solid ' + this.bsVpLook('logic').border,\n"
     "      logicVpBar: mode === 'logic' ? this.bsMenuSafe('logic look', () => this.bsVpBar('logic')) : null,\n"
     "      logicVpLookRow: mode === 'logic' ? this.bsMenuSafe('logic look', () => this.bsVpLookRow('logic')) : null,\n"
     "      logicVpStyle: this.bsVpStyle('logic'),"),
    ("'gameCards','cardLook','actorPvLook','persistRules',", "'gameCards','cardLook','actorPvLook','persistRules','vpLook',"),
    ("      persistRules: this.state.persistRules || null,", "      persistRules: this.state.persistRules || null,\n      vpLook: this.state.vpLook || null,"),
    ("          if (d.persistRules && typeof d.persistRules === 'object') next.persistRules = d.persistRules;",
     "          if (d.persistRules && typeof d.persistRules === 'object') next.persistRules = d.persistRules;\n"
     "          if (d.vpLook && typeof d.vpLook === 'object') next.vpLook = d.vpLook;"),
]

HELPERS = r"""  // ---- Viewport look kit (build 149): SIZE + LOOK for any viewport key ----
  BS_VP_DEFAULT = { zoom: 'auto', bg: '#0b0e1a', border: '#5b2a7d', panel: '', text: '', font: '' };
  BS_VP_DESIGN_W = { logic: 1100 };  // width each viewport was designed at (AUTO grows past it)
  bsVpLook(k) { return Object.assign({}, this.BS_VP_DEFAULT, ((this.state && this.state.vpLook) || {})[k] || {}); }
  bsVpOwn(k) { return ((this.state && this.state.vpLook) || {})[k] || {}; }
  bsVpSet(k, prop, v) {
    this.setState(s => {
      const all = Object.assign({}, s.vpLook || {}), c = Object.assign({}, all[k] || {});
      if (v == null) delete c[prop]; else c[prop] = v;
      all[k] = c; return { vpLook: all };
    });
    setTimeout(() => this.saveState(), 0);
  }
  bsVpZoom(k) {
    // AUTO: grow with the viewport past its design width (never shrink below 100%); else the set size.
    const L = this.bsVpLook(k);
    if (L.zoom !== 'auto') return Math.max(0.5, Math.min(3, Number(L.zoom) || 1));
    const m = this['_bsVp_' + k], w = (m && m.w) || 1100;
    return Math.max(1, Math.min(1.8, w / (this.BS_VP_DESIGN_W[k] || 1100)));
  }
  bsVpStyle(k) {
    // The scaled content box.
    return 'flex:1 1 auto;min-height:0;display:flex;flex-direction:column;overflow:hidden;zoom:' + this.bsVpZoom(k).toFixed(3);
  }
  bsVpCss(k) {
    // Scoped rules: font for everything inside; field colour / text for inputs and drop-downs.
    const own = this.bsVpOwn(k), sel = '.bs-vp-' + k;
    let css = '';
    if (own.font) css += sel + ',' + sel + ' *{font-family:' + own.font + ' !important}';
    if (own.panel) css += sel + ' input,' + sel + ' select,' + sel + ' textarea{background:' + own.panel + ' !important}';
    if (own.text) css += sel + ' input,' + sel + ' select,' + sel + ' textarea,' + sel + ' option{color:' + own.text + ' !important}';
    return css;
  }
  bsVpBar(k) {
    // Compact SIZE controls + LOOK toggle for a viewport header (and the scoped stylesheet).
    const h = React.createElement, L = this.bsVpLook(k), z = this.bsVpZoom(k), auto = L.zoom === 'auto', open = this.state.bsVpOpen === k;
    const b = (label, fn, on, tip) => h('button', { key: label, onClick: fn, title: tip || '',
      style: { padding: '3px 8px', border: '1px solid ' + (on ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.16)' : '#20243b', color: on ? '#f7f3ff' : '#b6b0ca', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const step = d => this.bsVpSet(k, 'zoom', Math.max(0.5, Math.min(3, Math.round((z + d) * 10) / 10)));
    return h('div', { 'data-nozoom': '1', style: { display: 'flex', alignItems: 'center', gap: '6px', marginRight: '10px', fontSize: '9px', color: '#8f93af' } },
      h('style', { key: 'css' }, this.bsVpCss(k)),
      h('span', { style: { letterSpacing: '2px', color: '#7a7f9c' } }, 'SIZE'),
      b('AUTO', () => this.bsVpSet(k, 'zoom', null), auto, 'Grow with the viewport'),
      b('\u2212', () => step(-0.1), false, 'Smaller'),
      h('input', { type: 'range', min: 0.5, max: 3, step: 0.05, value: z, onChange: e => this.bsVpSet(k, 'zoom', Number(e.target.value)), style: { width: '90px', accentColor: '#d85cff' } }),
      b('+', () => step(0.1), false, 'Bigger'),
      h('span', { style: { minWidth: '38px', color: '#e7c6ff' } }, Math.round(z * 100) + '%'),
      b(open ? 'LOOK \u25b4' : 'LOOK \u25be', () => this.setState({ bsVpOpen: open ? null : k }), open, 'Colours and font for this viewport'));
  }
  bsVpLookRow(k) {
    // The LOOK row under the header (only while open).
    if (this.state.bsVpOpen !== k) return null;
    const h = React.createElement, L = this.bsVpLook(k), own = this.bsVpOwn(k);
    const colour = (p, label, dflt) => h('label', { key: p, title: 'Pick the ' + label.toLowerCase() + ' colour', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: '#b6b0ca', cursor: 'pointer' } },
      h('span', { style: { position: 'relative', width: '26px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: L[p] || dflt, overflow: 'hidden' } },
        h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(L[p] || '') ? L[p] : dflt, onChange: e => this.bsVpSet(k, p, e.target.value), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })),
      label, own[p] != null ? h('button', { onClick: e => { e.preventDefault(); this.bsVpSet(k, p, null); }, title: 'Back to default', style: { padding: '0 4px', border: 0, background: 'transparent', color: '#f8d66d', cursor: 'pointer', fontSize: '11px' } }, '\u21ba') : null);
    return h('div', { 'data-nozoom': '1', style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', padding: '8px 14px', background: 'rgba(0,0,0,0.25)', borderBottom: '1px solid #23283f', fontFamily: "'JetBrains Mono',monospace" } },
      colour('bg', 'Background', '#0b0e1a'), colour('border', 'Border', '#5b2a7d'), colour('panel', 'Fields', '#141829'), colour('text', 'Field text', '#f7f3ff'),
      h('label', { key: 'font', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: '#b6b0ca' } }, 'Font',
        h('select', { value: own.font || '', onChange: e => this.bsVpSet(k, 'font', e.target.value || null), onKeyDown: e => e.stopPropagation(),
          style: { padding: '3px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '10px', fontFamily: 'inherit' } },
          [h('option', { key: 'd', value: '' }, 'Studio font')].concat(this.HUD_FONTS.map(f => h('option', { key: f.value, value: f.value, style: { background: '#151a30' } }, f.label))))),
      h('button', { key: 'reset', onClick: () => { const z = this.bsVpOwn(k).zoom; this.setState(s => { const all = Object.assign({}, s.vpLook || {}); all[k] = z != null ? { zoom: z } : {}; return { vpLook: all }; }); setTimeout(() => this.saveState(), 0); },
        title: 'Colours and font back to default (size stays)', style: { padding: '3px 8px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#ff6f91', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, 'RESET LOOK'));
  }
  bsMenuPanelsFix(list) {"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Viewport look kit (2.10.41): Logic AUTO grows past its design width; a set size and the field colours apply.
      {
        const keep = { l: this.state.vpLook, m: this._bsVp_logic };
        this.state.vpLook = null; this._bsVp_logic = { w: 1650, h: 900 };
        const auto = this.bsVpZoom('logic');
        this.state.vpLook = { logic: { zoom: 1.3, panel: '#102030', font: 'Georgia,serif' } };
        ok('viewport look: Logic AUTO grows, a set size wins, fields + font apply', Math.abs(auto - 1.5) < 1e-6 && this.bsVpZoom('logic') === 1.3 && /\.bs-vp-logic input[^{]*\{background:#102030/.test(this.bsVpCss('logic')) && /Georgia/.test(this.bsVpCss('logic')), [auto, this.bsVpCss('logic').slice(0, 60)]);
        this.state.vpLook = keep.l; this._bsVp_logic = keep.m;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.41', color: '#d85cff', rows: [
          ['Logic viewport size & look', 'Logic\u2019s header has SIZE (AUTO grows the rule editor to fit, or set 50\u2013300%) and LOOK (background, border, field colour, field text, font).']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def wrap_logic_body(app):
    """After the header closes, wrap the rest of the Logic box in the scaled, styled content box."""
    start = app.index('<div ref="{{ logicVpRef }}"')
    tag = re.compile(r'<div\b|</div>')
    # 1) find where the header (first child) ends
    hdr = app.index('<div style="display:flex;align-items:center;gap:10px;padding:10px 14px;background:#151a30;border-bottom:1px solid #5b2a7d">', start)
    depth, hdr_end = 0, None
    for m in tag.finditer(app, hdr):
        depth += 1 if m.group() == '<div' else -1
        if depth == 0:
            hdr_end = m.end(); break
    # 2) find where the outer box ends
    depth, outer_close = 0, None
    for m in tag.finditer(app, start):
        depth += 1 if m.group() == '<div' else -1
        if depth == 0:
            outer_close = m.start(); break
    body_open = '\n          {{ logicVpLookRow }}\n          <div class="bs-vp-logic" data-nosec="1" style="{{ logicVpStyle }}">'
    return app[:hdr_end] + body_open + app[hdr_end:outer_close] + '</div>\n          ' + app[outer_close:]


def patch_app(app):
    """All build 149 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch(OUTER_OPEN, OUTER_NEW)
    patch(TABS, TABS_NEW)
    app = wrap_logic_body(app)
    for old, new in PATCHES:
        patch(old, new)
    patch("  bsMenuPanelsFix(list) {", HELPERS)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.40'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.40'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 148 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 149 bundle")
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
