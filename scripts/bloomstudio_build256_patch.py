"""Patch the spiralside.com BloomStudio bundle from build 255 to build 256: DELETE ROOM.

  Map tool > under + ADD ROOM: a red DELETE ROOM button removes the room being edited (after a confirm).
  Everything that points at rooms by number is fixed up so nothing ends up pointing at the wrong room:
    - doors with a numbered target (a door into the deleted room becomes a plain NEXT door),
    - teleporters with a target room (cleared if it was the deleted room),
    - Logic GO TO ROOM actions (an action into the deleted room is removed),
    - pause / title MENU buttons that go to a room,
    - Settings > Play starts in (back to Current room if it was this one),
    - the hidden per-room tile backups used by room resizing.
  NEXT / PREV doors keep meaning the neighbouring room. The last room can not be deleted, nor while playing.
  The pure remap is bsRoomDelData (self-tested); bsRoomDelete runs it on the live project and saves.

Usage (Git Bash):
  python scripts/bloomstudio_build256_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.29.0", "2.29.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "255", "256"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: delete room 1 of 4 and check every kind of room number.
SELF_TEST = r"""      // Build 256: delete a room, renumber everything that points at rooms.
      {
        const mk = (n, ents) => ({ name: n, cols: 2, rows: 2, tiles: [0, 0, 0, 0], entities: ents || [] });
        const d = this.bsRoomDelData({
          rooms: [mk('A', [{ type: 'door', to: 1 }, { type: 'door', to: 3 }, { type: 'door', to: 'prev' }]), mk('B'), mk('C', [{ type: 'tele', room: 1 }, { type: 'tele', room: 3 }]), mk('D')],
          rules: [{ id: 'r', then: [{ do: 'goto_room', val: '1' }, { do: 'goto_room', val: '2' }, { do: 'message', text: 'x' }] }],
          menuDesign: { items: [{ action: 'room', arg: 3 }, { action: 'room', arg: 1 }] },
          settings: { startRoom: 1 }, tileBackups: { 0: 'a', 1: 'b', 2: 'c' }
        }, 1);
        const A = d.rooms[0].entities, C = d.rooms[1].entities;
        const r = [d.rooms.map(x => x.name).join('') === 'ACD', A[0].to === undefined, A[1].to === 2, A[2].to === 'prev',
          C[0].room === undefined, C[1].room === 2, d.rules[0].then.length === 2 && d.rules[0].then[0].val === '1' && d.rules[0].then[1].do === 'message',
          d.menuDesign.items[0].arg === 2 && d.menuDesign.items[1].arg == null, d.settings.startRoom === 'current',
          d.tileBackups[0] === 'a' && d.tileBackups[1] === 'c' && d.tileBackups[2] === undefined];
        ok('delete room renumbers doors, teleporters, logic, menu, start room', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.29.1', color: '#d85cff', rows: [
          ['Delete a room', 'Map tool \u203a DELETE ROOM (under + ADD ROOM) removes the room you are editing. Doors, teleporters, GO TO ROOM logic, menu buttons and the start room that pointed at later rooms are renumbered; anything that pointed at the deleted room is cleared. NEXT / PREV doors keep going to the neighbouring room.']
        ] },
"""

NEW_METHODS = r"""  // ---- Build 256: delete a room ----
  bsRoomDelData(d, k) {
    // Pure: the project pieces after deleting room k. Room numbers above k move down one; k itself is cleared.
    const mapI = (j) => { const n = Number(j); if (j == null || j === '' || isNaN(n)) return j; return n === k ? null : (n > k ? n - 1 : n); };
    const rooms = (d.rooms || []).filter((_, i) => i !== k).map(r => {
      if (!r || !Array.isArray(r.entities)) return r;
      let changed = false;
      const ents = r.entities.map(e => {
        if (!e) return e;
        if (e.type === 'door' && e.to != null && e.to !== 'prev' && e.to !== 'next' && e.to !== '' && !isNaN(Number(e.to))) {
          const m = mapI(e.to), o = Object.assign({}, e); changed = true;
          if (m == null) delete o.to; else o.to = typeof e.to === 'number' ? m : String(m);
          return o;
        }
        if (e.type === 'tele' && typeof e.room === 'number') {
          const m = mapI(e.room), o = Object.assign({}, e); changed = true;
          if (m == null) delete o.room; else o.room = m;
          return o;
        }
        return e;
      });
      return changed ? Object.assign({}, r, { entities: ents }) : r;
    });
    const rules = (d.rules || []).map(rule => {
      if (!rule || !Array.isArray(rule.then)) return rule;
      const then = [];
      rule.then.forEach(a => {
        if (a && a.do === 'goto_room') { const m = mapI(a.val); if (m == null) return; then.push(Object.assign({}, a, { val: typeof a.val === 'number' ? m : String(m) })); }
        else then.push(a);
      });
      return Object.assign({}, rule, { then: then });
    });
    let menuDesign = d.menuDesign;
    if (menuDesign && Array.isArray(menuDesign.items)) menuDesign = Object.assign({}, menuDesign, { items: menuDesign.items.map(it => (it && typeof it.arg === 'number') ? Object.assign({}, it, { arg: mapI(it.arg) }) : it) });
    let settings = d.settings;
    if (settings && typeof settings.startRoom === 'number') { const m = mapI(settings.startRoom); settings = Object.assign({}, settings, { startRoom: m == null ? 'current' : m }); }
    const tileBackups = {};
    Object.keys(d.tileBackups || {}).forEach(key => { const m = mapI(Number(key)); if (m != null) tileBackups[m] = d.tileBackups[key]; });
    return { rooms: rooms, rules: rules, menuDesign: menuDesign, settings: settings, tileBackups: tileBackups };
  }
  bsRoomDelete() {
    // DELETE ROOM: remove the room being edited (asks first), renumber what points at rooms, save.
    const s = this.state, n = (s.rooms || []).length, k = s.roomIndex;
    if (s.running) { this.log('Stop the game first to delete a room.', '#ff9d5c'); return; }
    if (n <= 1) { this.log('A project needs at least one room \u2014 add another before deleting this one.', '#ff9d5c'); return; }
    const nm = (s.rooms[k] && s.rooms[k].name) || ('room ' + (k + 1));
    if (!window.confirm('Delete room ' + (k + 1) + ' \u201c' + nm + '\u201d?\n\nIts tiles, things and settings are removed. Doors, teleporters, logic and menu buttons that pointed at later rooms are renumbered; ones that pointed here are cleared.\n\n(You can get it back with RESTORE AUTO-BACKUP if you change your mind.)')) return;
    const rooms0 = this.syncCurrentRoom();
    const d = this.bsRoomDelData({ rooms: rooms0, rules: s.rules, menuDesign: s.menuDesign, settings: s.settings, tileBackups: s.tileBackups }, k);
    const ni = Math.min(k, d.rooms.length - 1);
    this.loadRoomData(d.rooms, ni);
    const patch = { rules: d.rules, tileBackups: d.tileBackups, bsDoorSel: null };
    if (d.menuDesign !== undefined) patch.menuDesign = d.menuDesign;
    if (d.settings !== undefined) patch.settings = d.settings;
    this.setState(patch, () => this.saveState());
    this.log('Deleted \u201c' + nm + '\u201d \u00b7 ' + d.rooms.length + ' rooms left \u00b7 now editing ' + (d.rooms[ni].name || 'room ' + (ni + 1)), '#ff6f91');
  }
"""

PATCHES = [
    # 1. The button under + ADD ROOM in the Map tool.
    ('            <button onclick="{{ addRoom }}" style="width:100%;padding:8px;margin-bottom:16px;border:1px solid #59e391;border-radius:3px;background:rgba(89,227,145,0.1);color:#59e391;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">+ ADD ROOM</button>\n',
     '            <button onclick="{{ addRoom }}" style="width:100%;padding:8px;margin-bottom:6px;border:1px solid #59e391;border-radius:3px;background:rgba(89,227,145,0.1);color:#59e391;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">+ ADD ROOM</button>\n'
     '            <button onclick="{{ deleteRoom }}" title="Remove the room you are editing (asks first). Doors, teleporters, logic and menu buttons are renumbered." style="width:100%;padding:7px;margin-bottom:16px;border:1px solid #ff6f91;border-radius:3px;background:rgba(255,111,145,0.08);color:#ff6f91;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit">{{ deleteRoomLabel }}</button>\n'),
    # 2. Handler + label.
    ("      addRoom: () => this.addRoom(),\n",
     "      addRoom: () => this.addRoom(),\n"
     "      deleteRoom: () => this.bsRoomDelete(),   // build 256\n"
     "      deleteRoomLabel: '\\u2715 DELETE ROOM \\u00b7 ' + String((s.rooms[s.roomIndex] || {}).name || ('room ' + (s.roomIndex + 1))).toUpperCase(),\n"),
    # 3. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 256 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 246 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 247 bundle")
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
