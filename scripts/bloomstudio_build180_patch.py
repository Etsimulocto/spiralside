"""Patch the spiralside.com BloomStudio bundle from build 179 to build 180: one-way teleports.

  * Every teleport pad has a WAY: BOTH (as before), ENTRY (sends you, but nothing ever arrives on it),
    or EXIT (you arrive on it; stepping on it does nothing). One-way A -> B: A = ENTRY, B = EXIT.
  * Map > Teleport brush > NEW PAD - WAY picker under the channel picker. Clicking a pad you already
    placed applies the brush's channel + way to it.
  * Destination search (same room, then other rooms) skips ENTRY pads.
  * ENTRY pads show a small down arrow, EXIT pads an up arrow (editor and play).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build180_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.71", "2.10.72"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "179", "180"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- One-way teleports (build 180) ----
  TELE_WAYS = [['both', 'BOTH', 'Two-way: sends you and can be arrived at.'], ['in', 'ENTRY \u25bc', 'Sends you away; nothing ever arrives here.'], ['out', 'EXIT \u25b2', 'You arrive here; stepping on it does nothing.']];
  teleGlyph(size, ch, way) {
    // The pad, plus a small arrow badge for one-way pads.
    const g = this._teleGlyphBase(size, ch);
    if (!way || way === 'both') return g;
    const c = (this.TELE_CHANNELS[ch || 0] || this.TELE_CHANNELS[0])[0];
    return React.createElement('div', { style: { position: 'relative', width: size + 'px', height: size + 'px' } }, g,
      React.createElement('div', { style: { position: 'absolute', left: '50%', top: '0', transform: 'translateX(-50%)', fontSize: Math.round(size * 0.34) + 'px', lineHeight: 1, color: c, textShadow: '0 0 4px #000, 0 0 6px ' + c, fontFamily: 'sans-serif' } }, way === 'in' ? '\u25bc' : '\u25b2'));
  }
  bsTeleWayEl() {
    // Map > Teleport brush: WAY for new pads (and pads you click).
    const h = React.createElement, cur = this.state.teleWay || 'both';
    return h('div', { style: { marginTop: '10px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#37d0ff', marginBottom: '7px' } }, 'NEW PAD \u00b7 WAY'),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '6px' } }, this.TELE_WAYS.map(([k, l, hp]) => {
        const sel = cur === k;
        return h('button', { key: k, title: hp, onClick: () => this.setState({ teleWay: k }), style: { padding: '7px 3px', borderRadius: '4px', border: '1px solid ' + (sel ? '#37d0ff' : '#2b3150'),
          background: sel ? 'rgba(55,208,255,0.12)' : '#181c30', color: sel ? '#8fe9ff' : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l);
      })),
      h('div', { style: { fontSize: '8px', color: '#5b6079', marginTop: '6px', lineHeight: 1.5 } }, 'One-way A \u2192 B: make A an ENTRY and B an EXIT. Click a placed pad to give it this channel + way.'));
  }
  _teleGlyphBase(size, ch) {
"""

SELF_TEST = r"""      // Build 180: one-way teleports - EXIT pads do not send, ENTRY pads are never a destination.
      {
        const keep = { t: this.runTeles, p: this.player, cd: this._teleCd, rooms: this.state.rooms };
        let r = [];
        try {
          this._teleCd = 0;
          this.runTeles = [{ cx: 1, cy: 1, ch: 0, way: 'in', hot: false }, { cx: 5, cy: 1, ch: 0, way: 'in', hot: false }, { cx: 9, cy: 1, ch: 0, way: 'out', hot: false }];
          this.player = { px: 32, py: 32 }; this.checkTeleports(1000);
          r.push(this.player.px === 9 * 32);                                  // ENTRY skips the other ENTRY, lands on the EXIT
          this.runTeles.forEach(tp => { tp.hot = false; }); this._teleCd = 0;
          this.player = { px: 9 * 32, py: 32 }; this.checkTeleports(2000);
          r.push(this.player.px === 9 * 32);                                  // EXIT does not send
          r.push(!!this.teleGlyph(30, 0, 'in'), !!this.bsTeleWayEl());
        } finally { this.runTeles = keep.t; this.player = keep.p; this._teleCd = keep.cd; }
        ok('one-way teleports: ENTRY lands on EXIT (skips ENTRY), EXIT does not send, glyph + picker', JSON.stringify(r) === '[true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.72', color: '#37d0ff', rows: [
          ['One-way teleports', 'Teleport pads have a WAY: BOTH, ENTRY (sends you, nothing arrives) or EXIT (arrive only). Pick it under the channel picker; click a placed pad to apply it. ENTRY shows \u25bc, EXIT \u25b2.']
        ] },
"""

TELE_RUN_OLD = "this.runTeles = ents.filter(e => e.type === 'tele').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, ch: e.ch || 0, hot: false }));"
TELE_RUN_NEW = "this.runTeles = ents.filter(e => e.type === 'tele').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, ch: e.ch || 0, way: e.way || 'both', hot: false }));"

PATCHES = [
    ("  teleGlyph(size, ch) {\n", CODE),
    # EXIT pads never send.
    ("    if (!standing || standing.hot) return;\n    if (t < (this._teleCd || 0)) return;",
     "    if (!standing || standing.hot) return;\n    if (t < (this._teleCd || 0)) return;\n    if (standing.way === 'out') { standing.hot = true; return; }"),
    # Same-room destination: the next pad on the channel that is not an ENTRY.
    ("    if (chain.length > 1) {\n      const dest = chain[(chain.indexOf(standing) + 1) % chain.length];\n",
     "    let dest = null;\n"
     "    for (let k = 1; k < chain.length && !dest; k++) { const c2 = chain[(chain.indexOf(standing) + k) % chain.length]; if (c2.way !== 'in') dest = c2; }\n"
     "    if (dest) {\n"),
    # Other rooms: skip ENTRY pads too.
    ("      const ent = (rooms[ri].entities || []).find(e => e.type === 'tele' && (e.ch || 0) === ch);",
     "      const ent = (rooms[ri].entities || []).find(e => e.type === 'tele' && (e.ch || 0) === ch && e.way !== 'in');"),
    # Placement: way with the channel; clicking a placed pad applies both.
    ("    if (doLog && this.rotateEntityAt(cx, cy, type)) return;",
     "    if (doLog && type === 'tele') {\n"
     "      const tp = (this.state.entities || []).find(e => e.type === 'tele' && e.cx === cx && e.cy === cy);\n"
     "      if (tp) { const ch = this.state.teleChannel || 0, way = this.state.teleWay || 'both';\n"
     "        this.setState(s => ({ entities: s.entities.map(e => e === tp ? Object.assign({}, e, { ch: ch, way: way }) : e) })); setTimeout(() => this.saveState(), 0);\n"
     "        this.log('Teleport @ (' + cx + ', ' + cy + ') \u2192 ' + (this.TELE_CHANNELS[ch] || [])[1] + ' \u00b7 ' + ((this.TELE_WAYS.find(w => w[0] === way) || [])[1] || way), '#37d0ff'); return; }\n"
     "    }\n"
     "    if (doLog && this.rotateEntityAt(cx, cy, type)) return;"),
    ("    if (type === 'tele') extra = { ch: this.state.teleChannel || 0 };",
     "    if (type === 'tele') extra = { ch: this.state.teleChannel || 0, way: this.state.teleWay || 'both' };"),
    # Play layer glyph.
    ("this.teleGlyph(32, tp.ch)", "this.teleGlyph(32, tp.ch, tp.way)"),
    # Picker under the channel picker.
    ("      teleChannelOptions:", "      teleWayEl: this.bsMenuSafe('tele way', () => this.bsTeleWayEl()),\n      teleChannelOptions:"),
    ('<sc-for list="{{ teleChannelOptions }}" as="tc" hint-placeholder-count="4">\n                    <button onclick="{{ tc.onClick }}" style="{{ tc.style }}">{{ tc.label }}</button>\n                  </sc-for>\n                </div>\n',
     '<sc-for list="{{ teleChannelOptions }}" as="tc" hint-placeholder-count="4">\n                    <button onclick="{{ tc.onClick }}" style="{{ tc.style }}">{{ tc.label }}</button>\n                  </sc-for>\n                </div>\n                {{ teleWayEl }}\n'),
]

MULTI = [
    (TELE_RUN_OLD, TELE_RUN_NEW, 3),
    ("this.teleGlyph(30, e.ch)", "this.teleGlyph(30, e.ch, e.way)", 3),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 180 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.71'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.71'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 179 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 180 bundle")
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
