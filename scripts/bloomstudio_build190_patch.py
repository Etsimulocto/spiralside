"""Patch the spiralside.com BloomStudio bundle from build 189 to build 190: teleports can go to another room.

  Before: a pad only left its room when it had NO partner on its channel in this room, and then it
  went to whichever later room happened to have one - there was no way to choose. The World Map and
  the GAME REPORT ignored teleports entirely.

  Now:
  * Map > Teleport brush > NEW PAD - GOES TO: THIS ROOM (as before) or any other room. Clicking a
    placed pad applies channel + way + goes-to, like channel and way already did.
  * In play a GOES TO pad takes you to that room: onto its pad on the same channel (one that isn't
    ENTRY-only), else any pad there, else its Spawn flag. You arrive standing on the pad without
    bouncing back. Pads left on THIS ROOM work exactly as before.
  * The editor tags each GOES TO pad with its target room (like door tags).
  * World Map (Map tool and pause map) draws GOES TO pads as room links; the GAME REPORT counts them
    when it checks which rooms can be reached.
  * The pet stays in its room on a GOES TO pad (it catches up when you change rooms).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build190_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.81", "2.10.82"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "189", "190"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Teleports between rooms (build 190) ----
  bsTeleRoomOk(room, from) {
    // A GOES TO room index that points at a real room other than this one.
    const rooms = this.state.rooms || [];
    return typeof room === 'number' && room >= 0 && room < rooms.length && room !== from;
  }
  bsTeleToRoom(standing, t) {
    // Step on a GOES TO pad: enter that room and land on its matching pad (or its Spawn flag).
    const ri = standing.room, rooms = this.state.rooms || [], ch = standing.ch || 0;
    const pads = (rooms[ri].entities || []).filter(e => e && e.type === 'tele');
    const ent = pads.find(e => (e.ch || 0) === ch && e.way !== 'in') || pads.find(e => e.way !== 'in') || pads[0] || null;
    standing.hot = true;
    this._teleCd = t + 700;
    this.enterRoom(ri);
    if (ent) {
      this.player.px = ent.cx * 32; this.player.py = ent.cy * 32;
      (this.runTeles || []).forEach(tp => { tp.hot = tp.cx === ent.cx && tp.cy === ent.cy; });
    } else {
      const sp = (this.runSpawns || [])[0];
      if (sp) { this.player.px = sp.cx * 32; this.player.py = sp.cy * 32; }
      else if (this.bsSafeStart) this.bsSafeStart(rooms[ri]);
    }
    this._vy = 0;
    this.sfx('key');
    this.log('Zap! Teleported to ' + (rooms[ri].name || 'room ' + (ri + 1)) + ' \u2299', '#37d0ff');
    this.updateCamera();
    this.fireEvent('use_teleport');
  }
  bsTeleRoomEl() {
    // Map > Teleport brush: GOES TO for new pads (and pads you click).
    const h = React.createElement, s = this.state, cur = s.teleRoom, rooms = s.rooms || [];
    const opts = [[null, 'THIS ROOM']].concat(rooms.map((r, i) => [i, (r.name || 'Room ' + (i + 1))]).filter(o => o[0] !== s.roomIndex));
    return h('div', { style: { marginTop: '10px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#37d0ff', marginBottom: '7px' } }, 'NEW PAD \u00b7 GOES TO'),
      h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px' } }, opts.map(([k, l]) => {
        const sel = (k === null) ? !this.bsTeleRoomOk(cur, s.roomIndex) : cur === k;
        return h('button', { key: String(k), onClick: () => { this.setState({ teleRoom: k }); this.log('New teleport pads \u2192 ' + l, '#37d0ff'); },
          style: { padding: '6px 9px', borderRadius: '4px', border: '1px solid ' + (sel ? '#37d0ff' : '#2b3150'), background: sel ? 'rgba(55,208,255,0.12)' : '#181c30',
            color: sel ? '#8fe9ff' : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l);
      })),
      h('div', { style: { fontSize: '8px', color: '#5b6079', marginTop: '6px', lineHeight: 1.5 } },
        'THIS ROOM: hop to a pad of the same channel here. Another room: land on its pad of the same channel (or its Spawn flag). Click a placed pad to give it this.'));
  }
  bsTeleTags(layers) {
    // Map editor: a cyan tag over every GOES TO pad naming its room.
    const s = this.state, rooms = s.rooms || [];
    (s.entities || []).filter(e => e.type === 'tele' && this.bsTeleRoomOk(e.room, s.roomIndex) && e.cx < s.cols && e.cy < s.rows).forEach((e, i) => {
      layers.push(React.createElement('div', { key: 'bstele' + i, style: { position: 'absolute', left: 0, top: 0, transform: 'translate(' + (e.cx * 32) + 'px,' + (e.cy * 32 - 13) + 'px)',
        maxWidth: '96px', padding: '1px 4px', borderRadius: '3px', background: 'rgba(11,14,26,0.85)', border: '1px solid #1e4a5a', color: '#8fe9ff', fontSize: '8px', lineHeight: '10px',
        whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', pointerEvents: 'none', zIndex: 30 } }, '\u2192 ' + (rooms[e.room].name || 'room ' + (e.room + 1))));
    });
  }
  bsTeleWayEl() {"""

SELF_TEST = r"""      // Build 190: a GOES TO pad takes you to its room and lands on the matching pad.
      {
        const keep = { t: this.runTeles, p: this.player, cd: this._teleCd, er: this.enterRoom, rooms: this.state.rooms, ri: this.state.roomIndex };
        let r = [];
        try {
          let entered = -1;
          this.state.rooms = [{ name: 'A', entities: [] }, { name: 'B', entities: [{ type: 'tele', cx: 7, cy: 4, ch: 1, way: 'in' }, { type: 'tele', cx: 2, cy: 3, ch: 1 }] }];
          this.state.roomIndex = 0;
          this.enterRoom = (i) => { entered = i; this.runTeles = []; };
          this.player = { px: 32, py: 32 }; this._teleCd = 0;
          this.runTeles = [{ cx: 1, cy: 1, ch: 1, way: 'both', room: 1, hot: false }];
          this.checkTeleports(100000);
          r = [entered === 1, this.player.px === 64 && this.player.py === 96, this.bsTeleRoomOk(1, 0) && !this.bsTeleRoomOk(0, 0)];
        } finally { this.runTeles = keep.t; this.player = keep.p; this._teleCd = keep.cd; this.enterRoom = keep.er; this.state.rooms = keep.rooms; this.state.roomIndex = keep.ri; }
        ok('teleport GOES TO: enters the room and lands on its non-ENTRY pad', JSON.stringify(r) === '[true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.82', color: '#37d0ff', rows: [
          ['Teleport to another room', 'Map \u203a Teleport \u203a GOES TO: THIS ROOM or any other room. You land on that room\u2019s pad of the same channel (or its Spawn flag). Click a placed pad to give it the setting.'],
          ['Shown everywhere', 'GOES TO pads get a \u2192 room tag in the editor, draw as links on the World Map, and count in the GAME REPORT\u2019s reachable-rooms check.']
        ] },
"""

PATCHES = [
    ("  bsTeleWayEl() {", CODE),
    # Play: a GOES TO pad (not EXIT-only) sends you to its room.
    ("    if (standing.way === 'out') { standing.hot = true; return; }\n",
     "    if (standing.way === 'out') { standing.hot = true; return; }\n"
     "    if (this.bsTeleRoomOk(standing.room, this.state.roomIndex)) { this.bsTeleToRoom(standing, t); return; }\n"),
    # Editor: placing and clicking carry GOES TO.
    ("    if (type === 'tele') extra = { ch: this.state.teleChannel || 0, way: this.state.teleWay || 'both' };",
     "    if (type === 'tele') extra = Object.assign({ ch: this.state.teleChannel || 0, way: this.state.teleWay || 'both' }, this.bsTeleRoomOk(this.state.teleRoom, this.state.roomIndex) ? { room: this.state.teleRoom } : {});"),
    ("    if (tp) { const ch = this.state.teleChannel || 0, way = this.state.teleWay || 'both';",
     "    if (tp) { const ch = this.state.teleChannel || 0, way = this.state.teleWay || 'both', gr = this.bsTeleRoomOk(this.state.teleRoom, this.state.roomIndex) ? this.state.teleRoom : null;"),
    ("Object.assign({}, e, { ch: ch, way: way }) : e) })); setTimeout(() => this.saveState(), 0);",
     "Object.assign({}, e, { ch: ch, way: way, room: gr }) : e) })); setTimeout(() => this.saveState(), 0); if (gr !== null) this.log('Teleport @ (' + cx + ', ' + cy + ') goes to ' + ((this.state.rooms[gr] || {}).name || 'room ' + (gr + 1)), '#37d0ff');"),
    # Inspector: GOES TO under WAY.
    ("                {{ teleWayEl }}\n", "                {{ teleWayEl }}\n                {{ teleRoomEl }}\n"),
    ("      teleWayEl: this.bsMenuSafe('tele way', () => this.bsTeleWayEl()),",
     "      teleWayEl: this.bsMenuSafe('tele way', () => this.bsTeleWayEl()),\n      teleRoomEl: this.bsMenuSafe('tele room', () => this.bsTeleRoomEl()),"),
    # Editor tags after the door tags.
    (" + this.bsDoorLabel(e.to)));\n    });\n  }", " + this.bsDoorLabel(e.to)));\n    });\n    this.bsTeleTags(layers);\n  }"),
    # Pet: never uses a GOES TO pad (stays in its room).
    ("    if (this._petTeleOn === pad || pad.way === 'out') { this._petTeleOn = pad; return; }",
     "    if (this._petTeleOn === pad || pad.way === 'out' || this.bsTeleRoomOk(pad.room, this.state.roomIndex)) { this._petTeleOn = pad; return; }"),
    # GAME REPORT: GOES TO pads are links too.
    ("        if (e.type === 'door') { if (e.key !== false) doors++; const j = resolve(i, e.to); doorTo.push(j); if (j !== i) adj[i].push(j); }\n",
     "        if (e.type === 'door') { if (e.key !== false) doors++; const j = resolve(i, e.to); doorTo.push(j); if (j !== i) adj[i].push(j); }\n"
     "        if (e.type === 'tele' && e.way !== 'out' && typeof e.room === 'number' && e.room !== i && rooms[e.room]) adj[i].push(e.room);\n"),
    ("') by doors.');", "') by doors or teleports.');"),
]

MULTI = [
    # Run records keep the pad's GOES TO room (startPlay, enterRoom, restartRoom).
    ("way: e.way || 'both', hot: false }));", "way: e.way || 'both', room: (typeof e.room === 'number' ? e.room : null), hot: false }));", 3),
    # World Map (Map tool + pause map): GOES TO pads are room links.
    ("""        if (!adj[j].includes(i)) adj[j].push(i);
      });
    });
    const startIdx""", """        if (!adj[j].includes(i)) adj[j].push(i);
      });
      entsOf(i).filter(e => e && e.type === 'tele' && e.way !== 'out' && typeof e.room === 'number' && e.room !== i && e.room >= 0 && e.room < n).forEach(tp => {
        edges.push({ from: i, to: tp.room, tele: true });
        if (!adj[i].includes(tp.room)) adj[i].push(tp.room);
        if (!adj[tp.room].includes(i)) adj[tp.room].push(i);
      });
    });
    const startIdx""", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 190 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.81'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.81'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 189 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 190 bundle")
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
