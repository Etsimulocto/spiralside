"""Patch the spiralside.com BloomStudio bundle from build 229 to build 230: powers in Map and Actor.

  * Map > POWER-UP PICKUP: a POWERS list under the gear, so every power (the six new ones too) can
    be placed from any room template, not only the side-scroll palette. The list stays open while a
    power brush is picked.
  * Actor > inspector: a POWERS grid under GEAR -- tap to make the hero start with a power.
  * Actor > Player viewport, EQUIPMENT column: POWERS cards (n/10 at start), tap to toggle.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build230_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.14.0", "2.14.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "229", "230"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Powers in Map and Actor (build 230) ----
  bsStartPow(id) {
    // Toggle "the hero starts with this power" (Project abilities).
    const on = !!(this.state.abilities || {})[id], nm = this.POWER_NAMES[id] || id;
    this.setState(st => ({ abilities: Object.assign({}, st.abilities || {}, { [id]: !on }) }));
    setTimeout(() => this.saveState(), 0);
    this.log(nm + ' at start \u2192 ' + (!on ? 'ON' : 'OFF'), (this.POWER_INFO[id] || ['#37d0ff'])[0]);
  }
  bsMapPowerPicks() {
    // Map > POWER-UP PICKUP: one row per power; picking it arms the power-up brush.
    const h = React.createElement, s = this.state;
    return h('div', { 'data-map-powers': '1', style: { marginTop: '10px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#37d0ff', margin: '0 0 7px' } }, 'POWERS'),
      h('div', { style: { display: 'flex', flexDirection: 'column', gap: '6px' } }, this.REWARD_POWERS.map(([id, label]) => {
        const I = this.POWER_INFO[id] || ['#37d0ff', '?', ''], sel = s.brushKind === 'powerup' && s.brushPower === id;
        return h('button', { key: id, type: 'button', title: I[2], onClick: () => { this.setState({ brushKind: 'powerup', brushPower: id }); this.log('Power-up pickup \u2192 ' + label + ' ' + I[1], I[0]); },
          style: { display: 'flex', alignItems: 'center', gap: '9px', width: '100%', padding: '8px 10px', borderRadius: '5px', border: '1px solid ' + (sel ? I[0] : '#2b3150'), background: sel ? 'rgba(255,255,255,0.05)' : '#20243b', color: sel ? '#f7f3ff' : '#b6b0ca', cursor: 'pointer', textAlign: 'left', fontFamily: 'inherit', boxShadow: sel ? '0 0 10px ' + I[0] + '55' : 'none' } },
          h('span', { style: { width: '22px', textAlign: 'center', fontSize: '16px', lineHeight: 1, color: I[0] } }, I[1]),
          h('span', { style: { fontSize: '10px' } }, label),
          h('span', { style: { fontSize: '8px', letterSpacing: '0.5px', color: '#5b6079', marginLeft: 'auto' } }, 'power'));
      })));
  }
  bsActorPowerGrid() {
    // Actor inspector: POWERS grid under GEAR (start with it).
    const h = React.createElement, ab = this.state.abilities || {};
    return h('div', { 'data-actor-powers': '1' },
      h('div', { title: 'The hero starts the game with these powers. Place power-ups on the map to find them instead.', style: { display: 'flex', alignItems: 'baseline', gap: '8px', margin: '18px 0 9px', cursor: 'help' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: '#37d0ff' } }, 'POWERS'),
        h('span', { style: { fontSize: '8px', color: '#5b6079' } }, 'start with')),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '7px' } }, this.REWARD_POWERS.map(([id, label]) => {
        const I = this.POWER_INFO[id] || ['#37d0ff', '?', ''], on = !!ab[id];
        return h('button', { key: id, type: 'button', title: I[2], onClick: () => this.bsStartPow(id),
          style: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', padding: '9px 4px', borderRadius: '6px', border: '2px solid ' + (on ? I[0] : '#2b3150'), background: on ? 'rgba(255,255,255,0.05)' : '#20243b', color: on ? '#f7f3ff' : '#8f93af', cursor: 'pointer', fontFamily: 'inherit', boxShadow: on ? '0 0 12px ' + I[0] + '55' : 'none' } },
          h('div', { style: { width: '26px', height: '26px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '18px', lineHeight: 1, color: on ? I[0] : '#5b6079' } }, I[1]),
          h('span', { style: { fontSize: '9px', letterSpacing: '0.3px', textAlign: 'center', lineHeight: 1.2 } }, label),
          h('span', { style: { fontSize: '8px', letterSpacing: '0.5px', color: '#7a7f9c' } }, on ? 'At start' : 'Tap on'));
      })));
  }
  bsPowerCards() {
    // Actor > Player viewport: POWERS cards under the equipment.
    const h = React.createElement, ab = this.state.abilities || {};
    const n = this.REWARD_POWERS.filter(p => ab[p[0]]).length;
    return h('div', { 'data-power-cards': '1', style: { marginTop: '16px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#37d0ff', marginBottom: '10px', textAlign: 'center' } }, 'POWERS \u00b7 ' + n + '/' + this.REWARD_POWERS.length + ' AT START'),
      h('div', { style: { display: 'flex', flexDirection: 'column', gap: '6px' } }, this.REWARD_POWERS.map(([id, label]) => {
        const I = this.POWER_INFO[id] || ['#37d0ff', '?', ''], on = !!ab[id];
        return h('button', { key: id, type: 'button', title: I[2] + ' \u2014 click: start with it', onClick: () => this.bsStartPow(id),
          style: { display: 'flex', alignItems: 'center', gap: '9px', padding: '7px 10px', borderRadius: '5px', border: '1px solid ' + (on ? I[0] : '#23283f'), background: on ? 'rgba(255,255,255,0.04)' : 'transparent', opacity: on ? 1 : 0.55, cursor: 'pointer', fontFamily: 'inherit', textAlign: 'left' } },
          h('span', { style: { fontSize: '15px', lineHeight: 1, width: '20px', textAlign: 'center', color: on ? I[0] : '#5b6079' } }, I[1]),
          h('span', { style: { fontSize: '10px', flex: 1, color: on ? '#e7e2f5' : '#8f93af' } }, label),
          h('span', { style: { fontSize: '8px', letterSpacing: '1px', color: on ? I[0] : '#5b6079' } }, on ? 'AT START' : 'FIND IT'));
      })));
  }
"""

SELF_TEST = r"""      // Build 230: powers lists in Map and Actor cover every power.
      {
        const g = this.bsActorPowerGrid(), c = this.bsPowerCards(), m = this.bsMapPowerPicks();
        const n = this.REWARD_POWERS.length;
        const r = [g.props.children[1].props.children.length === n, c.props.children[1].props.children.length === n, m.props.children[1].props.children.length === n];
        ok('powers listed in Map pickup, Actor grid and Actor viewport', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.14.1', color: '#37d0ff', rows: [
          ['Powers in Map and Actor', 'Map \u203a POWER-UP PICKUP lists every power under the gear, in any room. Actor has a POWERS grid under GEAR and POWERS cards in the Player viewport \u2014 tap one to make the hero start with it.']
        ] },
"""

PATCHES = [
    ("  bsStatusItems(", CODE + "  bsStatusItems("),
    ("      showGearPicker: mode === 'map' && s.brushKind === 'gear',", "      showGearPicker: mode === 'map' && (s.brushKind === 'gear' || s.brushKind === 'powerup'),\n      mapPowerPicksEl: (mode === 'map' && (s.brushKind === 'gear' || s.brushKind === 'powerup')) ? this.bsMapPowerPicks() : null,"),
    ("        const sel = s.pickupGear === it.id;\n", "        const sel = s.brushKind === 'gear' && s.pickupGear === it.id;\n"),
    ('                  </sc-for>\n                </div>\n                <div title="Walk over it in Play mode to gain that power-up.',
     '                  </sc-for>\n                </div>\n                {{ mapPowerPicksEl }}\n                <div title="Walk over it in Play mode to gain that power-up.'),
    ('<div title="edit the hero sprite" style="display:flex;align-items:baseline;gap:8px;margin:16px 0 9px;cursor:help">',
     '{{ actorPowerGridEl }}\n              <div title="edit the hero sprite" style="display:flex;align-items:baseline;gap:8px;margin:16px 0 9px;cursor:help">'),
    ("      gearTuneEl: this.bsGearTuneUI(),\n", "      gearTuneEl: this.bsGearTuneUI(),\n      actorPowerGridEl: this.bsActorPowerGrid(),\n      powerCardsEl: this.bsPowerCards(),\n"),
    ("                {{ gearTuneEl }}\n", "                {{ powerCardsEl }}\n                {{ gearTuneEl }}\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 230 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.14.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.14.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 229 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 230 bundle")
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
