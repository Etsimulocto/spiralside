"""Patch the spiralside.com BloomStudio bundle from build 176 to build 177: door prompts say where they go.

  The bug: the little pill over every door in play said "UNLOCK", in the same blue, for every door.

  The change:
  * By default the pill shows the NAME OF THE ROOM the door leads to.
  * Map > select a door > DOOR LABEL: type your own text for that door (blank = the room name), and
    pick its COLOUR (border + text). RESET goes back to the room name and blue.
  * The label is shown as plain text (no HTML from a label can run).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build177_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.68", "2.10.69"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "176", "177"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Door prompt labels (build 177) ----
  bsDoorPrompt(o) {
    // The pill text over a door in play: its own label, else the name of the room it leads to.
    if (o && o.label) return String(o.label);
    const r = (this.state.rooms || [])[this.resolveDoorTarget(o ? o.to : null)];
    return (r && r.name) || 'ENTER';
  }
  bsEscHtml(t) { return String(t == null ? '' : t).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]); }
  bsSetDoorField(key, val) {
    const d = this.bsSelDoor(); if (!d) return;
    this.setState(s => ({ entities: s.entities.map(e => (e.type === 'door' && e.cx === d.cx && e.cy === d.cy) ? Object.assign({}, e, { [key]: val }) : e) }));
    clearTimeout(this._doorLblT); this._doorLblT = setTimeout(() => this.saveState(), 300);
  }
  bsDoorLabelEl() {
    // Map > selected door: DOOR LABEL text + colour.
    const d = this.bsSelDoor();
    if (!d) return null;
    const h = React.createElement, col = d.lcol || '#37d0ff';
    const room = ((this.state.rooms || [])[this.resolveDoorTarget(d.to)] || {}).name || 'ENTER';
    return h('div', { style: { margin: '10px 0 4px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#9a6bd0', marginBottom: '6px' } }, 'DOOR LABEL'),
      h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px', alignItems: 'center' } },
        h('input', { value: d.label || '', placeholder: room, maxLength: 24, onChange: (e) => this.bsSetDoorField('label', e.target.value.slice(0, 24) || null),
          style: { flex: '1 1 100%', minWidth: 0, boxSizing: 'border-box', background: '#141829', border: '1px solid #2b3150', borderRadius: '4px', color: '#f7f3ff', padding: '6px', fontFamily: 'inherit', fontSize: '10px' } }),
        h('input', { type: 'color', value: col, title: 'Label colour', onChange: (e) => this.bsSetDoorField('lcol', e.target.value), style: { width: '30px', height: '26px', border: 'none', background: 'none', padding: 0 } }),
        h('button', { title: 'Back to the room name and blue', onClick: () => { this.bsSetDoorField('label', null); this.bsSetDoorField('lcol', null); },
          style: { padding: '6px 7px', border: '1px solid #2b3150', borderRadius: '4px', background: '#20243b', color: '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba')),
      h('div', { style: { marginTop: '7px', display: 'inline-flex', alignItems: 'center', gap: '5px', padding: '4px 8px', border: '1px solid ' + col, borderRadius: '4px', background: 'rgba(11,14,26,0.9)', color: d.lcol || '#8fe9ff', fontFamily: "'Silkscreen',monospace", fontSize: '9px', letterSpacing: '1px', boxShadow: '0 0 10px ' + col + '59' } },
        h('span', { style: { padding: '1px 5px', border: '1px solid currentColor', borderRadius: '3px' } }, 'E'), h('span', null, d.label || room)),
      h('div', { style: { fontSize: '8px', color: '#5b6079', marginTop: '5px' } }, 'Shown over the door in play. Blank = the room it leads to.'));
  }
  bsSelDoor() {"""

SELF_TEST = r"""      // Build 177: door prompt = own label, else the target room's name; labels are escaped.
      {
        const keep = this.state.rooms;
        let r = [];
        try {
          this.state.rooms = [{ name: 'Yard' }, { name: 'Dungeon' }];
          r.push(this.bsDoorPrompt({ to: 1 }) === 'Dungeon', this.bsDoorPrompt({ to: 1, label: 'Cellar' }) === 'Cellar', this.bsEscHtml('<b>') === '&lt;b&gt;');
        } finally { this.state.rooms = keep; }
        ok('door prompt: room name by default, custom label wins, text escaped', JSON.stringify(r) === '[true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.69', color: '#37d0ff', rows: [
          ['Door labels', 'The pill over a door in play now shows the name of the room it leads to (not UNLOCK). Select a door in Map \u203a DOOR LABEL to write your own text and pick its colour.']
        ] },
"""

DOORS_OLD = "this.runDoors = ents.filter(e => e.type === 'door').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, opened: false, to: e.to, w: Math.max(1, e.w || 1), h: Math.max(1, e.h || 1) }));"
DOORS_NEW = "this.runDoors = ents.filter(e => e.type === 'door').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, opened: false, to: e.to, w: Math.max(1, e.w || 1), h: Math.max(1, e.h || 1), label: e.label || '', lcol: e.lcol || '' }));"

PATCHES = [
    ("  bsSelDoor() {", CODE),
    # Prompt: per-door text and colour.
    ("if (d < bd) { bd = d; best = { x: o.cx * 32 + 16, y: o.cy * 32, label: label }; }",
     "if (d < bd) { bd = d; best = { x: o.cx * 32 + 16, y: o.cy * 32, label: typeof label === 'function' ? label(o) : label, color: o.lcol || null }; }"),
    ("    scan(this.runDoors, 'UNLOCK');", "    scan(this.runDoors, (o) => this.bsDoorPrompt(o));"),
    ("    const html = kb + '<span>' + tgt.label + '</span>';",
     "    const html = kb + '<span>' + this.bsEscHtml(tgt.label) + '</span>';\n"
     "    { const c = tgt.color || '#37d0ff'; if (this._intCol !== c) { this._intCol = c; this._intEl.style.borderColor = c; this._intEl.style.color = tgt.color || '#8fe9ff'; this._intEl.style.boxShadow = '0 0 10px ' + c + '59'; } }"),
    # Editor: DOOR LABEL under the door info line.
    ("      bsDoorHasSel: !!this.bsSelDoor(),", "      bsDoorLabelEl: this.bsMenuSafe('door label', () => this.bsDoorLabelEl()),\n      bsDoorHasSel: !!this.bsSelDoor(),"),
    ('<div style="font-size:8px;color:#8f93af;margin-bottom:9px;line-height:1.5">{{ bsDoorInfo }}</div>\n',
     '<div style="font-size:8px;color:#8f93af;margin-bottom:9px;line-height:1.5">{{ bsDoorInfo }}</div>\n                {{ bsDoorLabelEl }}\n'),
]

MULTI = [(DOORS_OLD, DOORS_NEW, 3)]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 177 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.68'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.68'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 176 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 177 bundle")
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
