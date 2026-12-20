"""Patch the spiralside.com BloomStudio bundle from build 221 to build 222: LOOKS in Logic (stage 3).

  New Logic group LOOKS:
  * THEN  Put the hero in an outfit (an outfit, BASE street clothes, or AUTO = back to the WHEN rules)
  * THEN  Wear a part / Take a part off (any Parts-shelf piece, rules or not)
  * THEN  Looks back to the WHEN rules
  * THEN  Take gear away (GIVE group - the missing partner of Give gear)
  * WHEN  Gain gear / a power / a weapon  (pick one, or any) - fires however it arrives
  * WHEN  Lose (or switch off) gear / a power / a weapon
  * WHEN  The hero changes outfit (pick one, or any)
  Overrides live in the save file's record, so a scripted costume survives save / load.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build222_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.1", "2.13.2"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "221", "222"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- LOOKS in Logic (build 222) ----
  bsLookOv(fn) {
    // Change the scripted look overrides (kept in the save file's record).
    const C = this._collected = this._collected || {};
    const cur = Object.assign({}, C.__look || {});
    const nx = fn(cur);
    C.__look = (nx && typeof nx === 'object') ? nx : cur;
    this._animPK = null;
  }
  bsLookWatch() {
    // Once a frame in play: fire gain / lose / outfit-changed triggers from what actually changed.
    if (!this._playing) return;
    const s = this.state, codes = [];
    Object.keys(s.gear || {}).forEach(k => { if ((s.gear || {})[k]) codes.push('gear:' + k); });
    Object.keys(this._runAbilities || {}).forEach(k => { if (this._runAbilities[k] && this.REWARD_POWERS.some(p => p[0] === k)) codes.push('power:' + k); });
    ((this.runWeapons && this.runWeapons.length) ? this.runWeapons : [s.weaponId]).forEach(w => { if (w) codes.push('weapon:' + w); });
    const now = new Set(codes), prev = this._ownPrev;
    this._ownPrev = now;
    if (prev) {
      now.forEach(c => { if (!prev.has(c)) this.fireEvent('gain_item', { pick: c }); });
      prev.forEach(c => { if (!now.has(c)) this.fireEvent('lose_item', { pick: c }); });
    }
    const oid = this._lookOutfit ? this._lookOutfit.id : '__base';
    if (this._outfitPrev != null && this._outfitPrev !== oid) this.fireEvent('outfit_changed', { pick: oid });
    this._outfitPrev = oid;
  }
"""

PICKS = r"""    else if (kind === 'items') out = this.bsLookCondOpts().filter(o => o[2] !== 'VARIABLES').map(o => ({ value: o[0], label: o[2].split(' ')[0] + ' \u00b7 ' + o[1] }));
    else if (kind === 'outfits') out = [{ value: '__base', label: 'BASE (street clothes)' }].concat(((this.state.heroLooks || {}).outfits || []).map(o => ({ value: o.id, label: o.name || 'Outfit' })));
    else if (kind === 'outfitsx') out = [{ value: '__auto', label: 'AUTO \u00b7 follow the WHEN rules' }, { value: '__base', label: 'BASE (street clothes)' }].concat(((this.state.heroLooks || {}).outfits || []).map(o => ({ value: o.id, label: o.name || 'Outfit' })));
    else if (kind === 'parts') { const P = this.bsParts(); out = Object.keys(P).map(k => ({ value: k, label: (P[k].slot || '').toUpperCase() + ' \u00b7 ' + P[k].name })); }
"""

ACT_CASES = r"""      case 'take_gear': if (v) this.setState(s => ({ gear: Object.assign({}, s.gear, { [v]: v === 'tunic' ? 0 : false }) }), () => this.updateHud()); return true;
      case 'set_outfit': this.bsLookOv(o => { o.outfit = (!v || v === '__auto') ? null : (v === '__base' ? 'base' : v); return o; }); return true;
      case 'wear_part': if (v) this.bsLookOv(o => { o.wear = Object.assign({}, o.wear || {}, { [v]: true }); if (o.hide) { o.hide = Object.assign({}, o.hide); delete o.hide[v]; } return o; }); return true;
      case 'remove_part': if (v) this.bsLookOv(o => { o.hide = Object.assign({}, o.hide || {}, { [v]: true }); if (o.wear) { o.wear = Object.assign({}, o.wear); delete o.wear[v]; } return o; }); return true;
      case 'reset_look': this.bsLookOv(() => ({})); return true;
"""

SELF_TEST = r"""      // Build 222: LOOKS overrides from Logic (outfit / wear / remove / reset) and the new picks.
      {
        const keep = { run: this.state.running, L: this.state.heroLooks, col: this._collected, pv: this.state.lookPv, play: this._playing };
        let r = [];
        try {
          this.state.running = true; this._playing = false; this._collected = {}; this.state.lookPv = {};
          this.state.heroLooks = { outfits: [{ id: 'o1', name: 'Suit', when: ['gear:nope'], poses: {} }], parts: [{ id: 'p1', part: 'X|y', when: [] }] };
          this.bsLogicAction({ do: 'set_outfit', val: 'o1' }); this.bsLookPoses(); r.push(this._lookOutfit && this._lookOutfit.id === 'o1');
          this.bsLogicAction({ do: 'set_outfit', val: '__base' }); this.bsLookPoses(); r.push(!this._lookOutfit);
          this.bsLogicAction({ do: 'remove_part', val: 'X|y' }); this.bsLookPoses(); r.push(!(this._lookParts || []).length);
          this.bsLogicAction({ do: 'reset_look' }); this.bsLookPoses(); r.push((this._lookParts || []).length === 1 && !this._lookOutfit);
          r.push(this.bsLogicPickOpts('items').some(o => o.value === 'gear:boots'), this.bsLogicPickOpts('outfitsx')[0].value === '__auto',
            ['gain_item', 'lose_item', 'outfit_changed'].every(id => this.LOGIC_EVENTS.some(e => e.id === id)), ['set_outfit', 'wear_part', 'remove_part', 'reset_look', 'take_gear'].every(id => this.LOGIC_ACTIONS.some(a => a.id === id)));
        } finally { this.state.running = keep.run; this.state.heroLooks = keep.L; this._collected = keep.col; this.state.lookPv = keep.pv; this._playing = keep.play; }
        ok('LOOKS in Logic: outfit / part overrides, picks and new triggers', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.2', color: '#ff75bd', rows: [
          ['Looks in Logic', 'New LOOKS group. THEN: put the hero in an outfit (or BASE, or AUTO = back to the rules), wear / take off a part, looks back to the rules. WHEN: gain gear / a power / a weapon, lose one, the hero changes outfit. Plus THEN \u203a Take gear away.']
        ] },
"""

PATCHES = [
    ("  bsLookCondOpts() {", CODE + "  bsLookCondOpts() {"),
    ("    const outfit = (L.outfits || []).find(o => o && okWhen(o.when)) || null;",
     "    const O = s.running ? (((this._collected || {}).__look) || {}) : {};   // build 222: Logic overrides (play only)\n"
     "    const ruled = (L.outfits || []).find(o => o && okWhen(o.when)) || null;\n"
     "    const outfit = O.outfit === 'base' ? null : (O.outfit ? ((L.outfits || []).find(o => o && o.id === O.outfit) || ruled) : ruled);"),
    ("    const parts = (L.parts || []).filter(p => p && p.part && okWhen(p.when));",
     "    const hide = O.hide || {}, parts = (L.parts || []).filter(p => p && p.part && okWhen(p.when) && !hide[p.part]);\n"
     "    const wearK = Object.keys(O.wear || {}).filter(k => !parts.some(p => p.part === k));\n"
     "    if (wearK.length) { const SH = this.bsParts(); wearK.forEach(k => { if (SH[k]) parts.push({ id: 'lw_' + k, part: k, behind: /cape|wing/i.test(SH[k].slot || '') }); }); }"),
    ("    if (!out.length) out = [{ value: '', label: kind === 'cards' ?", PICKS + "    if (!out.length) out = [{ value: '', label: kind === 'cards' ?"),
    ("      case 'give_gear': if (v) this.giveQuestReward({ kind: 'gear', value: v, amount: 1 }); return true;\n",
     "      case 'give_gear': if (v) this.giveQuestReward({ kind: 'gear', value: v, amount: 1 }); return true;\n" + ACT_CASES),
    ("    { id:'give_gear',  label:'Give gear',       arg:'pick', pick:'gear', g:'GIVE' },\n",
     "    { id:'give_gear',  label:'Give gear',       arg:'pick', pick:'gear', g:'GIVE' },\n"
     "    { id:'take_gear',  label:'Take gear away',  arg:'pick', pick:'gear', g:'GIVE' },\n"
     "    { id:'set_outfit', label:'Put the hero in an outfit', arg:'pick', pick:'outfitsx', g:'LOOKS' },\n"
     "    { id:'wear_part',  label:'Wear a part',     arg:'pick', pick:'parts', g:'LOOKS' },\n"
     "    { id:'remove_part',label:'Take a part off', arg:'pick', pick:'parts', g:'LOOKS' },\n"
     "    { id:'reset_look', label:'Looks back to the WHEN rules', arg:'none', g:'LOOKS' },\n"),
    ("    { id:'collect_powerup', label:'Pick up a power-up', g:'ITEMS', pick:'powers' },\n",
     "    { id:'collect_powerup', label:'Pick up a power-up', g:'ITEMS', pick:'powers' },\n"
     "    { id:'gain_item',   label:'Gain gear / a power / a weapon (any way)', g:'LOOKS', pick:'items' },\n"
     "    { id:'lose_item',   label:'Lose (or switch off) gear / a power / a weapon', g:'LOOKS', pick:'items' },\n"
     "    { id:'outfit_changed', label:'The hero changes outfit', g:'LOOKS', pick:'outfits' },\n"),
    ("    if (!this.state.paused && !this.state.dialogue) this.bsStatAdd('time', dt / (this.roomSpeedAt(this.state.roomIndex) || 1));\n",
     "    if (!this.state.paused && !this.state.dialogue) this.bsStatAdd('time', dt / (this.roomSpeedAt(this.state.roomIndex) || 1));\n    this.bsLookWatch();\n"),
    ("    this._kills = 0;\n", "    this._kills = 0;\n    this._ownPrev = null; this._outfitPrev = null;   // build 222: gain / lose / outfit triggers start fresh\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 222 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 221 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 222 bundle")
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
