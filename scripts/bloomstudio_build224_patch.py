"""Patch the spiralside.com BloomStudio bundle from build 223 to build 224: LOOKS sprites in the Actor viewport.

  Actor > Hero viewport, under EQUIPPED WEAPON: a LOOKS - SPRITES box.
  * Drop-down: Street clothes (base poses), every OUTFIT, every WORN PART in the sprite library.
  * A thumbnail for each pose of the chosen look; click one to open it in the Sprite editor.
  * Outfit poses that aren't drawn say "uses base"; empty base poses say "empty".
  * No looks yet -> a button that runs the STARTER KIT.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build224_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.3", "2.13.4"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "223", "224"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- LOOKS sprites picker in the Actor viewport (build 224) ----
  bsLooksPickList() {
    // Every look the hero can wear: [{ key, label, group, poses: [{ pose, idx, note }] }].
    const s = this.state, L = s.heroLooks || {}, base = s.heroPoses || {}, POSES = this.BS_POSE_SLOTS.hero, out = [];
    const ok = i => i != null && this.bsOkSpr(i);
    out.push({ key: 'base', label: 'Street clothes (base poses)', group: 'BASE',
      poses: POSES.map(p => { const i = ok(base[p]) ? base[p] : (p === 'down' && ok(s.playerSprite) ? s.playerSprite : null); return { pose: p, idx: i, note: i == null ? 'empty' : '' }; }) });
    (L.outfits || []).forEach(o => { if (!o) return;
      out.push({ key: 'o:' + o.id, label: o.name || 'Outfit', group: 'OUTFITS',
        poses: POSES.map(p => { const i = this.bsSprById((o.poses || {})[p]); return { pose: p, idx: ok(i) ? i : null, note: ok(i) ? '' : 'uses base' }; }) }); });
    const SH = this.bsParts();
    Object.keys(SH).sort().forEach(k => { const P = SH[k];
      out.push({ key: 'p:' + k, label: P.name + (P.slot.toLowerCase() === String(P.name).toLowerCase() ? '' : ' \u00b7 ' + P.slot), group: 'WORN PARTS',
        poses: Object.keys(P.art).sort((a, b) => POSES.indexOf(a) - POSES.indexOf(b)).map(p => ({ pose: p, idx: P.art[p], note: '' })) }); });
    return out;
  }
  bsLooksPickUI() {
    // The box itself: drop-down + clickable pose thumbnails that open in the Sprite editor.
    const h = React.createElement, s = this.state, list = this.bsLooksPickList();
    const cur = list.find(x => x.key === s.actorLookSel) || list[0];
    const open = i => { this.setState({ activeTool: 'Sprite', spriteIndex: i, spriteFrame: 0 }); this.log('Editing ' + ((s.sprites[i] || {}).name || 'sprite'), '#d85cff'); };
    const groups = ['BASE', 'OUTFITS', 'WORN PARTS'].map(g => [g, list.filter(x => x.group === g)]).filter(g => g[1].length);
    const hasLooks = list.length > 1;
    const tile = (e) => { const u = e.idx != null && this.spriteHasArt(e.idx) ? this.spriteDataURL(e.idx) : null;
      return h('button', { key: e.pose, type: 'button', disabled: e.idx == null, onClick: () => e.idx != null && open(e.idx),
        title: e.idx != null ? 'Redraw "' + (s.sprites[e.idx] || {}).name + '" in Sprite' : (e.note === 'uses base' ? 'This outfit has no ' + e.pose + ' pose \u2014 it uses the base one' : 'No sprite here yet'),
        style: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', padding: '6px 2px', border: '1px solid ' + (e.idx != null ? '#2b3150' : '#1e2236'), borderStyle: e.idx != null ? 'solid' : 'dashed', borderRadius: '4px', background: '#12162b', cursor: e.idx != null ? 'pointer' : 'default', fontFamily: 'inherit', minWidth: 0 } },
        h('div', { style: { width: '44px', height: '44px', background: u ? 'url(' + u + ') center/contain no-repeat' : 'transparent', imageRendering: 'pixelated', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '8px', color: '#5b6079' } }, u ? null : (e.note || 'blank')),
        h('span', { style: { fontSize: '8px', letterSpacing: '1px', color: e.idx != null ? '#b6b0ca' : '#5b6079', textTransform: 'uppercase' } }, e.pose)); };
    return h('div', { 'data-looks-pick': '1', style: { marginTop: '22px', paddingTop: '16px', borderTop: '1px solid #23283f', textAlign: 'left' } },
      h('div', { style: { display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '9px' } },
        h('span', { style: { fontSize: '8px', letterSpacing: '2px', color: '#ff75bd' } }, 'LOOKS \u00b7 SPRITES'),
        h('span', { style: { fontSize: '8px', color: '#5b6079' } }, 'click a pose to redraw it')),
      h('select', { value: cur.key, onChange: e => this.setState({ actorLookSel: e.target.value }), onKeyDown: e => e.stopPropagation(),
        style: { width: '100%', padding: '6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '11px', fontFamily: 'inherit', marginBottom: '9px' } },
        groups.map(([g, items]) => h('optgroup', { key: g, label: g }, items.map(x => h('option', { key: x.key, value: x.key, style: { background: '#151a30' } }, x.label))))),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(58px,1fr))', gap: '5px' } }, cur.poses.map(tile)),
      hasLooks ? null : h('button', { type: 'button', onClick: () => { if (window.confirm('Add the LOOKS starter kit? (placeholder outfits + worn parts, wired to gear; nothing you drew is replaced)')) this.bsLooksKit(); },
        style: { marginTop: '9px', width: '100%', padding: '7px', border: '1px dashed #59e391', borderRadius: '3px', background: 'rgba(89,227,145,0.06)', color: '#59e391', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\uff0b NO OUTFITS OR PARTS YET \u00b7 ADD STARTER KIT'));
  }
"""

SELF_TEST = r"""      // Build 224: the Actor viewport LOOKS picker lists base first, with every hero pose.
      {
        const L = this.bsLooksPickList(), hp = this.BS_POSE_SLOTS.hero;
        const r = [L.length >= 1, L[0].key === 'base', L[0].poses.length === hp.length, typeof this.bsLooksPickUI === 'function'];
        ok('Actor viewport LOOKS picker: base look + all hero poses', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.4', color: '#ff75bd', rows: [
          ['Looks in the Actor viewport', 'The hero\u2019s Actor viewport has a LOOKS \u00b7 SPRITES box under the weapon: pick street clothes, any outfit or any worn part from the drop-down and click a pose to jump straight into Sprite and redraw it.']
        ] },
"""

TPL = "TEST IN PLAY MODE</button>\n              </div>\n            </sc-if>"

PATCHES = [
    ("  bsLooksKitArt() {", CODE + "  bsLooksKitArt() {"),
    ("      weaponDesc: eqW.desc,\n", "      weaponDesc: eqW.desc,\n      looksPickEl: this.bsLooksPickUI(),\n"),
    (TPL, "TEST IN PLAY MODE</button>\n                {{ looksPickEl }}\n              </div>\n            </sc-if>"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 224 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.3'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.3'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 223 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 224 bundle")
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
