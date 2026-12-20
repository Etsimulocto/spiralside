"""Patch the spiralside.com BloomStudio bundle from build 227 to build 228: GEAR TUNING sliders.

  Actor > Player viewport, EQUIPMENT column, under the cape box: a GEAR TUNING box, like the cape's.
  * Armor:    hearts off per tier (default 1) and the least a hit can do (default 1/4 heart).
  * Boots:    move speed % (default 155%).
  * Flippers: swim speed % (100% = today's 60% top-down / 70% side-scroll) and side-scroll stroke %.
  * Gloves:   bonus damage per strike (default +1) and SMASHES BOULDERS on / off.
  * Shield:   push-back in pixels (default 22) and guard time after a block (default 0.5 s).
  Every slider has a reset. Defaults match the engine before this build exactly. Saved with the
  project (autosave, .bloom.json, cloud). Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build228_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.7", "2.13.8"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "227", "228"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- GEAR TUNING (build 228) ----
  // [key, label, min, max, step, default, unit, gear id, colour]
  GEAR_TUNE_DEF = [
    ['armorPer', 'Per tier', 0.25, 3, 0.25, 1, 'hearts', 'tunic', '#59e391'],
    ['armorMin', 'Least hit', 0, 1, 0.25, 0.25, 'hearts', 'tunic', '#59e391'],
    ['boots', 'Speed', 100, 300, 5, 155, '%', 'boots', '#f8d66d'],
    ['swim', 'Swim speed', 30, 250, 5, 100, '%', 'fins', '#78a9ff'],
    ['stroke', 'Stroke', 50, 200, 5, 100, '%', 'fins', '#78a9ff'],
    ['glove', 'Bonus dmg', 0, 5, 1, 1, '', 'gauntlet', '#ff9d5c'],
    ['shieldPush', 'Push-back', 0, 96, 2, 22, 'px', 'shield', '#cfe3ff'],
    ['shieldGuard', 'Guard', 0, 2000, 100, 500, 'ms', 'shield', '#cfe3ff']
  ];
  gearTune() {
    // Clamped tuning values (defaults = the engine before build 228).
    const g = this.state.gearTune || {}, out = {};
    this.GEAR_TUNE_DEF.forEach(([k, , mn, mx, , df]) => { const v = Number(g[k]); out[k] = g[k] == null || isNaN(v) ? df : Math.max(mn, Math.min(mx, v)); });
    out.boulder = g.boulder !== false;
    return out;
  }
  bsArmorDmg(raw) {
    // Damage after armour: each tier takes armorPer hearts off, never below armorMin.
    const T = this.gearTune(), tier = (this.state.gear || {}).tunic || 0;
    return Math.max(T.armorMin, raw - tier * T.armorPer);
  }
  bsGearTuneSet(k, v) {
    this.setState(s => { const g = Object.assign({}, s.gearTune || {}); if (v == null) delete g[k]; else g[k] = v; return { gearTune: g }; });
    clearTimeout(this._gtT); this._gtT = setTimeout(() => this.saveState(), 300);
  }
  bsGearTuneUI() {
    // The GEAR TUNING box (Actor > Player viewport, equipment column).
    const h = React.createElement, s = this.state, T = this.gearTune(), own = s.gearTune || {}, gear = s.gear || {};
    const fmt = (v, u) => u === 'ms' ? (v / 1000) + 's' : u === '' ? '+' + v : v + (u === 'hearts' ? ' \u2665' : u);
    const row = ([k, label, mn, mx, st, df, u, , col]) => h('div', { key: k, style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' } },
      h('span', { style: { fontSize: '9px', color: '#8f93af', flex: '0 0 64px' } }, label),
      h('input', { type: 'range', min: mn, max: mx, step: st, value: T[k], onChange: e => this.bsGearTuneSet(k, Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: col } }),
      h('span', { style: { fontSize: '10px', color: col, flex: '0 0 46px', textAlign: 'right' } }, fmt(T[k], u)),
      h('button', { type: 'button', title: 'Back to default (' + fmt(df, u) + ')', onClick: () => this.bsGearTuneSet(k, null),
        style: { flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: own[k] != null ? '#f8d66d' : '#3a3f5c', cursor: 'pointer', fontSize: '11px' } }, '\u21ba'));
    const blocks = this.GEAR.filter(it => it.id !== 'cape').map(it => {
      const rows = this.GEAR_TUNE_DEF.filter(r => r[7] === it.id);
      const on = it.tiered ? (gear.tunic || 0) > 0 : !!gear[it.id];
      const extra = it.id === 'gauntlet' ? h('label', { key: 'bo', style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '9px', color: '#8f93af', cursor: 'pointer' } },
        h('input', { type: 'checkbox', checked: T.boulder, onChange: e => this.bsGearTuneSet('boulder', e.target.checked ? null : false), style: { accentColor: it.color } }), 'Smashes boulders') : null;
      return h('div', { key: it.id, style: { padding: '8px 0 4px', borderTop: '1px solid #23283f' } },
        h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: on ? it.color : '#5b6079', marginBottom: '6px' } }, it.sym + '  ' + this.gearName(it.id).toUpperCase() + (on ? '' : '  \u00b7 not equipped')),
        rows.map(row), extra);
    });
    return h('div', { 'data-gear-tune': '1', style: { margin: '12px 0 0', padding: '11px', border: '1px solid #2b3150', borderRadius: '4px', background: 'rgba(120,169,255,0.04)', textAlign: 'left' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#78a9ff', marginBottom: '6px' } }, 'GEAR TUNING'),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginBottom: '4px' } }, 'How strong each piece is once the hero has it. \u21ba = default.'),
      blocks);
  }
"""

SELF_TEST = r"""      // Build 228: gear tuning defaults match the old numbers, clamp, and armour maths.
      {
        const keep = { t: this.state.gearTune, g: this.state.gear };
        let r = [];
        try {
          this.state.gearTune = null; const D = this.gearTune();
          r.push(D.boots === 155, D.armorPer === 1, D.armorMin === 0.25, D.glove === 1, D.shieldPush === 22, D.shieldGuard === 500, D.swim === 100, D.boulder === true);
          this.state.gear = Object.assign({}, keep.g, { tunic: 2 }); r.push(this.bsArmorDmg(3) === 1, this.bsArmorDmg(1) === 0.25);
          this.state.gearTune = { armorPer: 0.5, armorMin: 0, boots: 999 }; r.push(this.bsArmorDmg(3) === 2, this.gearTune().boots === 300);
        } finally { this.state.gearTune = keep.t; this.state.gear = keep.g; }
        ok('gear tuning: defaults, clamp, armour maths', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.8', color: '#78a9ff', rows: [
          ['Gear tuning', 'Actor \u203a Player viewport, under the gear list: GEAR TUNING sliders for every piece \u2014 Armor (hearts off per tier, least hit), Boots (speed), Flippers (swim speed, stroke), Gloves (bonus damage, smashes boulders) and Shield (push-back, guard time). Each has \u21ba; the defaults are the old numbers.']
        ] },
"""

PATCHES = [
    ("  capeTune() {", CODE + "  capeTune() {"),
    ("(gear.boots ? 1.55 : 1)", "(gear.boots ? this.gearTune().boots / 100 : 1)"),
    ("pbase *= 0.6;", "pbase *= 0.6 * this.gearTune().swim / 100;"),
    ("    if (inWater) spd *= 0.7;\n", "    if (inWater) spd *= 0.7 * (this._petMove ? 1 : this.gearTune().swim / 100);\n"),
    ("      if (jumpEdge) { this._vy = -235; this._jumpBuf = 0; this._jumping = false; this.sfx('jump'); }",
     "      if (jumpEdge) { this._vy = -235 * (this._petMove ? 1 : this.gearTune().stroke / 100); this._jumpBuf = 0; this._jumping = false; this.sfx('jump'); }"),
    ("const atkBonus = (this.state.gear || {}).gauntlet ? 1 : 0;", "const atkBonus = (this.state.gear || {}).gauntlet ? this.gearTune().glove : 0;"),
    ("if ((this.state.gear || {}).gauntlet) {", "if ((this.state.gear || {}).gauntlet && this.gearTune().boulder) {"),
    ("(atkBonus ? ' (+1 gauntlet)' : '')", "(atkBonus ? ' (+' + atkBonus + ' gloves)' : '')"),
    ("this._invulnUntil = t + 500; this.sfx('attack');", "this._invulnUntil = t + this.gearTune().shieldGuard; this.sfx('attack');"),
    ("en.px += (dxp / klen) * 22; en.py += (dyp / klen) * 22;", "{ const _sp = this.gearTune().shieldPush; en.px += (dxp / klen) * _sp; en.py += (dyp / klen) * _sp; }"),
    ("desc:'Move ~55% faster across every room \\u2014 cover ground in a blink.' },", "desc:'Move faster across every room (SPEED in GEAR TUNING, 155% by default).' },"),
    ("desc:'+1 damage on every weapon strike \\u2014 makes fast weapons bite and heavy ones brutal.' },", "desc:'Bonus damage on every weapon strike (+1 by default) and they smash boulders \\u2014 both in GEAR TUNING.' },"),
    ("desc:'Body armor. Each tier shaves one more heart off every contact hit \\u2014 T1 \\u22121, T2 \\u22122, T3 \\u22123.' },", "desc:'Body armor. Each tier takes hearts off every hit (1 per tier by default, never below \\u00bc) \\u2014 set in GEAR TUNING.' },"),
    ("      capeOn: !!((s.gear || {}).cape),\n", "      capeOn: !!((s.gear || {}).cape),\n      gearTuneEl: this.bsGearTuneUI(),\n"),
    ("                </div>\n                </sc-if>\n              </div>\n            </sc-if>\n          </div>\n          </div>\n        </sc-if>\n        <sc-if value=\"{{ showLogic }}\"",
     "                </div>\n                </sc-if>\n                {{ gearTuneEl }}\n              </div>\n            </sc-if>\n          </div>\n          </div>\n        </sc-if>\n        <sc-if value=\"{{ showLogic }}\""),
    ("'capeFall','capeTime',", "'capeFall','capeTime','gearTune',"),
    ("      capeTime: this.state.capeTime,\n", "      capeTime: this.state.capeTime,\n      gearTune: this.state.gearTune || null,\n"),
    ("          if (typeof d.capeTime === 'number') next.capeTime = d.capeTime;\n", "          if (typeof d.capeTime === 'number') next.capeTime = d.capeTime;\n          if (d.gearTune && typeof d.gearTune === 'object') next.gearTune = d.gearTune;\n"),
]

MULTI = [
    ("Math.max(0.25, raw - (gear.tunic || 0))", "this.bsArmorDmg(raw)", 4),
    ("((this.state.gear || {}).boots ? 1.55 : 1)", "((this.state.gear || {}).boots ? this.gearTune().boots / 100 : 1)", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 228 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.7'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.7'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 227 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 228 bundle")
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
