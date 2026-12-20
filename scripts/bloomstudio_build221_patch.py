"""Patch the spiralside.com BloomStudio bundle from build 220 to build 221: pause-menu STATUS panel (stage 2).

  New pause-menu panel STATUS (Menu > PANELS, on by default, its own column):
  * The hero in their CURRENT LOOK (outfit + worn parts), with < > to turn them round.
  * GEAR / WEAPONS & WANDS / POWERS lists. Items in the game that are not found yet show as ???
    (the game's items = pickups placed in rooms + anything a LOOKS rule names + the start loadout).
  * In play, click a found GEAR item or POWER to switch it OFF / ON - the look AND what it does
    (boots stop speeding, morph ball stops working...). Click a WEAPON to equip it.
  * OFF items remember their value (Tunic tier) and are restored by switching them on; STOP still
    resets the loadout as before. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build221_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.0", "2.13.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "220", "221"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Pause-menu STATUS panel (build 221) ----
  bsStatusItems() {
    // The game's gear / weapons / powers: placed pickups + LOOKS rules + the start loadout (+ owned).
    const s = this.state, G = new Set(), W = new Set(), P = new Set();
    const rooms = (s.rooms || []).map((r, i) => i === s.roomIndex ? Object.assign({}, r, { entities: s.entities }) : r);
    rooms.forEach(r => ((r && r.entities) || []).forEach(e => {
      if (e.type === 'gear' && e.gear) G.add(e.gear);
      if (e.type === 'weapon' && e.weapon) W.add(e.weapon);
      if (e.type === 'powerup') P.add(e.power || 'wallJump');
    }));
    const L = s.heroLooks || {};
    (L.outfits || []).concat(L.parts || []).forEach(x => (x && x.when || []).forEach(c => { const i = c.indexOf(':'), k = c.slice(0, i), v = c.slice(i + 1); if (k === 'gear') G.add(v); else if (k === 'weapon') W.add(v); else if (k === 'power') P.add(v); }));
    const lo = this._bsLoadout || { gear: s.gear || {}, weaponId: s.weaponId };
    Object.keys(lo.gear || {}).forEach(k => { if ((lo.gear || {})[k]) G.add(k); });
    if (lo.weaponId) W.add(lo.weaponId);
    if (s.running) { Object.keys(s.gear || {}).forEach(k => { if (s.gear[k]) G.add(k); }); (this.runWeapons || []).forEach(w => W.add(w)); Object.keys(this._runAbilities || {}).forEach(k => { if (this._runAbilities[k] && this.REWARD_POWERS.some(p => p[0] === k)) P.add(k); }); }
    Object.keys(((this._collected || {}).__off) || {}).forEach(c => { const i = c.indexOf(':'), k = c.slice(0, i), v = c.slice(i + 1); if (k === 'gear') G.add(v); else if (k === 'power') P.add(v); });
    const gearOrder = this.BS_GEAR_LIST.map(x => x[0]).concat(['cape']), powOrder = this.REWARD_POWERS.map(x => x[0]);
    return { gear: gearOrder.filter(k => G.has(k)), weapons: Object.keys(this.WEAPONS || {}).filter(k => W.has(k)), powers: powOrder.filter(k => P.has(k)) };
  }
  bsStatusState(kind, k, preview) {
    // 'on' | 'off' | 'none' for one item.
    const s = this.state, off = ((this._collected || {}).__off) || {};
    if (kind === 'gear') { if (off['gear:' + k]) return 'off'; return (s.gear || {})[k] ? 'on' : 'none'; }
    if (kind === 'power') { if (preview) return 'none'; if (off['power:' + k]) return 'off'; return (this._runAbilities || {})[k] ? 'on' : 'none'; }
    const owned = (!preview && this.runWeapons && this.runWeapons.length) ? this.runWeapons : [s.weaponId];
    return owned.indexOf(k) >= 0 ? 'on' : 'none';
  }
  bsStatusToggle(kind, k) {
    // In play: switch a found gear item / power OFF or back ON (look + effect). Weapons: equip.
    if (!this.state.running) return;
    const C = this._collected = this._collected || {}, off = C.__off = Object.assign({}, C.__off || {}), keep = C.__offVal = Object.assign({}, C.__offVal || {});
    const code = kind + ':' + k, name = kind === 'gear' ? this.gearName(k) : kind === 'power' ? ((this.REWARD_POWERS.find(p => p[0] === k) || [])[1] || k) : ((this.WEAPONS[k] || {}).name || k);
    if (kind === 'weapon') { if (this.bsStatusState('weapon', k) === 'on' && this.state.weaponId !== k) { this.setState({ weaponId: k }, () => this.updateHud()); this.playWeaponSfx(k, 'equip', 'key'); } return; }
    if (off[code]) {
      const v = keep[code];
      if (kind === 'gear') this.setState(s => ({ gear: Object.assign({}, s.gear, { [k]: v == null ? true : v }) }), () => this.updateHud());
      else { this._runAbilities = Object.assign({}, this._runAbilities || {}, { [k]: true }); }
      delete off[code]; delete keep[code];
      this.sfx('key'); this.log(name + ' \u2192 ON', '#59e391');
    } else {
      if (kind === 'gear') { const cur = (this.state.gear || {})[k]; if (!cur) return; keep[code] = cur; this.setState(s => ({ gear: Object.assign({}, s.gear, { [k]: k === 'tunic' ? 0 : false }) }), () => this.updateHud()); }
      else { if (!(this._runAbilities || {})[k]) return; keep[code] = true; this._runAbilities = Object.assign({}, this._runAbilities, { [k]: false }); }
      off[code] = true;
      this.sfx('hit'); this.log(name + ' \u2192 OFF', '#ff9d5c');
    }
    C.__off = off; C.__offVal = keep;
    this._animPK = null;
    this.forceUpdate();
  }
  bsMenuStatusPanel(d, preview, panelStyle, h2, textSt) {
    // STATUS: the hero in their current look + GEAR / WEAPONS & WANDS / POWERS with ??? and toggles.
    const h = React.createElement, s = this.state, it = this.bsStatusItems();
    const accent = this.bsMenuVal('title', 'color', d) || '#d85cff', btnCol = this.bsMenuVal('button', 'color', d) || '#f7f3ff';
    // Hero portrait in the current look.
    const P = this.bsLookPoses(), poses = ['down', 'side', 'up', 'profile'].filter(p => p === 'down' || (P[p] != null && this.bsOkSpr(P[p])));
    const pi = Math.max(0, poses.indexOf(s.bsStatusPose || 'down')), pose = poses[pi] || 'down';
    const idx = P[pose] != null && this.bsOkSpr(P[pose]) ? P[pose] : (P._base != null ? P._base : s.playerSprite);
    const url = this.bsOkSpr(idx) ? this.bsLookURL(idx, 0, pose) : null;
    const turn = dd => this.setState({ bsStatusPose: poses[(pi + dd + poses.length) % poses.length] });
    const arrow = (t, dd) => h('button', { onClick: e => { e.stopPropagation(); turn(dd); }, style: { padding: '2px 8px', border: '1px solid ' + accent, borderRadius: '3px', background: 'transparent', color: accent, cursor: 'pointer', fontFamily: 'inherit', fontSize: '0.9em' } }, t);
    const portrait = h('div', { key: 'hero', style: { display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '10px', margin: '6px 0 4px' } },
      poses.length > 1 ? arrow('\u25c2', -1) : null,
      h('div', { style: { position: 'relative', width: '112px', height: '112px', borderRadius: '6px', border: '1px solid ' + accent, background: 'radial-gradient(circle, ' + accent + '33 0%, rgba(0,0,0,0.25) 70%)', boxShadow: '0 0 14px ' + accent + '44 inset', display: 'flex', alignItems: 'center', justifyContent: 'center' } },
        url ? h('div', { 'data-art': '1', style: { width: '96px', height: '96px', backgroundImage: 'url(' + url + ')', backgroundSize: 'contain', backgroundRepeat: 'no-repeat', backgroundPosition: 'center', imageRendering: 'pixelated', transform: pose === 'side' || pose === 'profile' ? 'scaleX(1)' : 'none', filter: this.bsHeroGlow() } }) : h('span', { style: { opacity: 0.4 } }, '?')),
      poses.length > 1 ? arrow('\u25b8', 1) : null);
    const wearing = h('div', { key: 'wear', style: Object.assign({}, textSt, { textAlign: 'center', fontSize: '0.75em', opacity: 0.75, marginBottom: '2px' }) }, (this._lookOutfit ? (this._lookOutfit.name || 'Outfit') : 'Base look') + ((this._lookParts || []).length ? ' + ' + this._lookParts.length + ' part' + (this._lookParts.length > 1 ? 's' : '') : ''));
    const row = (kind, k, icon, label) => {
      const st = this.bsStatusState(kind, k, preview), found = st !== 'none';
      const cur = kind === 'weapon' && s.weaponId === k && found;
      const val = !found ? null : kind === 'weapon' ? (cur ? '\u25c2' : '') : (st === 'on' ? 'ON' : 'OFF');
      const tip = !found ? 'Not found yet' : kind === 'weapon' ? 'Click to equip' : 'Click to switch ' + (st === 'on' ? 'OFF' : 'ON');
      return h('div', { key: kind + k, title: preview ? '' : tip, onClick: e => { e.stopPropagation(); if (found && !preview) this.bsStatusToggle(kind, k); },
          style: Object.assign({}, textSt, { display: 'flex', alignItems: 'center', gap: '8px', margin: '4px 0 0', padding: '2px 4px', borderRadius: '3px', cursor: found && !preview ? 'pointer' : 'default',
            background: cur ? accent + '22' : 'transparent', opacity: !found ? 0.4 : (st === 'off' ? 0.55 : 1) }) },
        h('span', { style: { display: 'inline-flex', width: '22px', height: '22px', flex: '0 0 22px', alignItems: 'center', justifyContent: 'center', overflow: 'hidden', filter: found ? 'none' : 'grayscale(1) brightness(0.4)' } }, found ? icon : '?'),
        h('span', { style: { flex: '1 1 auto', minWidth: 0, textDecoration: st === 'off' ? 'line-through' : 'none' } }, found ? label : '???'),
        val != null ? h('span', { style: { flex: '0 0 auto', fontSize: '0.8em', color: st === 'off' ? '#ff9d5c' : (kind === 'weapon' ? btnCol : '#59e391') } }, val) : null);
    };
    const sub = t => this.bsMenuSub(t, textSt);
    const kids = [h2('STATUS'), portrait, wearing];
    if (it.gear.length) { kids.push(sub('GEAR')); it.gear.forEach(k => kids.push(row('gear', k, this.gearSymGlyph(20, k), this.gearName(k)))); }
    if (it.weapons.length) { kids.push(sub('WEAPONS & WANDS')); it.weapons.forEach(k => kids.push(row('weapon', k, this.weaponGlyph(20, k), (this.WEAPONS[k] || {}).name || k))); }
    if (it.powers.length) { kids.push(sub('POWERS')); it.powers.forEach(k => kids.push(row('power', k, this.powerupGlyph(20, k), (this.REWARD_POWERS.find(p => p[0] === k) || [])[1] || k))); }
    if (!it.gear.length && !it.weapons.length && !it.powers.length) kids.push(this.bsMenuLine('st-none', null, 'Nothing to find yet', null, textSt, { opacity: 0.5 }));
    if (!preview && (it.gear.length || it.powers.length)) kids.push(h('div', { key: 'tip', style: Object.assign({}, textSt, { fontSize: '0.65em', opacity: 0.5, marginTop: '8px' }) }, 'Click gear or a power to switch it off / on \u00b7 a weapon to equip it'));
    return h('section', { key: 'status', style: panelStyle }, kids);
  }
"""

SELF_TEST = r"""      // Build 221: STATUS panel - items, ??? state, gear toggle off / on in play.
      {
        const keep = { run: this.state.running, gear: this.state.gear, col: this._collected, ab: this._runAbilities, setS: this.setState };
        let r = [];
        try {
          this.state.running = true; this.state.gear = { boots: true }; this._collected = {}; this._runAbilities = {};
          this.setState = (u, cb) => { const p = typeof u === 'function' ? u(this.state) : u; Object.assign(this.state, p || {}); if (cb) cb(); };
          const it = this.bsStatusItems();
          r.push(it.gear.indexOf('boots') >= 0, this.bsStatusState('gear', 'boots') === 'on');
          this.bsStatusToggle('gear', 'boots'); r.push(this.bsStatusState('gear', 'boots') === 'off', !this.state.gear.boots, !this.bsLookHas('gear:boots'));
          this.bsStatusToggle('gear', 'boots'); r.push(this.bsStatusState('gear', 'boots') === 'on', this.state.gear.boots === true);
          r.push(this.bsMenuDesign().panels.some(x => x.id === 'status'));
        } finally { this.setState = keep.setS; this.state.running = keep.run; this.state.gear = keep.gear; this._collected = keep.col; this._runAbilities = keep.ab; }
        ok('STATUS panel: items listed, gear switches off and back on (look + effect)', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.1', color: '#ff75bd', rows: [
          ['STATUS panel', 'A new pause-menu panel: your hero in their current look (turn them with \u25c2 \u25b8), plus GEAR, WEAPONS & WANDS and POWERS. Things not found yet show as ???. In play, click gear or a power to switch it OFF / ON \u2014 look and effect \u2014 or a weapon to equip it. Turn it on / off and place it in Menu \u203a PANELS.']
        ] },
"""

PATCHES = [
    ("  bsMenuQuestsPanel(d, preview, panelStyle, h2, textSt) {", CODE + "  bsMenuQuestsPanel(d, preview, panelStyle, h2, textSt) {"),
    ("panels: [{ id: 'map', on: true }, { id: 'cards', on: true }, { id: 'menu', on: true }, { id: 'quests', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }],",
     "panels: [{ id: 'map', on: true }, { id: 'cards', on: true }, { id: 'menu', on: true }, { id: 'quests', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }, { id: 'status', on: true }],"),
    ("    if (!ps.some(x => x.id === 'quests')) { const ni = ps.findIndex(x => x.id === 'menu'); ps.splice(ni >= 0 ? ni + 1 : ps.length, 0, { id: 'quests', on: true }); }\n",
     "    if (!ps.some(x => x.id === 'quests')) { const ni = ps.findIndex(x => x.id === 'menu'); ps.splice(ni >= 0 ? ni + 1 : ps.length, 0, { id: 'quests', on: true }); }\n"
     "    if (!ps.some(x => x.id === 'status')) ps.push({ id: 'status', on: true });   // build 221\n"),
    ("    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT', stats: 'STATS (under the panel above)', cards: 'CARDS (under the panel above)', quests: 'QUESTS (under the panel above)' };",
     "    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT', stats: 'STATS (under the panel above)', cards: 'CARDS (under the panel above)', quests: 'QUESTS (under the panel above)', status: 'STATUS (hero look + toggles)' };"),
    ("      quests: () => this.bsMenuQuestsPanel(d, preview, panelStyle, h2, textSt)\n    };",
     "      quests: () => this.bsMenuQuestsPanel(d, preview, panelStyle, h2, textSt),\n      status: () => this.bsMenuStatusPanel(d, preview, panelStyle, h2, textSt)\n    };"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 221 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 220 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 221 bundle")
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
