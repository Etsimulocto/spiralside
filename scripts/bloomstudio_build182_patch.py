"""Patch the spiralside.com BloomStudio bundle from build 181 to build 182: dig spots + chests hold anything.

  Before: dig spots and chests could only give coins, hearts, keys, ammo or bombs.
  Now (Map > Dig Spot / Chest brush > HIDES / GIVES) they can also give: Missiles, Mana, Max HP +,
  a Potion (refill hearts), a Weapon or Wand, Gear, a Power, a Card, or a Collectible (any quest
  variable). Weapon / Gear / Power / Card / Collectible get a WHICH ONE picker.
  * The prize pops up out of the spot / chest as floating text.
  * Weapons are added to your weapons (like a weapon pickup); cards show the NEW CARD reveal.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build182_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.73", "2.10.74"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "181", "182"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Loot for dig spots + chests (build 182) ----
  LOOT_PICK = { weapon: 'weapons', gear: 'gear', power: 'powers', card: 'cards' };
  bsLootOpts(kind) {
    // WHICH ONE choices for a prize that names a thing.
    if (kind === 'var') { const v = Object.keys(this.state.vars || {}); return v.length ? v.map(k => ({ value: k, label: k })) : [{ value: '', label: '(make a collectible in Logic first)' }]; }
    return this.LOOT_PICK[kind] ? this.bsLogicPickOpts(this.LOOT_PICK[kind]) : [];
  }
  bsGiveLoot(rew, amt, val) {
    // The new prize kinds. Returns the message, or null for the original five (handled where they were).
    const name = (kind) => { const o = this.bsLootOpts(kind).find(x => x.value === val); return o && o.value ? o.label : (val || '?'); };
    switch (rew) {
      case 'missiles': this.missiles = (this.missiles || 0) + amt; return '+' + amt + ' missile' + (amt === 1 ? '' : 's');
      case 'mana': this.mana = Math.min(this.bsManaMax(), (this.mana == null ? this.bsManaMax() : this.mana) + amt); return '+' + amt + ' mana \u2726';
      case 'maxhp': this._maxHp = Math.max(1, (this._maxHp || 3) + amt); this.hp = Math.min(this._maxHp, (this.hp || 0) + amt); return 'Max HP +' + amt + ' \u2665';
      case 'potion': this.hp = this._maxHp || 3; return 'a potion \u2014 hearts refilled \u2697';
      case 'weapon': if (!val || !this.WEAPONS[val]) return 'nothing (no weapon picked)'; this.bsLogicAction({ do: 'give_weapon', val: val }); return 'the ' + name('weapon') + '!';
      case 'gear': if (!val) return 'nothing (no gear picked)'; this.giveQuestReward({ kind: 'gear', value: val, amount: 1 }); return 'the ' + name('gear') + '!';
      case 'power': if (!val) return 'nothing (no power picked)'; this._runAbilities = Object.assign({}, this._runAbilities, { [val]: true }); return 'a power: ' + name('power') + '!';
      case 'card': if (!val) return 'nothing (no card picked)'; this.bsLogicCard(val); return 'a card: ' + name('card') + '!';
      case 'var': if (!val) return 'nothing (no collectible picked)'; this.setVar(val, amt, 'add'); return '+' + amt + ' ' + val;
    }
    return null;
  }
  bsLootPop(cx, cy, text, color) {
    // The prize "spits out": floating text rising from the spot.
    if (!this.fxEl) return;
    const el = document.createElement('div');
    el.textContent = text;
    el.style.cssText = 'position:absolute;left:0;top:0;transform:translate(' + (cx * 32 + 16) + 'px,' + (cy * 32 - 4) + 'px) translateX(-50%);font-family:Silkscreen,monospace;font-size:10px;white-space:nowrap;color:' + (color || '#ffe07a') + ';text-shadow:0 1px 0 #000,0 0 6px rgba(0,0,0,0.9);pointer-events:none;z-index:60;transition:transform .9s ease-out,opacity .9s ease-in;opacity:1';
    this.fxEl.appendChild(el);
    requestAnimationFrame(() => { el.style.transform = 'translate(' + (cx * 32 + 16) + 'px,' + (cy * 32 - 34) + 'px) translateX(-50%)'; el.style.opacity = '0'; });
    setTimeout(() => { if (el.parentNode) el.parentNode.removeChild(el); }, 1000);
  }
  bsLootValEl() {
    // Map > Chest / Dig Spot brush: WHICH ONE for a Weapon / Gear / Power / Card / Collectible prize.
    const kind = this.state.chestReward || 'coins';
    if (!this.LOOT_PICK[kind] && kind !== 'var') return null;
    const h = React.createElement, opts = this.bsLootOpts(kind);
    const cur = this.state.chestRewardVal && opts.some(o => o.value === this.state.chestRewardVal) ? this.state.chestRewardVal : (opts[0] || {}).value || '';
    if (cur !== (this.state.chestRewardVal || '')) setTimeout(() => this.setState({ chestRewardVal: cur }), 0);
    return h('div', { style: { marginTop: '10px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#f8d66d', marginBottom: '6px' } }, 'WHICH ONE'),
      h('select', { value: cur, onChange: (e) => this.setState({ chestRewardVal: e.target.value }), style: { width: '100%', background: '#141829', border: '1px solid #2b3150', borderRadius: '4px', color: '#f7f3ff', padding: '6px', fontFamily: 'inherit', fontSize: '10px' } },
        opts.map(o => h('option', { key: o.value || 'none', value: o.value }, o.label))));
  }
  tryDig(t, px, py, who) {"""

SELF_TEST = r"""      // Build 182: new loot kinds give what they say.
      {
        const keep = { m: this.missiles, ma: this.mana, mh: this._maxHp, hp: this.hp, ab: this._runAbilities };
        let r = [];
        try {
          this.missiles = 0; r.push(this.bsGiveLoot('missiles', 2) !== null && this.missiles === 2);
          this._maxHp = 3; this.hp = 1; this.bsGiveLoot('maxhp', 1); r.push(this._maxHp === 4 && this.hp === 2);
          this.bsGiveLoot('potion', 1); r.push(this.hp === 4);
          this._runAbilities = {}; this.bsGiveLoot('power', 1, 'doubleJump'); r.push(!!this._runAbilities.doubleJump);
          r.push(this.bsGiveLoot('coins', 3) === null, this.CHEST_REWARDS.length >= 14);
        } finally { this.missiles = keep.m; this.mana = keep.ma; this._maxHp = keep.mh; this.hp = keep.hp; this._runAbilities = keep.ab; }
        ok('loot: missiles, max HP, potion, power given; old kinds untouched; 14 prize kinds', JSON.stringify(r) === '[true,true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.74', color: '#d8b26a', rows: [
          ['Dig spots + chests hold anything', 'Besides coins, hearts, keys, ammo and bombs they can now give missiles, mana, Max HP +, a potion, a weapon or wand, gear, a power, a card, or a collectible \u2014 pick WHICH ONE under the list. The prize pops out as floating text.']
        ] },
"""

CHEST_OLD = "this.runChests = ents.filter(e => e.type === 'chest').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, opened: false, reward: e.reward || 'coins', amount: e.amount || 3 }));"
DIG_OLD = "this.runDigSpots = ents.filter(e => e.type === 'digspot').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, dug: false, reward: e.reward || 'coins', amount: e.amount || 3 }));"

PATCHES = [
    ("  tryDig(t, px, py, who) {", CODE),
    ("  CHEST_REWARDS = [['coins', 'Coins', '#f8d66d'], ['hearts', 'Hearts', '#ff6f91'], ['key', 'Keys', '#ffe07a'], ['ammo', 'Ammo', '#ffd27a'], ['bomb', 'Bombs', '#ff9d5c']];",
     "  CHEST_REWARDS = [['coins', 'Coins', '#f8d66d'], ['hearts', 'Hearts', '#ff6f91'], ['key', 'Keys', '#ffe07a'], ['ammo', 'Ammo', '#ffd27a'], ['bomb', 'Bombs', '#ff9d5c'],\n"
     "    ['missiles', 'Missiles', '#ff6f91'], ['mana', 'Mana', '#78a9ff'], ['maxhp', 'Max HP +', '#ff75bd'], ['potion', 'Potion', '#d85cff'],\n"
     "    ['weapon', 'Weapon', '#e7b6ff'], ['gear', 'Gear', '#59e391'], ['power', 'Power', '#37d0ff'], ['card', 'Card', '#ffd27a'], ['var', 'Collectible', '#f8d66d']];"),
    # Chest: new kinds first, then the original five.
    ("let msg;\n          if (rew === 'hearts') {",
     "let msg = this.bsGiveLoot(rew, amt, ch.rval);\n          if (msg !== null) {}\n          else if (rew === 'hearts') {"),
    ("          this.log('Chest opened! \\u00b7 ' + msg + ' \\u00b7 key used.', '#f8d66d');",
     "          this.log('Chest opened! \\u00b7 ' + msg + ' \\u00b7 key used.', '#f8d66d');\n          this.bsLootPop(ch.cx, ch.cy, msg, '#f8d66d');"),
    # Dig spot: same.
    ("let msg;\n      if (rew === 'hearts') {",
     "let msg = this.bsGiveLoot(rew, amt, ds.rval);\n      if (msg !== null) {}\n      else if (rew === 'hearts') {"),
    ("      this.log(who + ' dug it up! ' + msg + ' \\u2739', '#d8b26a');",
     "      this.log(who + ' dug it up! ' + msg + ' \\u2739', '#d8b26a');\n      this.bsLootPop(ds.cx, ds.cy, msg, '#d8b26a');"),
    # Placement keeps WHICH ONE.
    ("amount: this.state.chestAmount || 3 };", "amount: this.state.chestAmount || 3, rval: this.state.chestRewardVal || null };"),
    # Panel.
    ("      chestRewardOptions:", "      lootValEl: this.bsMenuSafe('loot which', () => this.bsLootValEl()),\n      chestRewardOptions:"),
    ('<sc-for list="{{ chestRewardOptions }}" as="cr" hint-placeholder-count="5">\n                    <button onclick="{{ cr.onClick }}" style="{{ cr.style }}">{{ cr.label }}</button>\n                  </sc-for>\n                </div>\n',
     '<sc-for list="{{ chestRewardOptions }}" as="cr" hint-placeholder-count="5">\n                    <button onclick="{{ cr.onClick }}" style="{{ cr.style }}">{{ cr.label }}</button>\n                  </sc-for>\n                </div>\n                {{ lootValEl }}\n'),
]

MULTI = [
    (CHEST_OLD, CHEST_OLD.replace("amount: e.amount || 3 }));", "amount: e.amount || 3, rval: e.rval || null }));"), 3),
    (DIG_OLD, DIG_OLD.replace("amount: e.amount || 3 }));", "amount: e.amount || 3, rval: e.rval || null }));"), 3),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 182 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.73'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.73'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 181 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 182 bundle")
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
