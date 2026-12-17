"""Patch the spiralside.com BloomStudio bundle from build 154 to build 155: the cleanup pass and
the map nice-to-haves.

  Map
  * WORLD map thumbnails use the real tile art (like the ROOM map), when SPRITES is on.
  * Marks without a mouse, in the pause menu:
      keyboard  M = drop / lift a mark where you stand   N = next mark   V = ROOM / WORLD
      gamepad   Y = drop / lift a mark where you stand   X = next mark   L1 / R1 = ROOM / WORLD
    plus a "+ HERE" button beside the marks. The map shows the keys under the marks.
  * Logic (THEN, WORLD group):
      Mark the map where the player stands  (pick the mark)
      Mark a thing on the map               (pick the thing - any room; quest targets!)
      Clear the map marks in this room
  Cleanup
  * "the dog" in Logic now says your pet's type: REQUIRES "the dragon is here", the WHO box
    "P2 - THE DRAGON", the rule sentence and the hover tips.
  * Removed leftovers: a repeated reset line (x3) at the start of each run, and an unreachable
    duplicate "kills" readout.
  * The self-test's deliberate crash-guard check no longer prints a red error in the console.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build155_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.46", "2.10.47"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "154", "155"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# New helpers (inserted before bsMapDrawWorld).
HELPERS = r"""  // ---- Map marks without a mouse + Logic marks + pet naming (build 155) ----
  BS_MAP_MARK_NAMES = { star: 'star', bang: '!', ask: '?', x: 'X', heart: 'heart', dot: 'dot' };
  bsPetLow() { return String(this.bsPetType ? this.bsPetType() : 'dog').toLowerCase(); }
  bsMapAddMark(ri, x, y, k) {
    // Put a mark at a cell (never toggles off - Logic uses this).
    const C = this._collected = this._collected || {};
    const all = Object.assign({}, C.__marks || {}), list = (all[ri] || []).filter(m => !(m.x === x && m.y === y));
    list.push({ x: x, y: y, k: k || 'star' }); all[ri] = list; C.__marks = all;
    this.forceUpdate();
  }
  bsMapMarkHere() {
    // Keyboard M / gamepad Y in the pause menu: drop or lift the chosen mark where you stand.
    if (!this.player || !this.bsMapOpts().marks) return;
    const p = (this._bsDog && this.pet) ? this.pet : this.player;
    const added = this.bsMapMarkAt(this.state.roomIndex, Math.floor((p.px + 16) / 32), Math.floor((p.py + 16) / 32), this.state.bsMapMark || 'star');
    this.setState({ bsMapTab: 'room', bsMapRoom: null });
    return added;
  }
  bsMapNextMark() {
    const M = this.BS_MAP_MARKS, i = M.findIndex(m => m[0] === (this.state.bsMapMark || 'star'));
    this.setState({ bsMapMark: M[(i + 1) % M.length][0] });
    this.bsMenuSound && this.bsMenuSound('move');
  }
  bsMapToggleTab() {
    if (!this.bsMapOpts().world) return;
    this.setState(s => ({ bsMapTab: (s.bsMapTab || 'room') === 'room' ? 'world' : 'room' }));
    this.bsMenuSound && this.bsMenuSound('move');
  }
  bsMapTileUrl(v, k) {
    // A tile's art (or its tile sprite), for map drawing.
    const au = this.tileHasArt(v, k) ? this.tileArtDataURL(v, k) : (this.tileHasArt(v) ? this.tileArtDataURL(v) : null);
    const sp = (this.state.tileSprites || [])[v];
    return au || ((sp != null && this.spriteHasArt(sp)) ? this.spriteDataURL(sp) : null);
  }
"""

# WORLD thumbnails: tile art when SPRITES is on.
WORLD_TILES_OLD = ("        for (let t = 0; t < R.cols * R.rows; t++) { const v = R.tiles[t] || 0; if (!v) continue; ctx.fillStyle = tc[v] || tc[1]; "
                   "ctx.fillRect(ox + (t % R.cols) * k, oy + Math.floor(t / R.cols) * k, Math.ceil(k), Math.ceil(k)); }")
WORLD_TILES_NEW = ("        const tm = {}; ctx.imageSmoothingEnabled = false;\n"
                   "        for (let t = 0; t < R.cols * R.rows; t++) {\n"
                   "          const v = R.tiles[t] || 0, tx = ox + (t % R.cols) * k, ty = oy + Math.floor(t / R.cols) * k, kk = Math.ceil(k);\n"
                   "          const u = o.art !== false && !this.isTri(v) ? (v in tm ? tm[v] : (tm[v] = this.bsMapTileUrl(v, 0))) : null, im = u ? this.bsMapImg(u) : null;\n"
                   "          if (im) { ctx.drawImage(im, tx, ty, kk, kk); continue; }\n"
                   "          if (!v) continue; ctx.fillStyle = tc[v] || tc[1]; ctx.fillRect(tx, ty, kk, kk);\n"
                   "        }")

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Build 155: map marks by key / Logic, pet naming in Logic, cleanup.
      {
        const keep = { col: this._collected, pl: this.player, mk: this.state.bsMapMark };
        this._collected = {}; this.player = { px: 5 * 32, py: 3 * 32 }; this.state.bsMapMark = 'bang';
        const ri = this.state.roomIndex;
        const add1 = this.bsMapMarkHere(), here = this.bsMapMarks(ri).some(m => m.x === 5 && m.y === 3 && m.k === 'bang');
        const lift = this.bsMapMarkHere() === false && !this.bsMapMarks(ri).length;
        this.bsLogicAction({ do: 'map_mark', val: 'ask' }); this.bsLogicAction({ do: 'map_mark', val: 'ask' });
        const logicOne = this.bsMapMarks(ri).length === 1 && this.bsMapMarks(ri)[0].k === 'ask';
        this.bsLogicAction({ do: 'map_mark_thing', target: '1:4,4' });
        const thing = this.bsMapMarks(1).some(m => m.x === 4 && m.y === 4);
        this.bsLogicAction({ do: 'map_clear' });
        const cleared = !this.bsMapMarks(ri).length;
        const petWord = this.reqOptions().some(o => o.label === 'the ' + this.bsPetLow() + ' is here');
        ok('map marks: M drops + lifts where you stand, Logic marks / marks a thing / clears, Logic names the pet',
          add1 && here && lift && logicOne && thing && cleared && petWord && this.bsLogicPickOpts('marks').length === 6, [add1, here, lift, logicOne, thing, cleared, petWord]);
        this._collected = keep.col; this.player = keep.pl; this.state.bsMapMark = keep.mk;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.47', color: '#78a9ff', rows: [
          ['Map marks without a mouse', 'In the pause menu: M (or pad Y) drops or lifts a mark where you stand, N (pad X) picks the next mark, V (pad L1 / R1) flips ROOM / WORLD. There\u2019s a + HERE button too.'],
          ['Logic map marks', 'THEN \u203a WORLD: Mark the map where the player stands, Mark a thing on the map (any room \u2014 point players at a quest target), Clear the map marks in this room.'],
          ['WORLD map art', 'World map rooms are drawn with your real tile art when SPRITES is on.'],
          ['Cleanup', 'Logic says your pet\u2019s type instead of \u201cthe dog\u201d; a few leftover lines removed; the self-test no longer prints a red test error.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    # --- cleanup: repeated reset lines, duplicate readout, quiet self-test ---
    ("    this._petCell = null; this._heroVentCell = null;\n"
     "    this._petCell = null; this._petBallPrev = false; this._heroVentCell = null;\n"
     "    this._petCell = null; this._petBallPrev = false; this._heroVentCell = null;\n",
     "    this._petCell = null; this._petBallPrev = false; this._heroVentCell = null;\n"),
    ("      case 'kills': return (this.runEnemies || []).filter(e => e.dead).length;\n", ""),
    ("        const box = this.bsMenuSafe('test', () => { throw new Error('boom'); });",
     "        this._bsMenuErr = 'test' + 'boom';  // the deliberate test failure is not logged\n"
     "        const box = this.bsMenuSafe('test', () => { throw new Error('boom'); });"),
    # --- pet naming in Logic ---
    ("    if (name === 'pet.here') return 'dog is here';", "    if (name === 'pet.here') return this.bsPetLow() + ' is here';"),
    ("    add('pet.here', '==', 0, 'the dog is here');\n    add('pet.here', '<', 0, 'the dog is NOT here');",
     "    add('pet.here', '==', 0, 'the ' + this.bsPetLow() + ' is here');\n    add('pet.here', '<', 0, 'the ' + this.bsPetLow() + ' is NOT here');"),
    ("    const whoNm = r.who === 'p2' ? 'the dog' : 'the hero';", "    const whoNm = r.who === 'p2' ? 'the ' + this.bsPetLow() : 'the hero';"),
    ("      whoLabel: (curRule && curRule.who === 'p2') ? '\u2611 P2 \u00b7 THE DOG' : '\u2610 P2 \u00b7 THE DOG',\n"
     "      whoNote: (curRule && curRule.who === 'p2') ? 'the dog triggers this' : 'the hero triggers this',",
     "      whoLabel: ((curRule && curRule.who === 'p2') ? '\u2611' : '\u2610') + ' P2 \u00b7 THE ' + this.bsPetLow().toUpperCase(),\n"
     "      whoNote: (curRule && curRule.who === 'p2') ? 'the ' + this.bsPetLow() + ' triggers this' : 'the hero triggers this',"),
    ("Both the hero and the dog can walk into things. Tick this to make the rule listen for the DOG instead of the hero.",
     "Both the hero and the pet can walk into things. Tick this to make the rule listen for the PET (P2) instead of the hero."),
    # --- WORLD thumbnails with tile art ---
    (WORLD_TILES_OLD, WORLD_TILES_NEW),
    ("  bsMapDrawWorld(cv, L, o, preview) {", HELPERS + "  bsMapDrawWorld(cv, L, o, preview) {"),
    # --- Logic: three map actions ---
    ("    { id:'save_game',  label:'Save the game right here', arg:'none', g:'WORLD' },",
     "    { id:'save_game',  label:'Save the game right here', arg:'none', g:'WORLD' },\n"
     "    { id:'map_mark',   label:'Mark the map where the player stands', arg:'pick', pick:'marks', g:'WORLD' },\n"
     "    { id:'map_mark_thing', label:'Mark a thing on the map (\\u2605)', arg:'ent', g:'WORLD' },\n"
     "    { id:'map_clear',  label:'Clear the map marks in this room', arg:'none', g:'WORLD' },"),
    ("    else if (kind === 'gear') out = this.BS_GEAR_LIST.map(p => ({ value: p[0], label: p[1] }));",
     "    else if (kind === 'gear') out = this.BS_GEAR_LIST.map(p => ({ value: p[0], label: p[1] }));\n"
     "    else if (kind === 'marks') out = this.BS_MAP_MARKS.map(m => ({ value: m[0], label: m[1] + ' ' + this.BS_MAP_MARK_NAMES[m[0]] }));"),
    ("      case 'play_as_hero': if (this._bsDog) this.bsToggleDog(); return true;",
     "      case 'play_as_hero': if (this._bsDog) this.bsToggleDog(); return true;\n"
     "      case 'map_mark': { const p = (this._bsDog && this.pet) ? this.pet : this.player; if (p) this.bsMapAddMark(this.state.roomIndex, Math.floor((p.px + 16) / 32), Math.floor((p.py + 16) / 32), v || 'star'); return true; }\n"
     "      case 'map_mark_thing': { const t = this.parseEntKey(a.target || v); if (t) this.bsMapAddMark(t.room, t.cx, t.cy, 'star'); return true; }\n"
     "      case 'map_clear': { const C = this._collected = this._collected || {}; const all = Object.assign({}, C.__marks || {}); delete all[this.state.roomIndex]; C.__marks = all; this.forceUpdate(); return true; }"),
    ("    if (a.do === 'warp_to') return 'warp to ' + this.entLabel(a.target);",
     "    if (a.do === 'warp_to') return 'warp to ' + this.entLabel(a.target);\n"
     "    if (a.do === 'map_mark_thing') return 'mark ' + this.entLabel(a.target) + ' on the map';"),
    # --- keys + pad in the pause menu ---
    ("          else if (key === 'escape' || key === 'p') { e.preventDefault(); if (!e.repeat) this.togglePause(); }\n          return;",
     "          else if (key === 'escape' || key === 'p') { e.preventDefault(); if (!e.repeat) this.togglePause(); }\n"
     "          else if (key === 'm') { e.preventDefault(); if (!e.repeat) this.bsMapMarkHere(); }\n"
     "          else if (key === 'n') { e.preventDefault(); if (!e.repeat) this.bsMapNextMark(); }\n"
     "          else if (key === 'v') { e.preventDefault(); if (!e.repeat) this.bsMapToggleTab(); }\n"
     "          return;"),
    ("        if (!bBack) this._padBackPrev = false;\n      }",
     "        if (!bBack) this._padBackPrev = false;\n"
     "        // Map: Y marks where you stand, X picks the next mark, L1 / R1 flip ROOM / WORLD.\n"
     "        const pY = !!(g0.buttons[3] && g0.buttons[3].pressed), pX = !!(g0.buttons[2] && g0.buttons[2].pressed);\n"
     "        const pL = !!((g0.buttons[4] && g0.buttons[4].pressed) || (g0.buttons[5] && g0.buttons[5].pressed));\n"
     "        if (pY && !this._padMapY) this.bsMapMarkHere(); this._padMapY = pY;\n"
     "        if (pX && !this._padMapX) this.bsMapNextMark(); this._padMapX = pX;\n"
     "        if (pL && !this._padMapL) this.bsMapToggleTab(); this._padMapL = pL;\n"
     "      }"),
    # --- + HERE button and the key hint in the map panel ---
    ("      this.bsMapMarks(ri).length && !preview ? chip('CLEAR', false,",
     "      !preview && ri === s.roomIndex && this.player ? chip('+ HERE', false, () => this.bsMapMarkHere(), 'Drop the chosen mark where you stand (M / pad Y)') : null,\n"
     "      this.bsMapMarks(ri).length && !preview ? chip('CLEAR', false,"),
    (r"    const where = R.name + (ri === s.roomIndex ? ' \u00b7 you are here' : '') + ' \u00b7 ' + R.cols + '\u00d7' + R.rows;",
     r"    const where = R.name + (ri === s.roomIndex ? ' \u00b7 you are here' : '') + ' \u00b7 ' + R.cols + '\u00d7' + R.rows;" "\n"
     r"    const keyHint = canMark ? h('p', { key: 'keys', style: small }, 'M / pad Y mark here \u00b7 N / pad X next mark' + (o.world ? ' \u00b7 V / L1 R1 room \u2194 world' : '')) : null;"),
    ("    return h('div', { style: { flex: '1 1 auto', display: 'flex', flexDirection: 'column', minHeight: 0 } }, tabs, marksRow,",
     "    return h('div', { style: { flex: '1 1 auto', display: 'flex', flexDirection: 'column', minHeight: 0 } }, tabs, marksRow, keyHint,"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 155 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.46'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.46'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 154 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 155 bundle")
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
