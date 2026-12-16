"""Patch the spiralside.com BloomStudio bundle from build 135 to build 136: a fuller pause menu
(Equipment + Stats) and editable power-up / weapon pickup sprites.

  * EQUIPMENT panel: your current weapon (marked), every other weapon you're carrying, and every
    active power-up (Armor tier, Boots, Flippers, Gloves, Shield, Cape), each with its icon.
  * STATS panel (new): everything your HUD shows (health, coins, keys, bombs, ammo, missiles,
    doors, boss bar, timers, and any Logic variable badge such as lives), with the HUD's own
    icons, colours and show/hide rules. In the side-by-side layout it sits UNDER the panel before
    it (Equipment by default). Show / hide / reorder it in the Menu tool's PANELS list.
    Old menu designs get it added automatically.
  * Sprite Editor ENTITIES shelf: new "Power-up . <name>" looks, so power-up pickups (and their
    icons) can use your own sprites, like every other entity.
  * Weapon and power-up pickups drop the built-in glowing ring when you give them your own
    sprite, so your art is the whole pickup.
  * Three new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build136_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.27", "2.10.28"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "135", "136"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# --- Menu design: stats panel in the default, added to older saved designs. ---
OLD_DEFAULT_PANELS = "      panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }],"
NEW_DEFAULT_PANELS = "      panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }],"
OLD_MERGE_PANELS = "      panels: Array.isArray(d.panels) && d.panels.length ? d.panels : def.panels,"
NEW_MERGE_PANELS = ("      panels: Array.isArray(d.panels) && d.panels.length ? (d.panels.some(x => x && x.id === 'stats') ? d.panels : d.panels.concat([{ id: 'stats', on: true }])) : def.panels,")

# --- Equipment + Stats panels, and stacking Stats under the panel before it. ---
OLD_BLOCKS = """      equip: () => h('section', { key: 'equip', style: panelStyle }, h2('EQUIPMENT'), p((this.WEAPONS[s.weaponId] || {}).name || 'No weapon'),
        p('Health ' + (preview ? (s.playerHp || 3) : (this.hp ?? 0)) + ' / ' + (preview ? (s.playerHp || 3) : (this._maxHp ?? 0))))
    };
    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id]);
    const cols = d.layout === 'stack' ? 1 : Math.max(1, shown.length);"""
NEW_BLOCKS = """      equip: () => this.bsMenuEquip(d, preview, panelStyle, h2, textSt, shown.some(x => x.id === 'stats')),
      stats: () => this.bsMenuStats(d, preview, panelStyle, h2, textSt)
    };
    const shown = d.panels.filter(x => x && x.on !== false && blocks[x.id]);
    // Side by side: STATS joins the column of the panel before it (Equipment by default).
    const groups = [];
    shown.forEach(x => { if (d.layout !== 'stack' && x.id === 'stats' && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });
    const cols = d.layout === 'stack' ? 1 : Math.max(1, groups.length);"""
OLD_HUD_EL = "    const hud = h('div', { key: 'hud' + turn, className: 'bs-hud bs-menu', 'aria-label': 'Pause menu', style: hudStyle }, shown.map(x => blocks[x.id]()));"
NEW_HUD_EL = ("    const hud = h('div', { key: 'hud' + turn, className: 'bs-hud bs-menu', 'aria-label': 'Pause menu', style: hudStyle },\n"
              "      groups.map(g => g.length === 1 ? blocks[g[0].id]() : h('div', { key: 'col-' + g.map(x => x.id).join('-'), style: { display: 'flex', flexDirection: 'column', gap: gap + 'px', minWidth: 0 } }, g.map(x => blocks[x.id]()))));")

# Helper methods placed before bsPauseScreen's helpers.
HELPERS = r"""  // ---- Pause menu Equipment + Stats (build 136) ----
  BS_STAT_NAMES = { hp: 'Health', hearts: 'Health', coins: 'Coins', coins_left: 'Coins left', keys: 'Keys', bombs: 'Bombs', ammo: 'Ammo', missiles: 'Missiles',
    doors: 'Opened', kills: 'Kills', slimes_left: 'Enemies left', boss_hp: 'Boss', roomName: 'Room', roomTime: 'Time', seconds: 'Time', lives: 'Lives' };
  bsMenuLine(key, icon, label, value, textSt, extra) {
    // One row: icon, label, value (value pushed right), aligned to the TEXT style.
    const h = React.createElement;
    return h('div', { key, style: Object.assign({}, textSt, { display: 'flex', alignItems: 'center', gap: '8px', margin: '6px 0 0' }, extra || {}) },
      icon != null ? h('span', { style: { display: 'inline-flex', width: '22px', height: '22px', flex: '0 0 22px', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' } }, icon) : null,
      h('span', { style: { flex: '1 1 auto', minWidth: 0 } }, label),
      value != null ? h('span', { style: { flex: '0 0 auto' } }, value) : null);
  }
  bsMenuSub(txt, textSt) {
    // Small sub-heading inside a panel (WEAPONS / POWER-UPS).
    return React.createElement('div', { key: 'sub-' + txt, style: Object.assign({}, textSt, { margin: '10px 0 0', fontSize: '0.72em', letterSpacing: '1px', opacity: 0.55 }) }, txt);
  }
  bsMenuEquip(d, preview, panelStyle, h2, textSt, hasStats) {
    // EQUIPMENT: weapons carried (current one marked) and active power-ups.
    const h = React.createElement, s = this.state, g = s.gear || {};
    const ids = (!preview && this.runWeapons && this.runWeapons.length) ? this.runWeapons : [s.weaponId || 'sword'];
    const rows = [this.bsMenuSub('WEAPONS', textSt)];
    ids.forEach(id => { const w = this.WEAPONS[id]; if (!w) return;
      rows.push(this.bsMenuLine('w-' + id, this.weaponGlyph(20, id), w.name, id === s.weaponId ? '\u25c2' : null, textSt, id === s.weaponId ? null : { opacity: 0.6 })); });
    if (rows.length === 1) rows.push(this.bsMenuLine('w-none', null, 'No weapon', null, textSt));
    rows.push(this.bsMenuSub('POWER-UPS', textSt));
    const gear = (this.GEAR || []).filter(it => this.gearIsActive(it));
    gear.forEach(it => rows.push(this.bsMenuLine('g-' + it.id, this.gearSymGlyph(20, it.id), it.name, it.tiered ? (it.tierNames || [])[g.tunic || 0] : null, textSt)));
    if (!gear.length) rows.push(this.bsMenuLine('g-none', null, 'None yet', null, textSt, { opacity: 0.5 }));
    if (!hasStats) {
      const hp = preview ? (s.playerHp || 3) : (this.hp ?? 0), mx = preview ? (s.playerHp || 3) : (this._maxHp ?? 0);
      rows.push(this.bsMenuLine('hp', '\u2665', 'Health', hp + ' / ' + mx, textSt));
    }
    return h('section', { key: 'equip', style: panelStyle }, h2('EQUIPMENT'), rows);
  }
  bsMenuStatRows(preview) {
    // Every stat the HUD shows: [{ id, icon, color, label, value }], same show/hide rules as the HUD.
    const s = this.state, cfg = this.hudCfg(), out = [];
    const val = name => {
      if (preview && (name === 'hp' || name === 'hearts' || name === 'hpMax')) return s.playerHp || 3;
      return this.getVar(name);
    };
    const num = v => (typeof v === 'string' ? v : String(Math.round(Number(v) || 0)));
    this.HUD_ZONES.forEach(z => ((cfg.zones || {})[z] || []).forEach(b => {
      if (!b || b.kind === 'button') return;
      const color = this.hudColor(b.color);
      if (b.kind === 'list') {
        if (b.of === 'timers') (this.runTimers || []).filter(t => t.hud).forEach(t => {
          const sec = Math.max(0, Math.ceil(t.value || 0));
          out.push({ id: 'tm-' + t.id, icon: '\u23f1', color, label: t.name || 'Timer', value: Math.floor(sec / 60) + ':' + ('0' + (sec % 60)).slice(-2) });
        });
        return;
      }
      if (!b.bind || b.bind === 'playState' || b.bind === 'weapon') return;
      const v = val(b.bind);
      if (!this.hudVisible(b, v)) return;
      let value;
      if (b.kind === 'pips' || b.kind === 'bar') value = num(v) + ' / ' + num(val(b.max || (b.bind + 'Max')));
      else if (b.kind === 'fraction') value = num(v) + ' / ' + num(val(b.of));
      else if (b.kind === 'flag') value = v ? 'YES' : 'NO';
      else if (b.kind === 'timer') { const sec = Math.max(0, Math.round(Number(v) || 0)); value = Math.floor(sec / 60) + ':' + ('0' + (sec % 60)).slice(-2); }
      else value = num(v);
      let label = this.BS_STAT_NAMES[b.bind] || b.text || b.bind;
      if (b.kind === 'bar' && b.label) { const nm = this.getVar(b.label); if (nm) label = String(nm); }
      out.push({ id: b.id, icon: b.icon || '\u2022', color, label, value });
    }));
    return out;
  }
  bsMenuStats(d, preview, panelStyle, h2, textSt) {
    // STATS: the HUD's numbers, with its icons and colours.
    const h = React.createElement;
    const rows = this.bsMenuStatRows(preview).map(r => this.bsMenuLine('st-' + r.id, h('span', { style: { color: r.color, fontSize: '1.05em' } }, r.icon), r.label, r.value, textSt));
    if (!rows.length) rows.push(this.bsMenuLine('st-none', null, 'Nothing on the HUD yet', null, textSt, { opacity: 0.5 }));
    return h('section', { key: 'stats', style: panelStyle }, h2('STATS'), rows);
  }
  // ---- Menu scaling (build 134) ----"""

# --- Sprite Editor looks: power-ups. ---
OLD_LOOKS = "    Object.keys(this.WEAPONS || {}).forEach(id => out.push({ key: 'weapon:' + id, kind: 'weapon', weapon: id, state: '', label: 'Weapon \\u00b7 ' + ((this.WEAPONS[id] || {}).name || id) }));"
NEW_LOOKS = (OLD_LOOKS + "\n"
             "    (this.GEAR || []).forEach(it => out.push({ key: 'gear:' + it.id, kind: 'gear', gear: it.id, state: '', label: 'Power-up \\u00b7 ' + (it.name || it.id) }));")
OLD_DEFLOOK = "    try { g = e.kind === 'weapon' ? this.weaponGlyph(size, e.weapon) :"
NEW_DEFLOOK = "    try { g = e.kind === 'gear' ? this.gearSymGlyph(size, e.gear) : e.kind === 'weapon' ? this.weaponGlyph(size, e.weapon) :"

# --- Pickups: no ring when the item has your own sprite. ---
OLD_PICKUP = """  pickupGlyph(size, ent) {
    const inner ="""
NEW_PICKUP = """  pickupGlyph(size, ent) {
    // Your own sprite is the whole pickup (build 136): skip the built-in ring.
    if (!this._noSkin && this._skinIdx(ent.type === 'weapon' ? 'weapon:' + ent.weapon : 'gear:' + ent.gear) >= 0)
      return ent.type === 'weapon' ? this.weaponGlyph(size, ent.weapon) : this.gearSymGlyph(size, ent.gear);
    const inner ="""

# --- Menu inspector: STATS in the PANELS list. ---
OLD_PNAMES = "    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT' };"
NEW_PNAMES = "    const pNames = { map: 'MAP', menu: 'MENU', equip: 'EQUIPMENT', stats: 'STATS (under the panel above)' };"

# Three checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Menu Equipment + Stats and power-up looks (2.10.28).
      {
        const keep = this.state.menuDesign;
        this.state.menuDesign = { panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }] };
        ok('menu: old designs gain a STATS panel', this.bsMenuDesign().panels.some(x => x.id === 'stats'), this.bsMenuDesign().panels);
        this.state.menuDesign = keep;
        const rows = this.bsMenuStatRows(true).map(r => r.id);
        ok('menu: STATS lists the HUD stats', rows.indexOf('coins') >= 0 && rows.indexOf('keys') >= 0 && rows.indexOf('hp') >= 0, rows);
        ok('looks: power-ups can be skinned', this.bsEntityLooks().some(e => e.key === 'gear:boots'), this.bsEntityLooks().filter(e => e.kind === 'gear').length);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.28', color: '#59e391', rows: [
          ['Pause menu: Equipment + Stats', 'EQUIPMENT lists your weapons and active power-ups; the new STATS panel (under Equipment) shows everything on your HUD \u2014 health, coins, keys, bombs, ammo, timers, lives\u2026'],
          ['Power-up sprites', 'Sprite \u2192 ENTITIES now lists Power-up looks. Weapon and power-up pickups with your own sprite drop the built-in ring.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 136 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch(OLD_DEFAULT_PANELS, NEW_DEFAULT_PANELS)
    patch(OLD_MERGE_PANELS, NEW_MERGE_PANELS)
    patch(OLD_BLOCKS, NEW_BLOCKS)
    patch(OLD_HUD_EL, NEW_HUD_EL)
    patch("  // ---- Menu scaling (build 134) ----", HELPERS)
    patch(OLD_LOOKS, NEW_LOOKS)
    patch(OLD_DEFLOOK, NEW_DEFLOOK)
    patch(OLD_PICKUP, NEW_PICKUP)
    patch(OLD_PNAMES, NEW_PNAMES)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.27'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.27'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 135 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 136 bundle")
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
