"""Patch the spiralside.com BloomStudio bundle from build 138 to build 139: the Menu tool no longer
crashes the studio on projects with empty list entries.

Clicking Tool 13 (Menu) could stop the whole page with
"index.renderVals(): Cannot read properties of null (reading 'id')". The Menu editor's
dialogue / room / sprite / button / panel lists assumed every entry exists; a project with an
empty (null) slot in one of those lists crashed the render.

  * Every list the Menu editor and the pause menu read skips empty entries: menu buttons,
    panels, dialogues, rooms, sprites, HUD badges, carried weapons.
  * Safety net: if the Menu preview, the Menu inspector or the in-game pause menu ever fails, that
    panel shows a small red box with the error (and logs the full stack to the console)
    instead of taking the whole studio down. In play the pause menu falls back to a plain
    RESUME / BACK TO EDITOR menu.
  * Two new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build139_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.30", "2.10.31"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "138", "139"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Each entry: (old, new). All must match exactly once.
PATCHES = [
    # --- Design: drop empty buttons / panels from saved designs. ---
    ("      panels: Array.isArray(d.panels) && d.panels.length ? (d.panels.some(x => x && x.id === 'stats') ? d.panels : d.panels.concat([{ id: 'stats', on: true }])) : def.panels,\n"
     "      items: Array.isArray(d.items) ? d.items : def.items,",
     "      panels: (Array.isArray(d.panels) && d.panels.filter(x => x && x.id).length) ? (() => { const ps = d.panels.filter(x => x && x.id); return ps.some(x => x.id === 'stats') ? ps : ps.concat([{ id: 'stats', on: true }]); })() : def.panels,\n"
     "      items: Array.isArray(d.items) ? d.items.filter(x => x && typeof x === 'object') : def.items,"),
    # --- Edits start from a cleaned copy too (so list indexes match what the inspector shows). ---
    ("      const cur = JSON.parse(JSON.stringify(s.menuDesign && typeof s.menuDesign === 'object' ? Object.assign(this.bsMenuDefault(), s.menuDesign) : this.bsMenuDefault()));",
     "      const cur = JSON.parse(JSON.stringify(s.menuDesign && typeof s.menuDesign === 'object' ? Object.assign(this.bsMenuDefault(), s.menuDesign) : this.bsMenuDefault()));\n"
     "      if (Array.isArray(cur.items)) cur.items = cur.items.filter(x => x && typeof x === 'object');\n"
     "      if (Array.isArray(cur.panels)) cur.panels = cur.panels.filter(x => x && x.id);"),
    # --- Inspector pickers: skip empty rooms / dialogues. ---
    ("    const roomOpts = (s.rooms || []).map((r, i) => [String(i), r.name || ('room ' + (i + 1))]);\n"
     "    const dlgOpts = (s.dialogues || []).map(x => [String(x.id), (x.speaker || 'dialogue') + ' \\u00b7 ' + String((x.lines || [])[0] || '').slice(0, 18)]);",
     "    const roomOpts = (s.rooms || []).map((r, i) => r ? [String(i), r.name || ('room ' + (i + 1))] : null).filter(Boolean);\n"
     "    const dlgOpts = (s.dialogues || []).filter(x => x && x.id != null).map(x => [String(x.id), (x.speaker || 'dialogue') + ' \\u00b7 ' + String((x.lines || [])[0] || '').slice(0, 18)]);"),
    # --- Sprite picker: skip empty sprites. ---
    ("    const spriteOpts = [['', 'none']].concat((s.sprites || []).map((sp, i) => [String(i), sp]).filter(o => this.spriteHasArt(Number(o[0]))).map(o => [o[0], (o[1].name || ('sprite ' + o[0]))]));",
     "    const spriteOpts = [['', 'none']].concat((s.sprites || []).map((sp, i) => [String(i), sp]).filter(o => o[1] && this.spriteHasArt(Number(o[0]))).map(o => [o[0], (o[1].name || ('sprite ' + o[0]))]));"),
    # --- Equipment: skip empty weapon slots. ---
    ("    const ids = (!preview && this.runWeapons && this.runWeapons.length) ? this.runWeapons : [s.weaponId || 'sword'];",
     "    const ids = ((!preview && this.runWeapons && this.runWeapons.length) ? this.runWeapons : [s.weaponId || 'sword']).filter(Boolean);"),
    # --- Safety net around the three render entry points. ---
    ("      bsMenuPreview: this.bsMenuPreview(),\n      bsMenuInspector: this.bsMenuInspector(),",
     "      bsMenuPreview: this.bsMenuSafe('preview', () => this.bsMenuPreview()),\n      bsMenuInspector: this.bsMenuSafe('inspector', () => this.bsMenuInspector()),"),
    ("      bsPauseScreen: s.paused ? this.bsPauseScreen(false) : null,",
     "      bsPauseScreen: s.paused ? this.bsMenuSafe('pause', () => this.bsPauseScreen(false)) : null,"),
]

# Safety-net helper (placed before bsMenuDefault).
HELPERS = r"""  bsMenuSafe(where, fn) {
    // Run one Menu render piece; on failure show a small error box instead of crashing the studio.
    try { return fn(); } catch (err) {
      const msg = (err && err.message) || String(err);
      if (this._bsMenuErr !== where + msg) { this._bsMenuErr = where + msg; console.error('BloomStudio menu ' + where + ' failed:', err); }
      const h = React.createElement;
      const box = h('div', { key: 'err', style: { margin: '10px', padding: '10px', border: '1px solid #ff6f91', borderRadius: '4px', background: 'rgba(255,111,145,0.12)', color: '#ffb3c6', fontSize: '10px', lineHeight: 1.5, fontFamily: "'JetBrains Mono',monospace" } },
        'Menu ' + where + ' hit a problem: ' + msg + ' \u2014 the rest of the studio still works. Send this to Claude.');
      if (where !== 'pause') return box;
      // In play: a plain menu so the player can always resume or stop.
      const btn = (label, action) => h('button', { key: action, onClick: () => this.activateAction(action), style: { display: 'block', width: '100%', margin: '4px 0', padding: '8px 12px', cursor: 'pointer' } }, label);
      return h('div', { className: 'bs-overlay' }, h('div', { className: 'bs-hud', style: { width: 'min(100%, 320px)', gridTemplateColumns: '1fr' } },
        h('section', { className: 'bs-panel' }, h('h2', null, 'PAUSED'), btn('RESUME', 'resume'), btn('BACK TO EDITOR', 'quit')), box));
    }
  }
  bsMenuDefault() {"""

# Two checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Menu null-safety (2.10.31): empty slots are skipped; a failing piece shows a box, not a crash.
      {
        const keep = { md: this.state.menuDesign, dl: this.state.dialogues };
        this.state.menuDesign = { items: [null, { id: 'a', label: 'GO', action: 'resume' }], panels: [null, { id: 'menu', on: true }] };
        this.state.dialogues = (keep.dl || []).concat([null]);
        let okRender = true;
        try { this.bsMenuInspector(); this.bsPauseScreen(true); } catch (e) { okRender = false; }
        ok('menu: empty buttons, panels and dialogues are skipped', okRender && this.PAUSE_MENU.length === 1, okRender);
        this.state.menuDesign = keep.md; this.state.dialogues = keep.dl;
        const box = this.bsMenuSafe('test', () => { throw new Error('boom'); });
        ok('menu: a failing piece shows an error box', !!(box && box.props), box && box.props && box.props.style);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.31', color: '#ff6f91', rows: [
          ['Menu tool crash fixed', 'Opening Menu no longer stops the studio on projects with an empty dialogue / room / sprite slot. If a menu piece ever fails it shows a small error box instead.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 139 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    patch("  bsMenuDefault() {", HELPERS)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.30'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.30'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 138 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 139 bundle")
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
