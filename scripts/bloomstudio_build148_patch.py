"""Patch the spiralside.com BloomStudio bundle from build 147 to build 148: PERSISTENCE options for
things placed on the map.

Before: some things were always remembered (pickups, chests, doors, bomb walls, boulders,
barricades) and everything else reset every time you entered a room (enemies, gates, gate
switches, push blocks, timer pads ...) with no way to choose.

Now Map -> ENTITIES shows a PERSISTENCE panel for the picked brush:
  DEFAULT        - how it always worked (pickups etc. stay taken; the rest resets).
  RESET          - back to how you placed it every time you enter the room.
  SAVE STATE     - stays how you left it (also after CONTINUE from a save).
  GONE ONCE DONE - once it's done its job it never comes back:
                   pickups collected, enemies defeated, a gate opened, a gate switch flipped
                   (the switch disappears, its gates stay as it left them), a sign read,
                   an NPC talked to (or their quest finished), a timer pad stepped on.
  Scope: ALL ROOMS (a rule for that kind of thing in the whole game) or THIS ROOM ONLY.
  Things that never change (spikes, lamps, ladders, platforms ...) say so.

Covered: coins, keys, hearts, potions, quest items, cards, ammo, missile packs, bombs, power-ups,
weapon / gear pickups, chests, dig spots, doors, missile doors, bomb walls, boulders, barricades,
enemies, gates, gate switches, push blocks, signs, NPCs, timer pads.

  * The memory rides in the same record as collected coins, so it saves with the game file and a
    new game starts fresh. Rules save with the project (persistRules; per-room in the room).
  * Four new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build148_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.39", "2.10.40"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "147", "148"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

PATCHES = [
    # ---------------- apply after the collected record, in all three places ----------------
    ("    this.applyCollected(this.state.roomIndex);", "    this.applyCollected(this.state.roomIndex);\n    this.bsPersistApply(this.state.roomIndex);"),
    ("    this.applyCollected(playIdx);", "    this.applyCollected(playIdx);\n    this.bsPersistApply(playIdx);"),
    ("    this.applyCollected(idx);", "    this.applyCollected(idx);\n    this.bsPersistApply(idx);"),
    # ---------------- remember on leaving a room and when the game saves ----------------
    ("    const r = rooms[idx];\n    this._fogInitRoom = [r, idx];", "    this.bsPersistSave();\n    const r = rooms[idx];\n    this._fogInitRoom = [r, idx];"),
    ("  writeGameSave(st) {\n    try {", "  writeGameSave(st) {\n    this.bsPersistSave();\n    try {"),
    # ---------------- events that change something ----------------
    ("return { px: e.cx * 32, py: e.cy * 32, dx: d.dx, dy: d.dy, turn: 1 + Math.random() * 2,",
     "return { ocx: e.cx, ocy: e.cy, px: e.cx * 32, py: e.cy * 32, dx: d.dx, dy: d.dy, turn: 1 + Math.random() * 2,"),
    ("      en.dead = true; this.sfx('defeat');", "      en.dead = true; this.sfx('defeat');\n      if (en.ocx != null && !en.boss) this.bsPersistNote('slime', en.ocx, en.ocy);"),
    ("    this._gatesOpen[ch] = !this._gatesOpen[ch];\n    this.sfx('key');",
     "    this._gatesOpen[ch] = !this._gatesOpen[ch];\n    this.sfx('key');\n    this.bsPersistGate(ch, sw);"),
    ("          this._gatesOpen[ch] = (a.do === 'open_gate');", "          this._gatesOpen[ch] = (a.do === 'open_gate');\n          this.bsPersistGate(ch, null);"),
    ("  openDialogue(sign) {\n", "  openDialogue(sign) {\n    if (sign && sign.cx != null) this.bsPersistNote(sign.talk === 'npc' ? 'npc' : 'sign', sign.cx, sign.cy);\n"),
    ("        p.armed = false;\n        const rt = this.findTimer(p.timer);", "        p.armed = false;\n        this.bsPersistNote('timerpad', p.cx, p.cy);\n        const rt = this.findTimer(p.timer);"),
    # ---------------- Map panel ----------------
    ('            <sc-if value="{{ showCardBrush }}" hint-placeholder-val="{{ false }}">',
     '            <div>{{ bsPersistUI }}</div>\n            <sc-if value="{{ showCardBrush }}" hint-placeholder-val="{{ false }}">'),
    ("      showCardBrush: mode === 'map' && s.brushKind === 'card',",
     "      showCardBrush: mode === 'map' && s.brushKind === 'card',\n"
     "      bsPersistUI: mode === 'map' && s.brushKind && this.bsPersistIsEntityBrush(s.brushKind) ? this.bsMenuSafe('persistence', () => this.bsPersistUI()) : null,"),
    # ---------------- saving the rules ----------------
    ("'gameCards','cardLook','actorPvLook',", "'gameCards','cardLook','actorPvLook','persistRules',"),
    ("      actorPvLook: this.state.actorPvLook || null,", "      actorPvLook: this.state.actorPvLook || null,\n      persistRules: this.state.persistRules || null,"),
    ("          if (d.actorPvLook && typeof d.actorPvLook === 'object') next.actorPvLook = d.actorPvLook;",
     "          if (d.actorPvLook && typeof d.actorPvLook === 'object') next.actorPvLook = d.actorPvLook;\n"
     "          if (d.persistRules && typeof d.persistRules === 'object') next.persistRules = d.persistRules;"),
]

HELPERS = r"""  // ---- Persistence for placed things (build 148) ----
  // class: collect = remembered by the collected record; enemy / gate / block / talk / pad = new memory.
  BS_PERSIST_TYPES = { coin: 'collect', key: 'collect', heart: 'collect', questitem: 'collect', potion: 'collect', card: 'collect', ammo: 'collect',
    missilepack: 'collect', bomb: 'collect', powerup: 'collect', weapon: 'collect', gear: 'collect', chest: 'collect', digspot: 'collect', door: 'collect',
    missiledoor: 'collect', bombwall: 'collect', boulder: 'collect', barricade: 'collect',
    slime: 'enemy', gate: 'gate', gateswitch: 'gate', pushblock: 'block', sign: 'talk', npc: 'talk', timerpad: 'pad' };
  bsPersistIsEntityBrush(k) {
    // Entity brushes (not tiles / erase / blackout / props drawn as stamps).
    return !!k && ['tile', 'erase', 'eraseEnt', 'fog', 'fill', 'pick', 'decor', 'decorTop', 'var', 'stamp', 'boss'].indexOf(k) < 0 && (this.BS_PERSIST_TYPES[k] || /^[a-z]+$/.test(k));
  }
  bsPersistMode(type, ri) {
    // This room's own choice, else the game-wide rule, else 'default'.
    const s = this.state, room = (s.rooms || [])[ri == null ? s.roomIndex : ri] || {};
    return ((room.persist || {})[type]) || ((s.persistRules || {})[type]) || 'default';
  }
  bsPersistOn(type, ri) { const m = this.bsPersistMode(type, ri); return m === 'keep' || m === 'once'; }
  bsMem() {
    // The memory lives inside the collected record so it saves / loads / resets with it.
    this._collected = this._collected || {};
    if (!this._collected.__mem || typeof this._collected.__mem !== 'object') this._collected.__mem = {};
    return this._collected.__mem;
  }
  bsPersistKey(ri, type, cx, cy) { return ri + ':' + type + ':' + cx + ',' + cy; }
  bsPersistNote(type, cx, cy) {
    // Something was used / defeated / read: remember it when its mode asks for that.
    if (!this.state.running || !this.bsPersistOn(type)) return;
    this.bsMem()[this.bsPersistKey(this.state.roomIndex, type, cx, cy)] = 1;
  }
  bsPersistGate(ch, sw) {
    // A gate channel changed: remember the open state; a GONE ONCE DONE switch disappears.
    if (!this.state.running) return;
    const ri = this.state.roomIndex, open = !!(this._gatesOpen || {})[ch];
    if (this.bsPersistOn('gate') || this.bsPersistOn('gateswitch')) this.bsMem()[ri + ':gatech:' + ch] = open ? 1 : 0;
    if (sw && this.bsPersistMode('gateswitch') === 'once') {
      this.bsMem()[this.bsPersistKey(ri, 'gateswitch', sw.cx, sw.cy)] = 1;
      this.bsMem()[ri + ':gatech:' + ch] = open ? 1 : 0;
      this.runGateSwitches = (this.runGateSwitches || []).filter(x => x !== sw);
    }
    if (open && this.bsPersistMode('gate') === 'once') this.runGates = (this.runGates || []).filter(g => (g.ch || 0) !== ch);
  }
  bsPersistSave() {
    // Leaving a room / saving: remember push block positions for SAVE STATE / GONE ONCE DONE.
    if (!this.state || !this.state.running) return;
    const ri = this.state.roomIndex;
    if (this.bsPersistOn('pushblock', ri)) (this.runPushBlocks || []).forEach(b => { this.bsMem()[this.bsPersistKey(ri, 'pushblock', b.hx, b.hy)] = [b.cx, b.cy]; });
  }
  bsPersistApply(ri) {
    // Entering a room (or starting / respawning): bend its things to their persistence mode.
    const C = this._collected || {}, M = this.bsMem(), mode = t => this.bsPersistMode(t, ri), K = (t, cx, cy) => this.bsPersistKey(ri, t, cx, cy);
    // RESET pickups / chests / doors ...: bring them back and forget them.
    const lists = [['coin', this.runCoins, 'got'], ['key', this.runKeys, 'got'], ['heart', this.runHearts, 'got'], ['questitem', this.runQuestItems, 'got'],
      ['potion', this.runPotions, 'got'], ['card', this.runCards, 'got'], ['ammo', this.runAmmo, 'got'], ['missilepack', this.runMissilePacks, 'got'],
      ['bomb', this.runBombPickups, 'got'], ['powerup', this.runPowerups, 'got'], ['chest', this.runChests, 'opened'], ['digspot', this.runDigSpots, 'dug'],
      ['door', this.runDoors, 'opened'], ['missiledoor', this.runMissileDoors, 'open'], ['bombwall', this.runBombWalls, 'broken'],
      ['boulder', this.runBoulders, 'broken'], ['barricade', this.runBarricades, 'broken']];
    lists.forEach(([t, list, flag]) => {
      if (mode(t) !== 'reset') return;
      (list || []).forEach(o => { if (o[flag]) { o[flag] = false; if (o.max) o.hp = o.max; } delete C[ri + ':' + o.cx + ',' + o.cy + ':' + t]; });
    });
    (this.runPickups || []).forEach(o => { if (mode(o.kind) === 'reset') { o.got = false; delete C[ri + ':' + o.cx + ',' + o.cy + ':pickup']; } });
    // Enemies: SAVE STATE / GONE ONCE DONE keep the defeated ones away.
    if (this.bsPersistOn('slime', ri)) this.runEnemies = (this.runEnemies || []).filter(en => !(en.ocx != null && !en.boss && M[K('slime', en.ocx, en.ocy)]));
    // Gates and switches.
    const chs = new Set((this.runGates || []).map(g => g.ch || 0).concat((this.runGateSwitches || []).map(w => w.ch || 0)));
    if (this.bsPersistOn('gate', ri) || this.bsPersistOn('gateswitch', ri)) {
      this._gatesOpen = this._gatesOpen || {};
      chs.forEach(ch => { const v = M[ri + ':gatech:' + ch]; if (v != null) this._gatesOpen[ch] = !!v; });
    }
    if (mode('gateswitch') === 'once') this.runGateSwitches = (this.runGateSwitches || []).filter(w => !M[K('gateswitch', w.cx, w.cy)]);
    if (mode('gate') === 'once') this.runGates = (this.runGates || []).filter(g => !(this._gatesOpen || {})[g.ch || 0]);
    // Push blocks stay where they were left.
    if (this.bsPersistOn('pushblock', ri)) (this.runPushBlocks || []).forEach(b => { const v = M[K('pushblock', b.hx, b.hy)]; if (Array.isArray(v)) { b.cx = v[0]; b.cy = v[1]; } });
    // Signs / NPCs: GONE ONCE DONE (an NPC with a quest leaves once the quest is finished).
    if (mode('sign') === 'once') this.runSigns = (this.runSigns || []).filter(o => !M[K('sign', o.cx, o.cy)]);
    if (mode('npc') === 'once') this.runNpcs = (this.runNpcs || []).filter(o => {
      if (!M[K('npc', o.cx, o.cy)]) return true;
      return o.quest && o.quest.id ? !(this.questDone(o.quest) > 0) : false;
    });
    // Timer pads: SAVE STATE stays used; GONE ONCE DONE disappears.
    if (mode('timerpad') === 'keep') (this.runTimerPads || []).forEach(p => { if (M[K('timerpad', p.cx, p.cy)]) p.armed = false; });
    if (mode('timerpad') === 'once') this.runTimerPads = (this.runTimerPads || []).filter(p => !M[K('timerpad', p.cx, p.cy)]);
  }
  bsPersistSet(type, val, scope) {
    // Write a rule: game-wide, or for the room being edited. 'default' clears it.
    if (scope === 'room') {
      this.setState(s => ({ rooms: (s.rooms || []).map((r, i) => {
        if (i !== s.roomIndex) return r;
        const p = Object.assign({}, r.persist || {}); if (!val || val === 'default') delete p[type]; else p[type] = val;
        return Object.assign({}, r, { persist: p });
      }) }));
    } else {
      this.setState(s => { const p = Object.assign({}, s.persistRules || {}); if (!val || val === 'default') delete p[type]; else p[type] = val; return { persistRules: p }; });
    }
    setTimeout(() => this.saveState(), 0);
  }
  bsPersistUI() {
    // Map -> ENTITIES -> the picked brush: how it behaves when you come back to the room.
    const h = React.createElement, s = this.state, t = s.brushKind, cls = this.BS_PERSIST_TYPES[t];
    const names = { slime: 'Enemies', gateswitch: 'Gate switches', gate: 'Gates', pushblock: 'Push blocks', questitem: 'Quest items', missilepack: 'Missile packs', missiledoor: 'Missile doors',
      bombwall: 'Bomb walls', digspot: 'Dig spots', timerpad: 'Timer pads', npc: 'NPCs', powerup: 'Power-ups', bomb: 'Bomb pickups' };
    const nm = names[t] || (t.charAt(0).toUpperCase() + t.slice(1) + 's');
    const box = (kids) => h('div', { style: { margin: '14px 0 0', padding: '11px', border: '1px solid #2b4a5a', borderRadius: '4px', background: 'rgba(120,169,255,0.05)' } },
      h('div', { style: { fontSize: '12px', letterSpacing: '1px', color: '#78a9ff', marginBottom: '8px' } }, 'PERSISTENCE \u00b7 ' + nm.toUpperCase()), kids);
    if (!cls) return box(h('div', { style: { fontSize: '9px', color: '#8f93af', lineHeight: 1.5 } }, nm + ' never change while you play, so there is nothing to remember \u2014 they are always there.'));
    const scope = s.bsPersistScope === 'room' ? 'room' : 'all';
    const room = (s.rooms || [])[s.roomIndex] || {};
    const roomVal = (room.persist || {})[t], gameVal = (s.persistRules || {})[t] || 'default';
    const cur = scope === 'room' ? (roomVal || 'default') : gameVal;
    const defTxt = cls === 'collect' ? 'stays taken / opened (same as SAVE STATE)' : cls === 'talk' ? 'always there' : 'resets every time you enter (same as RESET)';
    const onceTxt = { collect: 'once taken / opened, never comes back', enemy: 'once defeated, never comes back', block: 'stays wherever you leave it',
      pad: 'step on it once, then it is gone', talk: t === 'npc' ? 'talk once (or finish their quest), then they leave' : 'read once, then it is gone (next visit)',
      gate: t === 'gate' ? 'once opened, it is gone for good' : 'flip it once, then it disappears \u2014 its gates stay as it left them' }[cls];
    const keepTxt = cls === 'talk' ? 'always there (nothing to save)' : cls === 'pad' ? 'stays used up' : cls === 'gate' ? 'gates stay open / closed as you left them' : cls === 'block' ? 'stays where you pushed it' : cls === 'enemy' ? 'stays defeated' : 'stays taken / opened';
    const opts = [['default', scope === 'room' ? 'GAME SETTING' : 'DEFAULT', scope === 'room' ? 'use the game-wide setting (' + gameVal.toUpperCase() + ')' : defTxt],
      ['reset', 'RESET', 'back to how you placed it every time you enter'], ['keep', 'SAVE STATE', keepTxt + ' \u2014 also after CONTINUE'], ['once', 'GONE ONCE DONE', onceTxt]];
    const btn = (label, on, fn, tip) => h('button', { key: label, onClick: fn, title: tip || '', style: { flex: 1, padding: '5px 4px', border: '1px solid ' + (on ? '#78a9ff' : '#2b3150'), borderRadius: '3px',
      background: on ? 'rgba(120,169,255,0.16)' : '#20243b', color: on ? '#f7f3ff' : '#8f93af', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    return box([
      h('div', { key: 'sc', style: { display: 'flex', gap: '4px', marginBottom: '8px' } },
        btn('ALL ROOMS', scope === 'all', () => this.setState({ bsPersistScope: 'all' }), 'A rule for every ' + nm.toLowerCase() + ' in the game'),
        btn('THIS ROOM ONLY', scope === 'room', () => this.setState({ bsPersistScope: 'room' }), 'Only for ' + nm.toLowerCase() + ' in ' + (room.name || 'this room'))),
      h('div', { key: 'opts', style: { display: 'flex', flexDirection: 'column', gap: '4px' } }, opts.map(o => h('button', { key: o[0], onClick: () => this.bsPersistSet(t, o[0], scope),
        style: { textAlign: 'left', padding: '6px 8px', border: '1px solid ' + (cur === o[0] ? '#78a9ff' : '#2b3150'), borderRadius: '3px', background: cur === o[0] ? 'rgba(120,169,255,0.16)' : '#141829', cursor: 'pointer', fontFamily: 'inherit' } },
        h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: cur === o[0] ? '#f7f3ff' : '#b6b0ca' } }, (cur === o[0] ? '\u25c9 ' : '\u25cb ') + o[1]),
        h('div', { style: { fontSize: '8px', color: '#7a7f9c', marginTop: '2px', lineHeight: 1.4 } }, o[2])))),
      h('div', { key: 'note', style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginTop: '8px' } },
        scope === 'room' ? ('Here in ' + (room.name || 'this room') + '. Other rooms use the game setting (' + gameVal.toUpperCase() + ').')
          : ('Every ' + nm.toLowerCase().replace(/(ch|sh)es$/, '$1').replace(/s$/, '') + ' in the game' + (roomVal ? ' \u2014 this room overrides it (' + roomVal.toUpperCase() + ')' : '') + '. A new game always starts fresh.'))]);
  }
  bsMenuPanelsFix(list) {"""

# Four checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Persistence (2.10.40): rules resolve; RESET brings a coin back; SAVE STATE keeps an enemy defeated and a gate open.
      {
        const keep = { pr: this.state.persistRules, col: this._collected, coins: this.runCoins, en: this.runEnemies, gates: this.runGates, sw: this.runGateSwitches, go: this._gatesOpen, rooms: this.state.rooms };
        this.state.persistRules = { coin: 'reset', slime: 'keep', gate: 'keep' };
        ok('persist: game rule resolves; unset is default', this.bsPersistMode('coin', 0) === 'reset' && this.bsPersistMode('key', 0) === 'default', [this.bsPersistMode('coin', 0), this.bsPersistMode('key', 0)]);
        this._collected = { '0:3,3:coin': true };
        this.runCoins = [{ cx: 3, cy: 3, got: true }];
        this.runEnemies = [{ ocx: 5, ocy: 5 }, { ocx: 6, ocy: 6 }];
        this.runGates = [{ cx: 1, cy: 1, ch: 2 }]; this.runGateSwitches = []; this._gatesOpen = {};
        this.bsMem()['0:slime:5,5'] = 1; this.bsMem()['0:gatech:2'] = 1;
        this.bsPersistApply(0);
        ok('persist: RESET brings a collected coin back', this.runCoins[0].got === false && !this._collected['0:3,3:coin'], this.runCoins[0]);
        ok('persist: SAVE STATE keeps a defeated enemy away', this.runEnemies.length === 1 && this.runEnemies[0].ocx === 6, this.runEnemies.length);
        ok('persist: SAVE STATE keeps a gate channel open', this._gatesOpen[2] === true, this._gatesOpen);
        this.state.persistRules = keep.pr; this._collected = keep.col; this.runCoins = keep.coins; this.runEnemies = keep.en; this.runGates = keep.gates; this.runGateSwitches = keep.sw; this._gatesOpen = keep.go;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.40', color: '#78a9ff', rows: [
          ['Persistence', 'Map \u2192 ENTITIES \u2192 pick a thing \u2192 PERSISTENCE: DEFAULT, RESET (fresh every visit), SAVE STATE (stays how you left it, also after CONTINUE) or GONE ONCE DONE \u2014 for all rooms or just this one. Enemies, gates, gate switches, push blocks, signs, NPCs, timer pads and every pickup.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 148 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    patch("  bsMenuPanelsFix(list) {", HELPERS)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.39'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.39'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 147 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 148 bundle")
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
