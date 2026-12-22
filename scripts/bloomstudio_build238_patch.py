"""Patch the spiralside.com BloomStudio bundle from build 237 to build 238: MY FLOORS save slots.

  Map > BACKGROUND > RANDOM gets a MY FLOORS box under MATERIALS:
  * + SAVE THIS FLOOR keeps the room's floor (every slider, the pattern seed and any flow) in a slot.
  * Click a slot to put that floor on the room you are in. Up to 12 slots, saved with the project
    (backups / cloud saves / imports carry them).
  * Each slot shows a small picture of the floor, a name you can change (pencil), an overwrite button
    (saves the current room's floor over that slot) and a delete button.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build238_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.17.0", "2.17.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "237", "238"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# New component methods, inserted just before bsBgMatUI().
# ---------------------------------------------------------------------------------------------
CODE = r"""  // Build 238: MY FLOORS - saved RANDOM floors, kept with the project in state.bgFloors.
  BG_FLOOR_MAX = 12;
  bsBgFloorMake(r, list) {
    // A new slot from room r: its generator settings (with seed) and its flow if it has one.
    const used = {}; (list || []).forEach(f => { used[f.name] = 1; });
    let n = (list || []).length + 1; while (used['Floor ' + n]) n++;
    const f = { id: 'fl' + Date.now().toString(36) + Math.floor(Math.random() * 1e4).toString(36), name: 'Floor ' + n, cfg: this.bgRandCfg(r) };
    if (this.bsBgMoving(r)) f.move = Object.assign({}, r.bgMove);
    return f;
  }
  bsBgFloorSave(overId) {
    // + SAVE THIS FLOOR (overId empty) or overwrite one slot with the current room's floor.
    let msg = '';
    this.setState(s => {
      const list = (s.bgFloors || []).slice(), r = (s.rooms || [])[s.roomIndex] || {};
      if (overId) {
        const i = list.findIndex(f => f.id === overId); if (i < 0) return null;
        const f = this.bsBgFloorMake(r, list); list[i] = Object.assign({}, f, { id: list[i].id, name: list[i].name }); msg = list[i].name + ' updated';
      } else {
        if (list.length >= this.BG_FLOOR_MAX) { msg = 'All ' + this.BG_FLOOR_MAX + ' floor slots are full \u2014 delete one first'; return null; }
        const f = this.bsBgFloorMake(r, list); list.push(f); msg = f.name + ' saved';
      }
      return { bgFloors: list };
    });
    setTimeout(() => { this.saveState(); if (msg) this.log(msg, '#d85cff'); }, 50);
  }
  bsBgFloorApply(id) {
    // Click a slot: this room gets that floor (and its flow, when the slot has one).
    const f = (this.state.bgFloors || []).find(x => x.id === id); if (!f) return;
    this.setState(s => {
      const rooms = s.rooms.slice(), r = rooms[s.roomIndex] || {};
      const nr = Object.assign({}, r, { bg: 'random', bgRand: Object.assign({}, this.BG_RAND_DEF, f.cfg || {}) });
      if (f.move) nr.bgMove = Object.assign({}, f.move);
      rooms[s.roomIndex] = nr; return { rooms: rooms };
    });
    clearTimeout(this._bgRndT); this._bgRndT = setTimeout(() => { this.saveState(); this.log('Background \u2192 ' + f.name, '#d85cff'); }, 300);
  }
  bsBgFloorDel(id) {
    const f = (this.state.bgFloors || []).find(x => x.id === id); if (!f) return;
    if (!window.confirm('Delete the saved floor "' + f.name + '"? Rooms already using it keep their floor.')) return;
    this.setState(s => ({ bgFloors: (s.bgFloors || []).filter(x => x.id !== id) }));
    setTimeout(() => this.saveState(), 50);
  }
  bsBgFloorRename(id, name) {
    name = String(name || '').trim().slice(0, 24);
    this._bgFlRen = null;
    if (!name) { this.forceUpdate(); return; }
    this.setState(s => ({ bgFloors: (s.bgFloors || []).map(x => x.id === id ? Object.assign({}, x, { name: name }) : x) }));
    setTimeout(() => this.saveState(), 50);
  }
  bsBgFloorThumb(cfg) {
    // Small picture of a saved floor (6 x 4 map tiles), cached on its own so room redraws don't flush it.
    const key = JSON.stringify(cfg || {});
    this._bgThumbs = this._bgThumbs || {};
    if (!this._bgThumbs[key]) {
      try { this._bgThumbs[key] = this.randBgURL(cfg, 6, 4); } catch (e) { this._bgThumbs[key] = ''; }
      if (Object.keys(this._bgThumbs).length > 40) { const k = this._bgThumbs[key]; this._bgThumbs = {}; this._bgThumbs[key] = k; }
    }
    return this._bgThumbs[key];
  }
  bsBgFloorsUI() {
    // MY FLOORS box (RANDOM panel, under MATERIALS).
    const h = React.createElement, list = this.state.bgFloors || [], full = list.length >= this.BG_FLOOR_MAX;
    const ib = (txt, title, fn, col) => h('button', { type: 'button', title: title, onClick: (e) => { e.stopPropagation(); fn(); },
      style: { padding: '0 3px', border: 0, background: 'transparent', color: col, cursor: 'pointer', fontSize: '10px', lineHeight: 1, fontFamily: 'inherit' } }, txt);
    return h('div', { 'data-bg-floors': '1', 'data-secskip': '1', style: { marginBottom: '4px', paddingTop: '6px', borderTop: '1px solid #2b3150' } },
      h('div', { style: { display: 'flex', alignItems: 'center', marginBottom: '6px' } },
        h('span', { style: { flex: 1, fontSize: '8px', letterSpacing: '2px', color: '#d85cff' } }, 'MY FLOORS \u00b7 ' + list.length + ' / ' + this.BG_FLOOR_MAX),
        h('button', { type: 'button', 'data-bg-floor-save': '1', disabled: full, onClick: () => this.bsBgFloorSave(), title: full ? 'All slots are full \u2014 delete one first' : 'Keep this room\u2019s floor in a slot (sliders, pattern and flow)',
          style: { padding: '4px 7px', border: '1px solid ' + (full ? '#3a3f5c' : '#7ee0a5'), borderRadius: '3px', background: full ? 'transparent' : 'rgba(126,224,165,0.1)', color: full ? '#3a3f5c' : '#7ee0a5', fontSize: '8px', letterSpacing: '1px', cursor: full ? 'default' : 'pointer', fontFamily: 'inherit' } }, '+ SAVE THIS FLOOR')),
      list.length ? h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(2,1fr)', gap: '5px' } }, list.map(f => {
        const ren = this._bgFlRen === f.id, url = this.bsBgFloorThumb(f.cfg);
        return h('div', { key: f.id, 'data-bg-floor': f.id, onClick: () => { if (!ren) this.bsBgFloorApply(f.id); }, title: 'Put ' + f.name + ' on this room',
          style: { border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', cursor: 'pointer', overflow: 'hidden', minWidth: 0 } },
          h('div', { style: { height: '34px', backgroundImage: url ? 'url(' + url + ')' : 'none', backgroundSize: '100% 100%', imageRendering: 'pixelated', position: 'relative' } },
            f.move ? h('span', { title: 'Flows', style: { position: 'absolute', right: '3px', top: '2px', fontSize: '9px', color: '#fff', textShadow: '0 0 3px #000' } }, '\u21c4') : null),
          h('div', { style: { display: 'flex', alignItems: 'center', padding: '3px 2px 3px 5px', gap: '1px' } },
            ren ? h('input', { autoFocus: true, defaultValue: f.name, maxLength: 24, onClick: (e) => e.stopPropagation(),
                onKeyDown: (e) => { if (e.key === 'Enter') e.target.blur(); else if (e.key === 'Escape') { this._bgFlRen = null; this.forceUpdate(); } },
                onBlur: (e) => { if (this._bgFlRen === f.id) this.bsBgFloorRename(f.id, e.target.value); },
                style: { flex: 1, minWidth: 0, fontSize: '8px', padding: '1px 3px', border: '1px solid #d85cff', borderRadius: '2px', background: '#12152a', color: '#e7e2f5', fontFamily: 'inherit' } })
              : h('span', { style: { flex: 1, minWidth: 0, fontSize: '8px', letterSpacing: '0.5px', color: '#cfd2e6', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' } }, f.name),
            ib('\u270e', 'Rename', () => { this._bgFlRen = f.id; this.forceUpdate(); }, '#9aa0c4'),
            ib('\u2913', 'Save this room\u2019s floor over ' + f.name, () => this.bsBgFloorSave(f.id), '#f8d66d'),
            ib('\u2715', 'Delete ' + f.name, () => this.bsBgFloorDel(f.id), '#ff6b8a')));
      })) : h('div', { style: { fontSize: '8px', color: '#7a7f9c', lineHeight: 1.5 } }, 'Tune a floor you like, then + SAVE THIS FLOOR. Click a saved floor to use it in any room.'));
  }
"""

SELF_TEST = r"""      // Build 238: MY FLOORS slots keep the room's settings + flow and draw a thumbnail.
      {
        const room = { bg: 'random', bgRand: { tiles: 60, bevel: 40, seed: 11 }, bgMove: { x: 5, y: 0 } };
        const f = this.bsBgFloorMake(room, [{ name: 'Floor 1' }]);
        const r = [f.name === 'Floor 2', f.cfg.tiles === 60 && f.cfg.seed === 11 && f.cfg.h === this.BG_RAND_DEF.h, !!f.move && f.move.x === 5,
          !this.bsBgFloorMake({ bg: 'random' }, []).move, String(this.bsBgFloorThumb(f.cfg)).indexOf('data:image') === 0,
          this.BG_FLOOR_MAX === 12, typeof this.bsBgFloorsUI() === 'object'];
        ok('my floors: save slot keeps settings, flow and thumbnail', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.17.1', color: '#d85cff', rows: [
          ['My floors', 'Map \u203a BACKGROUND \u203a RANDOM has MY FLOORS: + SAVE THIS FLOOR keeps every slider, the pattern and any flow. Click a saved floor to put it on any room. Up to 12, saved with the project \u2014 rename, overwrite or delete each one.']
        ] },
"""

PATCHES = [
    # methods before the MATERIALS UI
    ("  bsBgMatUI() {\n    // MATERIALS buttons at the top of the RANDOM panel.\n",
     CODE + "  bsBgMatUI() {\n    // MATERIALS buttons at the top of the RANDOM panel.\n"),
    # template: the box under MATERIALS
    ("                  {{ bgMatEl }}\n", "                  {{ bgMatEl }}\n                  {{ bgFloorsEl }}\n"),
    # template value
    ("      bgMatEl: this.bsBgMatUI(),\n", "      bgMatEl: this.bsBgMatUI(),\n      bgFloorsEl: this.bsBgFloorsUI(),\n"),
    # project keys: saved / restored with the project
    ("'capeFall','capeTime','gearTune','powerTune',", "'capeFall','capeTime','gearTune','powerTune','bgFloors',"),
    ("      powerTune: this.state.powerTune || null,\n", "      powerTune: this.state.powerTune || null,\n      bgFloors: this.state.bgFloors || [],\n"),
    ("          if (d.powerTune && typeof d.powerTune === 'object') next.powerTune = d.powerTune;\n",
     "          if (d.powerTune && typeof d.powerTune === 'object') next.powerTune = d.powerTune;\n"
     "          if (Array.isArray(d.bgFloors)) next.bgFloors = d.bgFloors.filter(f => f && f.cfg && typeof f.cfg === 'object').slice(0, 12);\n"),
    # manual row
    ("          ['Floor maker', 'BACKGROUND \\u203a RANDOM makes floors:",
     "          ['My floors', 'Under MATERIALS: + SAVE THIS FLOOR keeps the room\\u2019s floor (sliders, pattern, flow) in a slot; click a slot to put it on any room. 12 slots, saved with the project. \\u270e rename \\u00b7 \\u2913 save over \\u00b7 \\u2715 delete.'],\n"
     "          ['Floor maker', 'BACKGROUND \\u203a RANDOM makes floors:"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 238 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.17.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.17.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 237 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 238 bundle")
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
