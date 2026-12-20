"""Patch the spiralside.com BloomStudio bundle from build 205 to build 206: pause-menu panel resets.

  Menu > PANELS (FREE layout):
  * every X / Y / W / H slider gets a reset button - back to where the automatic layout puts that
    panel (side by side, STATS / CARDS / QUESTS under the panel above); H goes back to AUTO.
  * a per-panel AUTO PLACE button snaps all four back at once (the picture too).
  * the panel rows no longer carry the inspector's extra move / fold arrows (each row already has
    its own up / down), and the slider rows follow the font-size setting like build 204 / 205.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build206_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.97", "2.10.98"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "205", "206"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

NEW_CTL = r"""  bsMenuFreeAuto(d) {
    // Where the AUTOMATIC layout would put every box (saved positions ignored) - the reset target.
    const st = d.style || {};
    const c = Object.assign({}, d, {
      panels: (d.panels || []).map(p => { const q = Object.assign({}, p); delete q.x; delete q.y; delete q.w; delete q.h; return q; }),
      style: Object.assign({}, st, { picture: Object.assign({}, st.picture || {}, { fx: null, fy: null }) }) });
    return this.bsMenuFreeBoxes(c);
  }
  bsMenuFreeReset(id) {
    // AUTO PLACE: forget this box's saved X / Y / W / H so the automatic layout places it again.
    this.bsMenuEdit(dd => {
      if (id === 'picture') { dd.style = Object.assign({}, dd.style || {}); const pc = Object.assign({}, dd.style.picture || {}); delete pc.fx; delete pc.fy; pc.width = 64; dd.style.picture = pc; return; }
      const p = (dd.panels || []).find(x => x.id === id); if (p) { delete p.x; delete p.y; delete p.w; delete p.h; }
    });
  }
  bsMenuFreeCtl(d, id) {
    // X / Y / W / H sliders for one box in FREE layout, each with a reset to the automatic place.
    const h = React.createElement, ref = this.bsMenuRef(d), b = this.bsMenuFreeBoxes(d)[id];
    if (!b) return null;
    const au = this.bsMenuFreeAuto(d)[id] || {};
    const sl = (k, label, min, max) => {
      const def = id === 'picture' && k === 'w' ? 64 : Math.round(au[k] || 0), at = Math.round(b[k] || 0) === def;
      return h('div', { key: k, 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '6px', marginTop: '3px' } },
        h('span', { style: { fontSize: '8px', color: '#8f93af', minWidth: '12px' } }, label),
        h('input', { type: 'range', min, max, step: 2, value: b[k] || 0, onChange: e => this.bsMenuSetBox(id, { [k]: Number(e.target.value) }), style: { flex: 1, minWidth: 0, accentColor: '#78a9ff' } }),
        h('span', { style: { fontSize: '8px', color: '#cfe3ff', minWidth: '34px', textAlign: 'right', whiteSpace: 'nowrap' } }, k === 'h' && !b.h ? 'AUTO' : Math.round(b[k] || 0)),
        h('button', { title: k === 'h' && !def ? 'Back to AUTO height' : 'Back to the automatic place', onClick: () => { if (!at) this.bsMenuSetBox(id, { [k]: def }); },
          style: { flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: at ? '#3a3f5c' : '#f8d66d', cursor: at ? 'default' : 'pointer', fontSize: '12px', lineHeight: 1, fontFamily: 'inherit' } }, '\u21ba'));
    };
    const moved = id === 'picture' ? (((d.style || {}).picture || {}).fx != null) : !!((d.panels || []).find(x => x.id === id && (x.x != null || x.y != null || x.w != null || x.h != null)));
    return h('div', { 'data-secskip': '1', style: { padding: '2px 4px 4px 26px' } },
      sl('x', 'X', -200, ref.w), sl('y', 'Y', -200, ref.h), sl('w', 'W', id === 'picture' ? 16 : 80, id === 'picture' ? 320 : ref.w),
      id === 'picture' ? null : sl('h', 'H', 0, ref.h),
      moved ? h('div', { 'data-secskip': '1', style: { display: 'flex', marginTop: '4px' } },
        h('button', { title: 'Put this panel back where the automatic layout places it', onClick: () => this.bsMenuFreeReset(id),
          style: { flex: 1, padding: '4px', border: '1px solid #4a4220', borderRadius: '3px', background: 'rgba(248,214,109,0.08)', color: '#f8d66d', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba AUTO PLACE')) : null);
  }
"""

SELF_TEST = r"""      // Build 206: pause-menu FREE boxes reset to the automatic layout.
      {
        const d = this.bsMenuDesign(), p0 = (d.panels || [])[0];
        let r = [typeof this.bsMenuFreeAuto === 'function', typeof this.bsMenuFreeReset === 'function'];
        if (p0) {
          const moved = Object.assign({}, d, { panels: d.panels.map((p, i) => i === 0 ? Object.assign({}, p, { x: 7, y: 9, w: 300, h: 50 }) : p) });
          const a = this.bsMenuFreeAuto(moved)[p0.id], b = this.bsMenuFreeBoxes(moved)[p0.id], a0 = this.bsMenuFreeBoxes(Object.assign({}, d, { panels: d.panels.map(p => { const q = Object.assign({}, p); delete q.x; delete q.y; delete q.w; delete q.h; return q; }) }))[p0.id];
          r = r.concat([b.x === 7, a && a0 && a.x === a0.x && a.y === a0.y]);
        }
        ok('pause menu: FREE boxes have an automatic-place reset target', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.98', color: '#d85cff', rows: [
          ['Menu panel resets', 'Menu \u203a PANELS (FREE): every X / Y / W / H slider has a \u21ba back to the automatic place (H back to AUTO), and \u21ba AUTO PLACE snaps a whole panel back.']
        ] },
"""

PATCHES = [
    ("  bsMenuFreeCtl(d, id) {\n    // X / Y / W / H sliders for one box in FREE layout.\n    const h = React.createElement, ref = this.bsMenuRef(d), b = this.bsMenuFreeBoxes(d)[id];\n    if (!b) return null;\n    const sl = (k, label, min, max) => h('div', { key: k, style: { display: 'flex', alignItems: 'center', gap: '6px', marginTop: '3px' } },\n      h('span', { style: { fontSize: '8px', color: '#8f93af', minWidth: '12px' } }, label),\n      h('input', { type: 'range', min, max, step: 2, value: b[k] || 0, onChange: e => this.bsMenuSetBox(id, { [k]: Number(e.target.value) }), style: { flex: 1, minWidth: 0, accentColor: '#78a9ff' } }),\n      h('span', { style: { fontSize: '8px', color: '#cfe3ff', minWidth: '34px', textAlign: 'right' } }, k === 'h' && !b.h ? 'AUTO' : Math.round(b[k] || 0)));\n    return h('div', { style: { padding: '2px 4px 4px 26px' } },\n      sl('x', 'X', -200, ref.w), sl('y', 'Y', -200, ref.h), sl('w', 'W', id === 'picture' ? 16 : 80, id === 'picture' ? 320 : ref.w),\n      id === 'picture' ? null : sl('h', 'H', 0, ref.h));\n  }\n", NEW_CTL),
    # Panel rows: never sections (they have their own up / down).
    ("    const panelRowsBase = d.panels.map((pn, i) => h('div', { key: pn.id, style: { display: 'flex', gap: '4px', alignItems: 'center', marginBottom: '4px' } },",
     "    const panelRowsBase = d.panels.map((pn, i) => h('div', { key: pn.id, 'data-secskip': '1', style: { display: 'flex', gap: '4px', alignItems: 'center', marginBottom: '4px' } },"),
    ("h('div', { key: 'fr-' + d.panels[i].id, style: { marginBottom: '6px' } }, r,",
     "h('div', { key: 'fr-' + d.panels[i].id, 'data-secskip': '1', style: { marginBottom: '6px' } }, r,"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 206 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.97'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.97'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 205 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 206 bundle")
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
