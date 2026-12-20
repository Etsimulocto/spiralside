"""Patch the spiralside.com BloomStudio bundle from build 225 to build 226: LOOKS in the Sprite POSES panel.

  Sprite > POSES (actor = Hero) gets a LOOK drop-down: Street clothes, every OUTFIT, every WORN PART.
  * Outfit: the 8 pose cards are that outfit's sprites. Click a filled one to edit it; click an empty
    one ("uses base") to give the outfit the sprite you're editing; right-click clears it back to base.
  * Worn part: one card per pose the part has. Click to edit; click an empty one to start that pose
    as a copy of the part's nearest pose (named "<part> <pose>", same PART slot).
  * Parts can now have a SWIM pose (the word "swim" at the end of the name).
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build226_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.5", "2.13.6"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "225", "226"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- LOOKS in the Sprite POSES panel (build 226) ----
  bsPoseLookSel() {
    // The look picked in the POSES panel ('base', 'o:<outfit id>', 'p:<part key>'); 'base' if it's gone.
    const sel = this.state.spriteLookSel || 'base';
    if (sel === 'base' || this.bsPoseActor().kind !== 'hero') return 'base';
    return this.bsLooksPickList().some(x => x.key === sel) ? sel : 'base';
  }
  bsPoseLookSelect() {
    // LOOK drop-down above the pose cards (hero only).
    if (this.bsPoseActor().kind !== 'hero') return null;
    const h = React.createElement, list = this.bsLooksPickList(), sel = this.bsPoseLookSel();
    const groups = ['BASE', 'OUTFITS', 'WORN PARTS'].map(g => [g, list.filter(x => x.group === g)]).filter(g => g[1].length);
    return h('div', { style: { display: 'flex', alignItems: 'center', gap: '6px', margin: '0 0 9px' } },
      h('span', { title: 'Which look of the hero to show: street clothes, an outfit or a worn part', style: { fontSize: '8px', letterSpacing: '1px', color: '#ff75bd', cursor: 'help' } }, 'LOOK'),
      h('select', { 'data-pose-look': '1', value: sel, onChange: e => this.setState({ spriteLookSel: e.target.value }), onKeyDown: e => e.stopPropagation(),
        style: { flex: 1, minWidth: 0, padding: '3px 6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
        groups.map(([g, items]) => h('optgroup', { key: g, label: g }, items.map(x => h('option', { key: x.key, value: x.key, style: { background: '#151a30' } }, x.label))))));
  }
  bsPoseLookCard(slot, v, note, onClick, onClear, tip) {
    // One pose card in the same shape bsPoseCards makes.
    const has = this.bsOkSpr(v), editing = has && v === this.state.spriteIndex;
    const box = { width: '48px', height: '48px', margin: '0 auto', boxSizing: 'border-box' };
    const thumb = has
      ? React.createElement('div', { 'data-bs-pose-sp': String(v), style: Object.assign(box, { backgroundImage: 'url(' + this.spriteDataURL(v, 0) + ')', backgroundSize: '100% 100%', imageRendering: 'pixelated' }) })
      : React.createElement('div', { style: Object.assign(box, { border: '1px dashed #2b3150', borderRadius: '3px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#5b6079', fontSize: '14px' }) }, '+');
    return { label: slot.toUpperCase(), note: has ? ((this.state.sprites[v] || {}).name || 'sprite') : note, thumb, title: tip,
      style: 'padding:7px 4px 6px;border-radius:4px;cursor:pointer;text-align:center;min-width:0;border:1px solid ' +
        (editing ? '#ff75bd' : has ? '#2b3150' : '#1b1f36') + ';background:' + (editing ? 'rgba(255,117,189,0.12)' : '#12152a'),
      labelStyle: 'font-size:9px;letter-spacing:1px;margin-top:5px;color:' + (has ? '#f7f3ff' : '#5b6079'),
      onClick, onClear: (e) => { if (e && e.preventDefault) e.preventDefault(); onClear(); } };
  }
  bsSprEnsureId(i) {
    // A stable id for sprite i (adds one when missing). Returns the id.
    const sp = this.state.sprites[i]; if (!sp) return null;
    if (sp.id) return sp.id;
    const id = 'spr_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5);
    this.setState(st => { const list = st.sprites.slice(); if (list[i] && !list[i].id) list[i] = Object.assign({}, list[i], { id }); return { sprites: list }; });
    return id;
  }
  bsPoseLookCards() {
    // Pose cards for the picked outfit / part; null = show the normal hero cards.
    const sel = this.bsPoseLookSel(), s = this.state, cur = s.spriteIndex;
    if (sel === 'base') return null;
    this.bsPoseTick();
    const POSES = this.BS_POSE_SLOTS.hero, pick = i => this.setState({ spriteIndex: i, spriteFrame: 0 });
    if (sel.indexOf('o:') === 0) {
      const oid = sel.slice(2), o = ((s.heroLooks || {}).outfits || []).find(x => x && x.id === oid);
      if (!o) return null;
      return POSES.map(slot => {
        const v = this.bsSprById((o.poses || {})[slot]), has = this.bsOkSpr(v);
        return this.bsPoseLookCard(slot, v, 'uses base', () => {
          if (has) { pick(v); return; }
          if (!this.bsOkSpr(cur)) return;
          const id = this.bsSprEnsureId(cur);
          this.bsLooksEdit(x => { const t = x.outfits.find(q => q.id === oid); if (t) { t.poses = Object.assign({}, t.poses || {}); t.poses[slot] = id; } });
          this.log(((s.sprites[cur] || {}).name || 'sprite') + ' \\u2192 ' + o.name + ' ' + slot + ' pose', '#ff75bd');
        }, () => {
          if (!has) return;
          this.bsLooksEdit(x => { const t = x.outfits.find(q => q.id === oid); if (t && t.poses) delete t.poses[slot]; });
          this.log(o.name + ' ' + slot + ' pose cleared \\u2014 it uses the base pose now.', '#ff75bd');
        }, (this.BS_POSE_TIPS[slot] || slot) + (has ? '. Click: edit. Right-click: back to the base pose.' : '. Empty: this outfit uses the base pose. Click: use the sprite you are editing.'));
      });
    }
    const key = sel.slice(2), P = this.bsParts()[key];
    if (!P) return null;
    const words = Object.keys(this.BS_POSE_WORDS).map(k => this.BS_POSE_WORDS[k]);
    return POSES.filter(p => words.indexOf(p) >= 0).map(slot => {
      const v = P.art[slot], has = this.bsOkSpr(v), from = has ? null : this.bsPartArt(P, slot);
      return this.bsPoseLookCard(slot, v, from != null ? 'new from ' + (((s.sprites[from] || {}).name || '').split(' ').pop() || 'down') : 'empty', () => {
        if (has) { pick(v); return; }
        const src = from != null ? s.sprites[from] : null;
        const n = src ? this.pxN(src.pixels) : 16;
        const sp = { id: 'spr_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 5), name: P.name + ' ' + slot, slot: P.slot,
          pixels: src ? src.pixels.slice() : new Array(n * n).fill(0), frames: src ? this.spFrames(src).slice(1).map(f => f.slice()) : [] };
        if (src && src.folder) sp.folder = src.folder;
        this.setState(st => ({ sprites: st.sprites.concat([sp]), spriteIndex: st.sprites.length, spriteFrame: 0 }));
        setTimeout(() => this.saveState(), 0);
        this.log('New part pose "' + sp.name + '" \\u2014 now editing it.', '#78a9ff');
      }, () => { if (has) this.log('Part poses come from sprite names \\u2014 rename or delete "' + ((s.sprites[v] || {}).name) + '" to remove it.', '#ff9d5c'); },
      (this.BS_POSE_TIPS[slot] || slot) + (has ? '. Click: edit.' : '. Click: start this pose' + (from != null ? ' as a copy of the closest one' : '') + '.'));
    });
  }
"""

SELF_TEST = r"""      // Build 226: POSES panel LOOK picker -- part poses include swim; unknown look falls back to base.
      {
        const keep = this.state.spriteLookSel;
        this.state.spriteLookSel = 'o:__nope__';
        const r = [this.BS_POSE_WORDS.swim === 'swim', this.bsPoseLookSel() === 'base', typeof this.bsPoseLookCards === 'function'];
        this.state.spriteLookSel = keep;
        ok('POSES panel LOOK picker: swim part pose, missing look -> base', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.6', color: '#ff75bd', rows: [
          ['Looks in Sprite \u203a POSES', 'With the Hero picked, the POSES panel has a LOOK drop-down: street clothes, every outfit and every worn part. Outfit cards: click to edit, click an empty one to use the sprite you\u2019re editing, right-click to go back to the base pose. Part cards: click an empty pose to start it as a copy of the closest one. Parts can have a SWIM pose too.']
        ] },
"""

PATCHES = [
    ("  bsPoseTick() {", CODE + "  bsPoseTick() {"),
    ("    const a = this.bsPoseActor(), cur = this.state.spriteIndex;\n    this.bsPoseTick();\n",
     "    const a = this.bsPoseActor(), cur = this.state.spriteIndex;\n    if (a.kind === 'hero') { const lc = this.bsPoseLookCards(); if (lc) return lc; }   // build 226\n    this.bsPoseTick();\n"),
    ("    const k = this.bsPoseActor().kind;\n    if (k === 'npc')",
     "    const k = this.bsPoseActor().kind;\n    if (k === 'hero') { const ls = this.bsPoseLookSel(); if (ls.indexOf('o:') === 0) return 'This OUTFIT\\u2019s poses replace the hero\\u2019s while its WHEN holds. Empty poses use the base (street clothes) pose.'; if (ls.indexOf('p:') === 0) return 'This WORN PART layers on the hero. Its poses come from sprite names (\"boots side\"). Empty poses fall back to the closest one.'; }\n    if (k === 'npc')"),
    ("jump: 'jump', hurt: 'hurt', attack: 'attack', death: 'death', ball: 'ball' };",
     "jump: 'jump', hurt: 'hurt', attack: 'attack', death: 'death', ball: 'ball', swim: 'swim' };"),
    ("      bsPoseHint: this.bsPoseHint(),\n", "      bsPoseHint: this.bsPoseHint(),\n      bsPoseLookSelect: this.state.activeTool === 'Sprite' ? this.bsPoseLookSelect() : null,\n"),
    ('<sc-if value="{{ bsPosesMode }}" hint-placeholder-val="{{ true }}">\n', '<sc-if value="{{ bsPosesMode }}" hint-placeholder-val="{{ true }}">\n            {{ bsPoseLookSelect }}\n'),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 226 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.5'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.5'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 225 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 226 bundle")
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
