"""Patch the spiralside.com BloomStudio bundle from build 165 to build 166: mana in Logic, mana potions, boss wands.

  * Logic THEN actions (GIVE group): Give mana (number), Refill mana, Raise max mana (number, for the
    rest of the play session). REQUIRES: "mana at least ..." / "mana below ..." with a number.
    getVar('mana') reads the hero's current mana.
  * Potions: Tool Map > Potion brush now has a KIND - HEAL (hearts, as before), MANA, or BOTH.
    Mana potions are tinted blue, BOTH purple, on the map and in play.
  * Drops: enemies and bosses can drop a MANA potion.
  * Bosses: the boss editor has a WAND pick, same as enemies. A boss with a wand casts it at the hero.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build166_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.57", "2.10.58"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "165", "166"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Helpers: potion tint + kind picker, and a shared wand dropdown. Inserted before bsEnemyWandEl.
CODE = r"""  // ---- Mana potions + boss wands (build 166) ----
  POTION_KINDS = [['heal', 'HEAL', 'Refills every heart.'], ['mana', 'MANA', 'Refills mana.'], ['both', 'BOTH', 'Refills hearts and mana.']];
  bsPotionTint(pk) { return pk === 'mana' ? 'hue-rotate(-110deg) saturate(1.3)' : pk === 'both' ? 'hue-rotate(-50deg)' : ''; }
  bsPotionGlyph(size, pk) {
    const g = this.potionGlyph(size), f = this.bsPotionTint(pk);
    return f ? React.createElement('div', { style: { filter: f, display: 'inline-flex' } }, g) : g;
  }
  bsPotionKindEl() {
    // Map > Potion brush: which kind the next potion you place is.
    const h = React.createElement, cur = this.state.potionKind || 'heal';
    return h('div', { style: { marginTop: '14px', padding: '11px', border: '1px solid #5b2a7d', borderRadius: '4px', background: 'rgba(216,92,255,0.06)' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#d85cff', marginBottom: '8px' } }, 'POTION KIND'),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '6px' } }, this.POTION_KINDS.map(([k, l, hp]) => {
        const sel = cur === k, col = k === 'mana' ? '#78a9ff' : k === 'both' ? '#b98aff' : '#ff75bd';
        return h('button', { key: k, title: hp, onClick: () => this.setState({ potionKind: k }), style: { padding: '7px 3px', borderRadius: '4px', border: '1px solid ' + (sel ? col : '#2b3150'),
          background: sel ? 'rgba(255,255,255,0.05)' : '#181c30', color: sel ? col : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l);
      })),
      h('div', { style: { fontSize: '8px', color: '#5b6079', marginTop: '7px', lineHeight: 1.5 } }, 'New potions you place use this kind. Mana potions show blue, BOTH purple.'));
  }
  bsWandPickEl(cur, onSet, who) {
    // A WAND dropdown for an enemy or a boss.
    const h = React.createElement, list = this.bsWandList();
    return h('div', null,
      h('div', { title: 'Give this ' + who + ' a wand from the Wand Builder (Player). It casts at the hero when in range and in sight.', style: { display: 'flex', alignItems: 'baseline', gap: '8px', margin: '16px 0 9px', cursor: 'help' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: '#d85cff' } }, 'WAND')),
      list.length
        ? h('select', { value: (cur && cur.wand) || '', onChange: (e) => onSet(e.target.value || null), style: { width: '100%', background: '#141829', border: '1px solid #2b3150', borderRadius: '4px', color: '#f7f3ff', padding: '6px', fontFamily: 'inherit', fontSize: '10px' } },
            [h('option', { key: 'n', value: '' }, '\u2014 no wand \u2014')].concat(list.map(w => h('option', { key: w.id, value: w.id }, w.name))))
        : h('div', { style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.5 } }, 'No wands yet \u2014 make one in the Player\u2019s WAND BUILDER.'));
  }
  bsEnemyWandEl(curEnemy) {"""

SELF_TEST = r"""      // Build 166: mana Logic actions + getVar, mana potion pickup, mana drop spec.
      {
        const keep = { m: this.mana, mb: this._manaBonus, rp: this.runPotions, pl: this.player, hp: this.hp, pe: this.potionEls };
        const r = [];
        try {
          this._manaBonus = 0; const mx = this.bsManaMax();
          this.mana = 10; this.bsLogicAction({ do: 'add_mana', val: 5 }); r.push(this.mana === 15, this.getVar('mana') === 15);
          this.bsLogicAction({ do: 'mana_full' }); r.push(this.mana === mx);
          this.bsLogicAction({ do: 'add_max_mana', val: 20 }); r.push(this.bsManaMax() === mx + 20);
          this._manaBonus = 0; this.mana = 0; this.potionEls = [];
          this.player = { px: 0, py: 0, facing: 1 }; this.runPotions = [{ cx: 0, cy: 0, got: false, pk: 'mana' }];
          const hp0 = this.hp; this.checkItemPickups(0);
          r.push(this.mana === mx && this.runPotions[0].got && this.hp === hp0);
          r.push(this.DROP_KINDS.some(k => k[0] === 'mana'), !!this.bsPotionGlyph(24, 'mana'));
        } finally { Object.assign(this, { mana: keep.m, _manaBonus: keep.mb, runPotions: keep.rp, player: keep.pl, hp: keep.hp, potionEls: keep.pe }); }
        ok('mana: give / refill / raise max via Logic, getVar, mana potion refills mana only, MANA drop + blue glyph',
          JSON.stringify(r) === '[true,true,true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.58', color: '#78a9ff', rows: [
          ['Mana in Logic', 'THEN: Give mana, Refill mana, Raise max mana. REQUIRES: mana at least / below a number.'],
          ['Mana potions', 'Map \u203a Potion brush \u203a POTION KIND: HEAL, MANA or BOTH. Enemies and bosses can drop MANA too.'],
          ['Boss wands', 'The boss editor has a WAND pick \u2014 a boss with a wand casts it at you.']
        ] },
"""

POTION_OLD = "    this.runPotions = ents.filter(e => e.type === 'potion').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, got: false }));"
POTION_NEW = "    this.runPotions = ents.filter(e => e.type === 'potion').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, got: false, pk: e.pk || 'heal' }));"

PATCHES = [
    ("  bsEnemyWandEl(curEnemy) {", CODE),
    # Max mana can be raised by Logic for the session.
    ("  bsManaMax() { return Math.max(1, Math.min(999, Number(this.state.manaMax) || 50)); }",
     "  bsManaMax() { return Math.max(1, Math.min(999, (Number(this.state.manaMax) || 50) + (Number(this._manaBonus) || 0))); }"),
    ("    this.mana = null; if (this._manaEl)", "    this.mana = null; this._manaBonus = 0; if (this._manaEl)"),
    # Logic: actions, their effect, REQUIRES options, getVar.
    ("    { id:'heal_full',  label:'Refill every heart', arg:'none', g:'GIVE' },\n",
     "    { id:'heal_full',  label:'Refill every heart', arg:'none', g:'GIVE' },\n"
     "    { id:'add_mana',   label:'Give mana',       arg:'num', g:'GIVE' },\n"
     "    { id:'mana_full',  label:'Refill mana',     arg:'none', g:'GIVE' },\n"
     "    { id:'add_max_mana', label:'Raise max mana (this play)', arg:'num', g:'GIVE' },\n"),
    ("      case 'heal_full': this.hp = this._maxHp || 3; this.updateHud(); return true;\n",
     "      case 'heal_full': this.hp = this._maxHp || 3; this.updateHud(); return true;\n"
     "      case 'add_mana': this.mana = Math.min(this.bsManaMax(), Math.max(0, (this.mana == null ? this.bsManaMax() : this.mana) + (Number(v) || 0))); return true;\n"
     "      case 'mana_full': this.mana = this.bsManaMax(); return true;\n"
     "      case 'add_max_mana': this._manaBonus = (Number(this._manaBonus) || 0) + (Number(v) || 0); if (this.mana != null) this.mana = Math.min(this.mana, this.bsManaMax()); return true;\n"),
    ("    this.NEED_ITEMS.forEach(n => add(n[0], '>=', 0, 'has ' + n[1]));",
     "    this.NEED_ITEMS.forEach(n => add(n[0], '>=', 0, 'has ' + n[1]));\n    add('mana', '>=', 1, 'mana at least \u2026');"),
    ("    this.NEED_ITEMS.forEach(n => add(n[0], '<', 0, 'missing ' + n[1]));",
     "    this.NEED_ITEMS.forEach(n => add(n[0], '<', 0, 'missing ' + n[1]));\n    add('mana', '<', 1, 'mana below \u2026');"),
    ("  getVar(name) {\n    if (name == null) return 0;",
     "  getVar(name) {\n    if (name == null) return 0;\n    if (name === 'mana') return Math.floor(this.mana == null ? this.bsManaMax() : this.mana);"),
    # Potions: kind on placement, kind in play, tint, pickup effect.
    ("    if (type === 'chest' || type === 'digspot') extra =",
     "    if (type === 'potion') extra = { pk: this.state.potionKind || 'heal' };\n    if (type === 'chest' || type === 'digspot') extra ="),
    ("    (this.runPotions || []).forEach((p, idx) => {\n      if (p.got) return;\n",
     "    (this.runPotions || []).forEach((p, idx) => {\n      if (p.got) return;\n"
     "      if (p.pk && p.pk !== 'heal' && !p._tint) { const e0 = this.potionEls && this.potionEls[idx]; if (e0) { p._tint = 1; e0.style.filter = this.bsPotionTint(p.pk); } }\n"),
    ("        p.got = true; this.hp = this._maxHp || 3; this.markCollected('potion', p.cx, p.cy); this.bsLateEvent('collect_potion');",
     "        p.got = true; const _pk = p.pk || 'heal';\n"
     "        if (_pk !== 'mana') this.hp = this._maxHp || 3;\n"
     "        if (_pk !== 'heal') this.mana = this.bsManaMax();\n"
     "        this.markCollected('potion', p.cx, p.cy); this.bsLateEvent('collect_potion');"),
    ("        this.log('Potion! \u2697 hearts refilled', '#d85cff');",
     "        this.log(_pk === 'mana' ? 'Mana potion! \u2726 mana refilled' : _pk === 'both' ? 'Elixir! \u2726 hearts and mana refilled' : 'Potion! \u2697 hearts refilled', _pk === 'mana' ? '#78a9ff' : '#d85cff');"),
    # Drops: MANA potion.
    ("['ammo', '\u25a3 Ammo'], ['explode', '\u2738 Explode']];", "['ammo', '\u25a3 Ammo'], ['mana', '\u2726 Mana'], ['explode', '\u2738 Explode']];"),
    ("potion: ['runPotions', {}], ammo:", "potion: ['runPotions', {}], mana: ['runPotions', { pk: 'mana' }], ammo:"),
    # Bosses: wand.
    ("        drop: b.drop || 'none', bossId: b.id || 'boss_1',", "        drop: b.drop || 'none', wandId: b.wand || null, bossId: b.id || 'boss_1',"),
    ("      bossDropPicks: bossDropPicks,", "      bossDropPicks: bossDropPicks,\n      bossWandEl: this.bsMenuSafe('boss wand', () => this.bsWandPickEl(boss, (v) => this.setBossField('wand', v), 'boss')),"),
    ('<sc-for list="{{ bossDropPicks }}" as="dp" hint-placeholder-count="7">\n                  <button onclick="{{ dp.onClick }}" style="{{ dp.style }}">{{ dp.label }}</button>\n                </sc-for>\n              </div>\n',
     '<sc-for list="{{ bossDropPicks }}" as="dp" hint-placeholder-count="7">\n                  <button onclick="{{ dp.onClick }}" style="{{ dp.style }}">{{ dp.label }}</button>\n                </sc-for>\n              </div>\n              {{ bossWandEl }}\n'),
    # Map: potion kind picker under the brush.
    ("      weaponPickList: this.WEAPON_ORDER.map(id => {",
     "      potionKindEl: (mode === 'map' && s.brushKind === 'potion') ? this.bsMenuSafe('potion kind', () => this.bsPotionKindEl()) : null,\n      weaponPickList: this.WEAPON_ORDER.map(id => {"),
    # Hit log names the wand instead of "a turret shot".
    ("'Hit by a turret shot for '", "'Hit by ' + (s.by ? 'a ' + s.by : 'a turret shot') + ' for '"),
    ("dmg: Math.max(1, Number(wd.dmg) || 1), life: range / spd, _tn: 1,", "dmg: Math.max(1, Number(wd.dmg) || 1), by: wd.name || 'spell', life: range / spd, _tn: 1,"),
    ('            <sc-if value="{{ showGearPicker }}" hint-placeholder-val="{{ false }}">',
     '            {{ potionKindEl }}\n            <sc-if value="{{ showGearPicker }}" hint-placeholder-val="{{ false }}">'),
]

# (old, new, expected count) patches that apply to every copy.
MULTI = [
    (POTION_OLD, POTION_NEW, 3),
    ("e.type === 'potion' ? this.potionGlyph(28)", "e.type === 'potion' ? this.bsPotionGlyph(28, e.pk)", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 166 changes to the app document."""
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
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.57'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.57'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 165 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 166 bundle")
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
