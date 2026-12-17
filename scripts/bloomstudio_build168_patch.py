"""Patch the spiralside.com BloomStudio bundle from build 167 to build 168: wands in the Sprite editor.

  * Sprite tool > shelf: a new WANDS tab. It has + FIRE / EARTH / WATER / AIR / AETHER buttons (makes a
    wand from that template) and a WAND BUILDER button, then one row per wand look and per spell look,
    with the same LOOK picker, EDIT and NEW COPY as the ENTITIES shelf.
  * ENTITIES shelf: wands are labelled "Wand - name" and "Wand spell - name" (not "Weapon" / "Bullet"),
    so they sort together.
  * A wand spell's built-in look is a glowing orb in the wand's two colours (was a plain bullet).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build168_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.59", "2.10.60"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "167", "168"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The WANDS shelf's top bar. Inserted before bsEntityRows.
CODE = r"""  // ---- Wands in the Sprite editor (build 168) ----
  bsWandShelfBar() {
    const h = React.createElement, n = this.bsWandList().length;
    const b = (k, label, col, onClick, title) => h('button', { key: k, title: title, onClick: onClick, style: { flex: '1 0 18%', padding: '5px 2px', borderRadius: '3px', border: '1px solid ' + col + '88', background: '#20243b', color: col, fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    return h('div', { key: 'wandbar', style: { marginBottom: '8px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '1px', color: '#d85cff', margin: '2px 0 5px' } }, '+ NEW WAND'),
      h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '5px' } },
        this.WAND_ELEMENTS.map(([k, l]) => b('t' + k, l, this.WAND_TPL[k].c1, () => this.bsWandAdd(k), 'New ' + this.WAND_TPL[k].name))),
      b('wb', '\u2726 WAND BUILDER (Actor \u203a Player)', '#d85cff', () => { this.setTool('Actor'); this.setState({ actorIndex: 0 }); }, 'Tune damage, mana, shape and effect'),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginTop: '6px' } }, n ? 'Each wand has two looks: the WAND in your hand and its SPELL. NEW COPY makes an editable sprite of the built-in look.' : 'No wands yet \u2014 make one above.'));
  }
  bsEntityRows(q, wandsOnly) {"""

SELF_TEST = r"""      // Build 168: wands are listed in the Sprite shelf as Wand / Wand spell, with an orb glyph.
      {
        const keep = this.state.wands;
        let r = [];
        try {
          this.state.wands = [Object.assign({ id: 'wand_s' }, JSON.parse(JSON.stringify(this.WAND_TPL.aether)))]; this.bsSyncWands();
          const looks = this.bsEntityLooks();
          r.push(looks.some(e => e.key === 'weapon:wand_s' && /^Wand \u00b7/.test(e.label)), looks.some(e => e.key === 'weapon:wand_s:shot' && /^Wand spell/.test(e.label)));
          r.push(!!this.bsShotGlyph('wand_s', 24), this.bsEntityRows('', true).length >= 2, !!this.bsWandShelfBar());
        } finally { this.state.wands = keep; this.bsSyncWands(); }
        ok('sprite shelf: wand + wand spell looks listed and labelled, orb glyph, WANDS rows + bar render', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.60', color: '#d85cff', rows: [
          ['Wands in the Sprite editor', 'Sprite \u203a shelf \u203a WANDS tab: make a wand from a template, jump to the Wand Builder, and set or redraw each wand\u2019s WAND look and SPELL look (NEW COPY / EDIT). In ENTITIES they show as \u201cWand \u00b7\u201d and \u201cWand spell \u00b7\u201d.']
        ] },
"""

PATCHES = [
    ("  bsEntityRows(q) {", CODE),
    # Rows: optionally only the wand looks.
    ("    const list = this.bsEntityLooks().filter(e => !q || e.label.toLowerCase().includes(q) || e.key.includes(q));",
     "    const list = this.bsEntityLooks().filter(e => (!q || e.label.toLowerCase().includes(q) || e.key.includes(q)) && (!wandsOnly || !!(e.weapon && (this.WEAPONS[e.weapon] || {}).wand)));"),
    # Labels.
    ("label: 'Bullet \\u00b7 ' + (w.name || id) + (id === 'bow' ? ' (arrow)' : '') });",
     "label: (w.wand ? 'Wand spell \\u00b7 ' : 'Bullet \\u00b7 ') + (w.name || id) + (id === 'bow' ? ' (arrow)' : '') });"),
    ("label: 'Weapon \\u00b7 ' + ((this.WEAPONS[id] || {}).name || id) }));",
     "label: ((this.WEAPONS[id] || {}).wand ? 'Wand \\u00b7 ' : 'Weapon \\u00b7 ') + ((this.WEAPONS[id] || {}).name || id) }));"),
    # Orb glyph for a wand's spell.
    ("    const w = this.WEAPONS[id] || {}, k = size / 32;\n    const dims",
     "    const w = this.WEAPONS[id] || {}, k = size / 32;\n"
     "    if (w.wand) return React.createElement('div', { style: { width: size + 'px', height: size + 'px', display: 'flex', alignItems: 'center', justifyContent: 'center' } },\n"
     "      React.createElement('div', { style: { width: Math.round(14 * k) + 'px', height: Math.round(14 * k) + 'px', borderRadius: '50%', background: 'radial-gradient(circle at 35% 35%,#fff,' + w.color + ' 45%,' + w.accent + ')', boxShadow: '0 0 ' + Math.round(8 * k) + 'px ' + w.color } }));\n"
     "    const dims"),
    # Shelf: WANDS tab, its count, title and body.
    ("      entities: this.bsEntityLooks().length\n    };", "      entities: this.bsEntityLooks().length,\n      wands: this.bsWandList().length\n    };"),
    ("entities: 'Every entity look and weapon: copy one to redraw it, keep the original' }[id],",
     "entities: 'Every entity look and weapon: copy one to redraw it, keep the original', wands: 'Your wands: make one, set or redraw its wand and spell looks' }[id],"),
    ("    } else if (shelf !== 'entities') {", "    } else if (shelf !== 'entities' && shelf !== 'wands') {"),
    ("    if (shelf === 'entities') this.bsEntityRows(q).forEach(r => body.push(r));",
     "    if (shelf === 'wands') { this.bsSyncWands(); body.push(this.bsWandShelfBar()); if (this.bsWandList().length) this.bsEntityRows(q, true).forEach(r => body.push(r)); }\n"
     "    else if (shelf === 'entities') this.bsEntityRows(q).forEach(r => body.push(r));"),
    ("tab('loose', 'LOOSE'), tab('entities', 'ENTITIES')),", "tab('loose', 'LOOSE'), tab('entities', 'ENTITIES'), tab('wands', 'WANDS')),"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 168 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.59'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.59'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 167 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 168 bundle")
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
