"""Patch the spiralside.com BloomStudio bundle from build 145 to build 146: the Actor viewport's
preview gets a size control and an appearance editor (it was tiny on big screens and unreadable
on small ones).

  * A toolbar at the top of Viewport -> Actor: SIZE  AUTO / - / slider / + .
      AUTO (default) grows the whole preview (sprite, name, stats, text) to fit the viewport;
      dragging the slider or - / + sets a fixed size (50% - 300%); AUTO goes back.
  * LOOK (opens from the toolbar): background, border, title colour, text colour, font - each with
    a revert. Saved with the project (actorPvLook).
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build146_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.37", "2.10.38"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "145", "146"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Markup: the preview's outer box takes its style from the app (zoom, colours, font), gets a
# measuring ref and the toolbar as its first, full-width row; the title takes the title colour.
OLD_BOX = ('          <div style="width:100%;height:100%;box-sizing:border-box;display:flex;gap:0;align-items:stretch;flex-wrap:wrap;justify-content:center;overflow:auto;padding:20px 24px;background:#0b0e1a;border:1px solid #5b2a7d;box-shadow:0 0 30px rgba(216,92,255,0.12)">\n'
           '            <div style="flex:1 1 240px;min-width:0;padding:0 24px;text-align:center">\n'
           '              <div style="font-size:8px;letter-spacing:2px;color:#7a7f9c;margin-bottom:16px">ACTOR PREVIEW</div>')
NEW_BOX = ('          <div ref="{{ actorPvRef }}" style="{{ actorPvOuter }}">\n'
           '          {{ actorPvBar }}\n'
           '          <div style="{{ actorPvStyle }}">\n'
           '            <div style="flex:1 1 240px;min-width:0;padding:0 24px;text-align:center">\n'
           '              <div style="font-size:8px;letter-spacing:2px;color:#7a7f9c;margin-bottom:16px">ACTOR PREVIEW</div>')
OLD_TITLE = '<div style="font-family:\'Silkscreen\',monospace;font-size:13px;color:#d85cff;margin-top:16px">{{ actorTitle }}</div>'
NEW_TITLE = '<div style="{{ actorPvTitleStyle }}">{{ actorTitle }}</div>'

PATCHES = [
    ("      bsShowActorPreview: mode === 'actor' && !this._bsActorSheets,",
     "      bsShowActorPreview: mode === 'actor' && !this._bsActorSheets,\n"
     "      actorPvRef: this.bsMenuMeasure('_bsActorPv'),\n"
     "      actorPvOuter: 'width:100%;height:100%;box-sizing:border-box;display:flex;flex-direction:column;overflow:hidden;background:' + this.bsActorPvLook().bg + ';border:1px solid ' + this.bsActorPvLook().border + ';box-shadow:0 0 30px rgba(216,92,255,0.12)',\n"
     "      actorPvBar: mode === 'actor' && !this._bsActorSheets ? this.bsMenuSafe('actor preview', () => this.bsActorPvBar()) : null,\n"
     "      actorPvStyle: this.bsActorPvStyle(),\n"
     "      actorPvTitleStyle: 'font-family:' + this.bsActorPvLook().titleFont + ';font-size:13px;color:' + this.bsActorPvLook().title + ';margin-top:16px',"),
    # Saving.
    ("'gameCards','cardLook',", "'gameCards','cardLook','actorPvLook',"),
    ("      cardLook: this.state.cardLook || null,", "      cardLook: this.state.cardLook || null,\n      actorPvLook: this.state.actorPvLook || null,"),
    ("          if (d.cardLook && typeof d.cardLook === 'object') next.cardLook = d.cardLook;",
     "          if (d.cardLook && typeof d.cardLook === 'object') next.cardLook = d.cardLook;\n"
     "          if (d.actorPvLook && typeof d.actorPvLook === 'object') next.actorPvLook = d.actorPvLook;"),
]

# The preview's closing tag gets one more </div> for the new inner wrapper: the outer box now holds
# the toolbar + the original content box. Anchor: the end of the actor preview sc-if.
HELPERS = r"""  // ---- Actor viewport: size + look (build 146) ----
  BS_ACTOR_PV = { zoom: 'auto', bg: '#0b0e1a', border: '#5b2a7d', title: '#d85cff', text: '#e7e2f5', titleFont: "'Silkscreen',monospace", font: '' };
  bsActorPvLook() { return Object.assign({}, this.BS_ACTOR_PV, (this.state && this.state.actorPvLook) || {}); }
  bsActorPvSet(k, v) {
    this.setState(s => { const c = Object.assign({}, s.actorPvLook || {}); if (v == null) delete c[k]; else c[k] = v; return { actorPvLook: c }; });
    setTimeout(() => this.saveState(), 0);
  }
  bsActorPvZoom() {
    // AUTO: grow with the viewport (the preview was designed at about 640px wide); else the set size.
    const L = this.bsActorPvLook();
    if (L.zoom !== 'auto') return Math.max(0.5, Math.min(3, Number(L.zoom) || 1));
    const w = (this._bsActorPv && this._bsActorPv.w) || 640, hh = (this._bsActorPv && this._bsActorPv.h) || 480;
    return Math.max(1, Math.min(2.6, Math.min(w / 640, hh / 420)));
  }
  bsActorPvStyle() {
    // The content box: the original layout, scaled with CSS zoom, in the chosen text colour / font.
    const L = this.bsActorPvLook(), z = this.bsActorPvZoom();
    return 'flex:1 1 auto;min-height:0;width:100%;box-sizing:border-box;display:flex;gap:0;align-items:stretch;flex-wrap:wrap;justify-content:center;overflow:auto;padding:20px 24px;'
      + 'zoom:' + z.toFixed(3) + ';color:' + L.text + (L.font ? ';font-family:' + L.font : '');
  }
  bsActorPvBar() {
    // Toolbar: SIZE (AUTO / - / slider / +) and LOOK (colours + fonts).
    const h = React.createElement, L = this.bsActorPvLook(), own = this.state.actorPvLook || {}, z = this.bsActorPvZoom(), auto = L.zoom === 'auto';
    const set = (k, v) => this.bsActorPvSet(k, v);
    const b = (label, fn, on, tip) => h('button', { key: label, onClick: fn, title: tip || '',
      style: { padding: '4px 9px', border: '1px solid ' + (on ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.16)' : '#20243b', color: on ? '#f7f3ff' : '#b6b0ca', fontSize: '10px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const step = d => set('zoom', Math.max(0.5, Math.min(3, Math.round((z + d) * 10) / 10)));
    const open = !!this.state.bsActorPvOpen;
    const colour = (k, label) => h('label', { key: k, title: 'Pick the ' + label.toLowerCase() + ' colour', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: '#b6b0ca', cursor: 'pointer' } },
      h('span', { style: { position: 'relative', width: '26px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: L[k], overflow: 'hidden' } },
        h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(L[k] || '') ? L[k] : '#000000', onChange: e => set(k, e.target.value), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })),
      label, own[k] != null ? h('button', { onClick: e => { e.preventDefault(); set(k, null); }, title: 'Back to default', style: { padding: '0 4px', border: 0, background: 'transparent', color: '#f8d66d', cursor: 'pointer', fontSize: '11px' } }, '\u21ba') : null);
    const fontSel = (k, label, withDefault) => h('label', { key: k, style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '10px', color: '#b6b0ca' } }, label,
      h('select', { value: L[k] || '', onChange: e => set(k, e.target.value || null), onKeyDown: e => e.stopPropagation(),
        style: { padding: '3px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '10px', fontFamily: 'inherit' } },
        (withDefault ? [h('option', { key: 'd', value: '' }, 'Studio font')] : []).concat(this.HUD_FONTS.map(f => h('option', { key: f.value, value: f.value, style: { background: '#151a30' } }, f.label)))));
    return h('div', { 'data-nozoom': '1', style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', padding: '8px 12px', borderBottom: '1px solid #23283f', background: 'rgba(0,0,0,0.25)', fontSize: '10px', color: '#8f93af', fontFamily: "'JetBrains Mono',monospace" } },
      h('span', { style: { letterSpacing: '2px', color: '#7a7f9c' } }, 'SIZE'),
      b('AUTO', () => set('zoom', null), auto, 'Grow with the viewport'),
      b('\u2212', () => step(-0.1), false, 'Smaller'),
      h('input', { type: 'range', min: 0.5, max: 3, step: 0.05, value: z, onChange: e => set('zoom', Number(e.target.value)), style: { width: '140px', accentColor: '#d85cff' } }),
      b('+', () => step(0.1), false, 'Bigger'),
      h('span', { style: { minWidth: '44px', color: '#e7c6ff' } }, Math.round(z * 100) + '%'),
      h('span', { style: { flex: '1 1 auto' } }),
      b(open ? 'LOOK \u25b4' : 'LOOK \u25be', () => this.setState({ bsActorPvOpen: !open }), open, 'Colours and fonts for this preview'),
      open ? h('div', { style: { flex: '1 1 100%', display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', paddingTop: '8px' } },
        colour('bg', 'Background'), colour('border', 'Border'), colour('title', 'Title'), colour('text', 'Text'),
        fontSel('titleFont', 'Title font', false), fontSel('font', 'Text font', true),
        b('RESET LOOK', () => { this.setState({ actorPvLook: L.zoom === 'auto' ? null : { zoom: L.zoom } }); setTimeout(() => this.saveState(), 0); }, false, 'Colours and fonts back to default (size stays)')) : null);
  }
  bsMenuPanelsFix(list) {"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Actor viewport size (2.10.38): AUTO grows with a big viewport; a set size wins.
      {
        const keep = { l: this.state.actorPvLook, m: this._bsActorPv };
        this.state.actorPvLook = null; this._bsActorPv = { w: 1280, h: 840 };
        ok('actor preview: AUTO doubles on a viewport twice the design size', Math.abs(this.bsActorPvZoom() - 2) < 1e-6, this.bsActorPvZoom());
        this.state.actorPvLook = { zoom: 1.5 };
        ok('actor preview: a set size wins over AUTO', this.bsActorPvZoom() === 1.5 && /zoom:1\.500/.test(this.bsActorPvStyle()), this.bsActorPvStyle().slice(-60));
        this.state.actorPvLook = keep.l; this._bsActorPv = keep.m;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.38', color: '#d85cff', rows: [
          ['Actor viewport size & look', 'Viewport \u2192 Actor has SIZE (AUTO grows it to fit, or set 50\u2013300%) and LOOK (background, border, title and text colours, fonts).']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def close_preview(app):
    """Add one </div> where the actor preview's sc-if ends (the new outer wrapper)."""
    start = app.index('<div ref="{{ actorPvRef }}"')
    # Walk the markup from the outer wrapper counting <div ...> and </div> to find the original box's end.
    i = app.index('<div style="{{ actorPvStyle }}">', start)
    depth, j = 0, i
    tag = re.compile(r'<div\b|</div>')
    for m in tag.finditer(app, i):
        depth += 1 if m.group() == '<div' else -1
        if depth == 0:
            j = m.end()
            break
    return app[:j] + '\n          </div>' + app[j:]


def patch_app(app):
    """All build 146 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch(OLD_BOX, NEW_BOX)
    app = close_preview(app)
    patch(OLD_TITLE, NEW_TITLE)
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.37'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.37'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 145 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 146 bundle")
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
