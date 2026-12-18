"""Patch the spiralside.com BloomStudio bundle from build 180 to build 181: REQUIRES KEY per door.

  Before: every door was locked and used up a key. Now each door has REQUIRES KEY:
  * ON (default, and every existing door): locked; pressing E with a key unlocks it and uses the key.
  * OFF: the door is open from the start. Walk into it, or press E beside it, to go to its room.
    It still shows its room-name / DOOR LABEL pill.
  * Map > Door brush > door panel: REQUIRES KEY toggle. With a door selected it changes that door;
    with none selected it sets what new doors get.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build181_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.72", "2.10.73"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "180", "181"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Doors: REQUIRES KEY (build 181) ----
  bsRunDoor(e) {
    // The play copy of a door. key === false = no key needed: it starts open and is free to use.
    const free = e.key === false;
    return { cx: e.cx, cy: e.cy, r: e.r || 0, opened: free, free: free, to: e.to, w: Math.max(1, e.w || 1), h: Math.max(1, e.h || 1), label: e.label || '', lcol: e.lcol || '' };
  }
  bsDoorKeyEl() {
    // Door panel: REQUIRES KEY for the selected door, or for new doors when none is selected.
    const h = React.createElement, d = this.bsSelDoor();
    const on = d ? d.key !== false : this.state.doorNeedKey !== false;
    const set = (v) => {
      if (d) { this.setState(s => ({ entities: s.entities.map(e => (e.type === 'door' && e.cx === d.cx && e.cy === d.cy) ? Object.assign({}, e, { key: v ? undefined : false }) : e) })); setTimeout(() => this.saveState(), 0); }
      else this.setState({ doorNeedKey: v });
      this.log((d ? 'Door @ (' + d.cx + ', ' + d.cy + ')' : 'New doors') + (v ? ' need a key \u26b7' : ' are free \u2014 no key'), '#9a6bd0');
    };
    const btn = (v, l, hp) => h('button', { key: l, title: hp, onClick: () => set(v), style: { padding: '7px 3px', borderRadius: '4px', border: '1px solid ' + (on === v ? '#9a6bd0' : '#2b3150'),
      background: on === v ? 'rgba(154,107,208,0.16)' : '#181c30', color: on === v ? '#e7b6ff' : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l);
    return h('div', { style: { margin: '10px 0 4px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#9a6bd0', marginBottom: '6px' } }, (d ? 'THIS DOOR' : 'NEW DOORS') + ' \u00b7 REQUIRES KEY'),
      h('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '6px' } },
        btn(true, '\u26b7 KEY', 'Locked: press E with a key to unlock it (uses the key).'),
        btn(false, 'NO KEY', 'Open from the start: walk in or press E to go through.')));
  }
  bsSelDoor() {"""

SELF_TEST = r"""      // Build 181: doors without REQUIRES KEY start open and are free; locked ones still need a key.
      {
        const keep = { d: this.runDoors, k: this.keyCount, p: this.player };
        let r = [];
        try {
          r.push(this.bsRunDoor({ cx: 1, cy: 1, key: false }).opened === true, this.bsRunDoor({ cx: 1, cy: 1 }).opened === false);
          this.player = { px: 32, py: 64 }; this.keyCount = 0; this.runDoors = [this.bsRunDoor({ cx: 1, cy: 1 })];
          this.tryOpenDoor(0); r.push(this.runDoors[0].opened === false);
          this.keyCount = 1; this.tryOpenDoor(0); r.push(this.runDoors[0].opened === true && this.keyCount === 0);
          r.push(!!this.bsDoorKeyEl());
        } finally { this.runDoors = keep.d; this.keyCount = keep.k; this.player = keep.p; }
        ok('doors: NO KEY starts open, KEY stays locked without a key, opens with one (key used), panel renders', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.73', color: '#9a6bd0', rows: [
          ['Doors: REQUIRES KEY', 'Each door can need a key (as before) or not. NO KEY doors are open from the start \u2014 walk in or press E to go through. Set it in the door panel: for the selected door, or for new doors.']
        ] },
"""

DOORS_OLD = "this.runDoors = ents.filter(e => e.type === 'door').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, opened: false, to: e.to, w: Math.max(1, e.w || 1), h: Math.max(1, e.h || 1), label: e.label || '', lcol: e.lcol || '' }));"
DOORS_NEW = "this.runDoors = ents.filter(e => e.type === 'door').map(e => this.bsRunDoor(e));"

PATCHES = [
    ("  bsSelDoor() {", CODE),
    # E on a free door goes through it.
    ("      if (dr.opened || used) return;\n      if (this.footHypot(dr, this.player.px + 16, this.player.py + 16) < 44) {\n        used = true;\n",
     "      if ((dr.opened && !dr.free) || used) return;\n      if (this.footHypot(dr, this.player.px + 16, this.player.py + 16) < 44) {\n        used = true;\n"
     "        if (dr.free) { this.enterRoom(this.resolveDoorTarget(dr.to)); return; }\n"),
    # Free doors still show their room-name pill.
    ("        if (o.opened) return;\n", "        if (o.opened && !o.free) return;\n"),
    # New doors take the brush setting.
    ("    if (type === 'door') extra = { to: this.state.doorTarget };",
     "    if (type === 'door') extra = this.state.doorNeedKey === false ? { to: this.state.doorTarget, key: false } : { to: this.state.doorTarget };"),
    # Panel.
    ("      bsDoorLabelEl:", "      bsDoorKeyEl: this.bsMenuSafe('door key', () => this.bsDoorKeyEl()),\n      bsDoorLabelEl:"),
    ("                {{ bsDoorLabelEl }}\n", "                {{ bsDoorKeyEl }}\n                {{ bsDoorLabelEl }}\n"),
]

MULTI = [(DOORS_OLD, DOORS_NEW, 3)]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 181 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.72'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.72'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 180 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 181 bundle")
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
