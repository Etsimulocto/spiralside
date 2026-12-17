"""Patch the spiralside.com BloomStudio bundle from build 166 to build 167: enemy weapon weaknesses.

  * Enemy inspector > WEAPON DAMAGE (under WAND): every weapon and wand gets IMMUNE / RESIST (half) /
    NORMAL / WEAK (double). IMMUNE hits flash grey and say so; WEAK hits flash gold. ALL NORMAL resets.
    Saved on the enemy blueprint as weaponMul. Burn damage from a wand follows that wand's setting.
  * Boss WEAPON DAMAGE table: a weapon you never set now shows "-" (normal damage), not 0. It always
    did normal damage in play; the 0 was only a display mistake (new wands looked immune).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build167_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.58", "2.10.59"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "166", "167"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The enemy WEAPON DAMAGE panel. Inserted before bsEnemyWandEl.
CODE = r"""  // ---- Enemy weapon weaknesses (build 167) ----
  WEAK_PICKS = [[0, '\u2715', '#ff6f91', 'IMMUNE: this weapon does no damage.'], [0.5, '\u00bd', '#78a9ff', 'RESIST: half damage.'],
    [1, '1\u00d7', '#b6b0ca', 'NORMAL damage.'], [2, '2\u00d7', '#f8d66d', 'WEAK to it: double damage.']];
  bsEnemyWeakEl(cur) {
    const h = React.createElement, mul = (cur && cur.weaponMul) || {};
    const set = (id, v) => { const m = Object.assign({}, mul); if (v === 1) delete m[id]; else m[id] = v; this.setEnemyField('weaponMul', Object.keys(m).length ? m : null); };
    const rows = this.WEAPON_ORDER.filter(id => this.WEAPONS[id]).map(id => {
      const w = this.WEAPONS[id], v = mul[id] == null ? 1 : mul[id];
      return h('div', { key: id, style: { display: 'flex', alignItems: 'center', gap: '6px', padding: '4px 6px', border: '1px solid #191d33', borderRadius: '5px', background: '#161a2c' } },
        h('div', { style: { width: '20px', height: '20px', display: 'flex', alignItems: 'center', justifyContent: 'center', flex: '0 0 auto', opacity: v === 0 ? 0.4 : 1 } }, this.weaponGlyph(18, id)),
        h('span', { style: { flex: 1, minWidth: 0, fontSize: '9px', color: v === 0 ? '#5b6079' : '#b6b0ca', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } }, w.name),
        this.WEAK_PICKS.map(([m, l, col, hp]) => { const sel = v === m;
          return h('button', { key: String(m), title: hp, onClick: () => set(id, m), style: { padding: '3px 5px', minWidth: '26px', borderRadius: '3px', border: '1px solid ' + (sel ? col : '#2b3150'),
            background: sel ? 'rgba(255,255,255,0.06)' : '#20243b', color: sel ? col : '#5b6079', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l); }));
    });
    return h('div', null,
      h('div', { title: 'What hurts this enemy. IMMUNE = no damage, \u00bd = resists, \u00d72 = weak to it. Works for wands too.', style: { display: 'flex', alignItems: 'baseline', gap: '8px', margin: '16px 0 9px', cursor: 'help' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: '#f8d66d' } }, 'WEAPON DAMAGE'),
        h('span', { style: { fontSize: '8px', color: '#5b6079' } }, '\u2715 immune \u00b7 \u00bd resist \u00b7 2\u00d7 weak')),
      h('div', { style: { display: 'flex', flexDirection: 'column', gap: '4px' } }, rows),
      Object.keys(mul).length ? h('button', { onClick: () => this.setEnemyField('weaponMul', null), style: { marginTop: '7px', width: '100%', padding: '6px', border: '1px solid #2b3150', borderRadius: '4px', background: '#20243b', color: '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba ALL NORMAL') : null);
  }
  bsEnemyWandEl(curEnemy) {"""

SELF_TEST = r"""      // Build 167: enemy weakness multipliers - weak doubles, immune blocks, resist halves, unset is normal.
      {
        const keep = { re: this.runEnemies, ee: this.enemyEls };
        let r = [];
        try {
          const en = { hp: 10, px: 0, py: 0, wMul: { sword: 2, bow: 0, spear: 0.5 } };
          this.runEnemies = [en]; this.enemyEls = [];
          this.damageEnemy(0, 2, 0, 'sword'); r.push(en.hp);
          this.damageEnemy(0, 2, 0, 'bow'); r.push(en.hp);
          this.damageEnemy(0, 2, 0, 'spear'); r.push(en.hp);
          this.damageEnemy(0, 1, 0, 'dagger'); r.push(en.hp);
        } finally { this.runEnemies = keep.re; this.enemyEls = keep.ee; }
        ok('enemy weakness: x2 sword 10->6, immune bow stays 6, half spear ->5, unset dagger ->4', JSON.stringify(r) === '[6,6,5,4]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.59', color: '#f8d66d', rows: [
          ['Enemy weaknesses', 'Enemy inspector \u203a WEAPON DAMAGE: set each weapon or wand to IMMUNE, \u00bd (resist), NORMAL or \u00d72 (weak). Immune hits flash grey, weak hits flash gold.'],
          ['Boss weapon table', 'Weapons you never set now show \u201c\u2014\u201d (normal damage) instead of 0 \u2014 they always did normal damage in play.']
        ] },
"""

PATCHES = [
    ("  bsEnemyWandEl(curEnemy) {", CODE),
    # Run copies carry the multipliers and the name.
    ("poses: bp.poses || null, wandId: bp.wand || null };", "poses: bp.poses || null, wandId: bp.wand || null, wMul: bp.weaponMul || null, ename: bp.name || 'Enemy' };"),
    # Damage: multipliers for enemies, immunity for anyone, gold flash on a weakness.
    ("    if (en.boss && en.weaponDmg && weaponId && en.weaponDmg[weaponId] != null) eff = en.weaponDmg[weaponId];\n    if (en.boss && eff <= 0) {",
     "    if (en.boss && en.weaponDmg && weaponId && en.weaponDmg[weaponId] != null) eff = en.weaponDmg[weaponId];\n"
     "    let _weak = false;\n"
     "    if (!en.boss && en.wMul && weaponId && en.wMul[weaponId] != null) { const _m = Number(en.wMul[weaponId]) || 0; eff = dmg * _m; _weak = _m > 1; }\n"
     "    if (eff <= 0) {"),
    ("' can\\u2019t hurt ' + (en.name || 'the boss') + '!'", "' can\\u2019t hurt ' + (en.name || en.ename || 'the boss') + '!'"),
    ("    en.hp = (en.hp == null ? 2 : en.hp) - eff;\n    en.hurtUntil = t + 200;",
     "    en.hp = (en.hp == null ? 2 : en.hp) - eff;\n    en.hurtUntil = t + 200;\n"
     "    if (_weak) { if (el) { el.style.filter = 'brightness(1.8) drop-shadow(0 0 10px #f8d66d)'; setTimeout(() => { if (el) el.style.filter = ''; }, 180); }\n"
     "      if (!this._weakCd || t > this._weakCd) { this._weakCd = t + 900; this.log('Weak spot! ' + ((this.WEAPONS[weaponId] || {}).name || 'That') + ' hits ' + (en.ename || 'it') + ' double', '#f8d66d'); } }"),
    # Enemy inspector: the panel under WAND.
    ("      enemyWandEl: isEnemyActor ?", "      enemyWeakEl: isEnemyActor ? this.bsMenuSafe('enemy weakness', () => this.bsEnemyWeakEl(curEnemy)) : null,\n      enemyWandEl: isEnemyActor ?"),
    ('                {{ enemyWandEl }}\n', '                {{ enemyWandEl }}\n                {{ enemyWeakEl }}\n'),
    # Boss table: unset = "-" (normal), not 0.
    ("      const dmg = (boss.weaponDmg || {})[id] || 0;\n      const immune = dmg <= 0;\n      return { id: id, name: w.name, value: dmg, immune: immune,",
     "      const _raw = (boss.weaponDmg || {})[id];\n      const immune = _raw != null && _raw <= 0;\n      return { id: id, name: w.name, value: _raw == null ? '\u2014' : _raw, immune: immune,"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 167 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.58'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.58'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 166 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 167 bundle")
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
