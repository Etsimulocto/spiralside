"""Patch the spiralside.com BloomStudio bundle from build 226 to build 227: cross-update audit.

  * Deleting a sprite now shifts the sprite numbers rooms keep: PROP entities (all rooms + the room
    being edited), the room OVERLAY and the IMAGE LAYER when their source is a sprite. Before, every
    one of those that pointed past the deleted sprite started showing the wrong sprite. A prop whose
    own sprite was deleted is removed; an overlay / image layer whose sprite was deleted goes blank.
  * The delete confirm lists what uses the sprite.
  * Sprite library "Used by" (and so the LOOSE shelf) knows outfit poses, part poses (worn or not),
    and room overlay / image-layer sprites. The starter kit's outfit sprites no longer show as LOOSE.
  * GAME REPORT sprite refs count outfit poses and image-layer sprites.
  * Manual: rows for hero LOOKS, the starter kit, editing looks, the STATUS panel, looks in Logic,
    hero glow, the swim pose, the image library, credits pictures + stats, and the Assets page.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build227_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.6", "2.13.7"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "226", "227"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  bsRemapRoomSprites(s, remapN) {
    // Build 227 (pure): after a sprite is deleted, shift the sprite numbers rooms keep -- prop entities,
    // and the overlay / image layer when their source is a sprite. remapN gives -1 for the deleted one.
    const ents = list => Array.isArray(list) ? list.filter(e => !(e && e.type === 'prop' && e.sprite != null && remapN(Number(e.sprite)) < 0))
      .map(e => (e && e.type === 'prop' && e.sprite != null) ? Object.assign({}, e, { sprite: remapN(Number(e.sprite)) }) : e) : list;
    const lay = o => { if (!o || o.src !== 'sprite' || o.sprite == null) return o; const n = remapN(Number(o.sprite)); return Object.assign({}, o, { sprite: n < 0 ? null : n }); };
    const out = {};
    if (Array.isArray(s.rooms)) out.rooms = s.rooms.map(r => { if (!r) return r; const o = Object.assign({}, r);
      if (r.entities) o.entities = ents(r.entities); if (r.overlay) o.overlay = lay(r.overlay); if (r.bgLayer) o.bgLayer = lay(r.bgLayer); return o; });
    if (Array.isArray(s.entities)) out.entities = ents(s.entities);
    return out;
  }
"""

SELF_TEST = r"""      // Build 227: deleting a sprite shifts room props, overlay and image-layer sprite numbers.
      {
        const remapN = v => (v == null || v < 0) ? v : (v === 2 ? -1 : (v > 2 ? v - 1 : v));
        const o = this.bsRemapRoomSprites({ rooms: [{ entities: [{ type: 'prop', sprite: 5 }, { type: 'prop', sprite: 2 }, { type: 'coin' }], overlay: { src: 'sprite', sprite: 4 }, bgLayer: { src: 'sprite', sprite: 2 } }], entities: [{ type: 'prop', sprite: 1 }] }, remapN);
        const R = o.rooms[0], r = [R.entities.length === 2, R.entities[0].sprite === 4, R.overlay.sprite === 3, R.bgLayer.sprite === null, o.entities[0].sprite === 1];
        ok('sprite delete: room props / overlay / image layer shift', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.7', color: '#59e391', rows: [
          ['Safer sprite delete', 'Deleting a sprite no longer swaps the art on map PROPS, room OVERLAYS and IMAGE LAYERS that use later sprites. The delete box now says what uses the sprite first.'],
          ['Looks count as used', 'Outfit and part sprites show what uses them in the library and no longer sit on the LOOSE shelf.'],
          ['Manual', 'New manual rows for hero looks, the starter kit, the STATUS panel, looks in Logic, hero glow, the swim pose, the image library, credits pictures & stats and the Assets page.']
        ] },
"""

USED_BY = """    // Build 227: hero LOOKS (outfit poses, parts) and room overlay / image-layer sprites.
    ((s.heroLooks || {}).outfits || []).forEach(o => { if (o) Object.keys(o.poses || {}).forEach(p => add(this.bsSprById(o.poses[p]), (o.name || 'Outfit') + ' ' + p)); });
    const _wornK = new Set(((s.heroLooks || {}).parts || []).map(p => p && p.part)), _SH = this.bsParts();
    Object.keys(_SH).forEach(k => Object.keys(_SH[k].art).forEach(p => add(_SH[k].art[p], _SH[k].name + ' ' + p + (_wornK.has(k) ? ' (worn part)' : ' (part)'))));
    (s.rooms || []).forEach(r => { if (!r) return; [['overlay', 'overlay'], ['bgLayer', 'image layer']].forEach(([k, l]) => { const o = r[k]; if (o && o.src === 'sprite' && o.sprite != null) add(o.sprite, l + ' in ' + (r.name || 'room')); }); });
"""

M = lambda rows: ''.join("          ['" + a + "', '" + b + "'],\n" for a, b in rows)

PATCHES = [
    ("  bsRemapPoses(s, remapN) {", CODE + "  bsRemapPoses(s, remapN) {"),
    ("...this.bsRemapPoses(s, remapN) };", "...this.bsRemapPoses(s, remapN), ...this.bsRemapRoomSprites(s, remapN) };"),
    ("if (!window.confirm('Delete sprite \"' + nm + '\"? This cannot be undone.')) return;",
     "const _ub = this.bsUsedBy()[this.state.spriteIndex];\n    if (!window.confirm('Delete sprite \"' + nm + '\"?' + (_ub && _ub.length ? '\\n\\nUsed by: ' + _ub.slice(0, 8).join(', ') + (_ub.length > 8 ? ' +' + (_ub.length - 8) + ' more' : '') + '\\n(those will lose it)' : '') + '\\n\\nThis cannot be undone.')) return;"),
    ("    return map;\n  }\n  bsLibMatch(", USED_BY + "    return map;\n  }\n  bsLibMatch("),
    ("      if (r.overlay && r.overlay.src === 'sprite') add(r.overlay.sprite, 'overlay in ' + r.name);\n",
     "      if (r.overlay && r.overlay.src === 'sprite') add(r.overlay.sprite, 'overlay in ' + r.name);\n      if (r.bgLayer && r.bgLayer.src === 'sprite') add(r.bgLayer.sprite, 'image layer in ' + r.name);   // build 227\n"),
    ("    return refs;\n  }\n",
     "    // Build 227: outfit poses point at sprites by id.\n    ((d.heroLooks || {}).outfits || []).forEach(o => { if (o) Object.keys(o.poses || {}).forEach(p => add((d.sprites || []).findIndex(sp => sp && sp.id === o.poses[p]), 'outfit ' + (o.name || '') + ' ' + p)); });\n    return refs;\n  }\n"),
    ("{ title: 'SKINS & LOOKS', color: '#d85cff', rows: [\n", "{ title: 'SKINS & LOOKS', color: '#d85cff', rows: [\n" + M([
        ('Hero looks', 'Actor \\u203a Player \\u203a LOOKS: OUTFITS swap in a whole set of hero poses WHEN the hero has some gear, weapon, power or variable (first match wins). WORN PARTS (sprites with a PART slot, named like \"boots side\") layer on top, behind for capes and wings. With nothing matching the hero wears the base poses \\u2014 street clothes.'),
        ('Starter kit', 'LOOKS \\u203a \\uff0b STARTER KIT adds simple placeholder art for everything: street clothes (only empty poses), Power Suit and Gravity Suit outfits and Boots, Fins, Gauntlet, Shield and Cape parts, all wired to their gear. Redraw them; running it again never replaces your art.'),
        ('Editing looks', 'The Player\\u2019s Actor viewport has a LOOKS \\u00b7 SPRITES box (pick a look, click a pose to redraw it). Sprite \\u203a POSES (Hero) has a LOOK drop-down: outfit cards take the sprite you\\u2019re editing, part cards make the missing pose from the closest one.'),
        ('Status panel', 'The pause menu STATUS panel shows the hero in the current look and everything found so far (??? until found). Gear and powers can be switched OFF / ON there; clicking a weapon equips it. Menu \\u203a PANELS can hide it.'),
        ('Looks in Logic', 'WHEN gain item / lose item / outfit changed. THEN set outfit (auto, base or one outfit), wear part, remove part, reset look, take gear.'),
    ])),
    ("{ title: 'HERO, WEAPONS & WANDS', color: '#ff9d5c', rows: [\n", "{ title: 'HERO, WEAPONS & WANDS', color: '#ff9d5c', rows: [\n" + M([
        ('Hero glow', 'Actor \\u203a Player \\u203a GLOW: on / off, colour, size and strength of the light around the hero. Pets have their own glow and strength in the Pet Builder LOOK section.'),
    ])),
    ("{ title: 'MAP & ROOMS', color: '#78a9ff', rows: [\n", "{ title: 'MAP & ROOMS', color: '#78a9ff', rows: [\n" + M([
        ('Image library', 'Every picture you import goes into one IMAGE LIBRARY and is stored once, however many rooms, layers, title screens, menus or credits use it. Pick it from any IMAGE drop-down; Assets \\u203a IMAGES renames or deletes it (deleting clears every use).'),
    ])),
    ("          ['Death poses', 'Give an enemy", M([
        ('Swim pose', 'The hero\\u2019s SWIM pose shows while swimming (it falls back to the normal pose when empty). Worn parts can have a swim pose too.'),
    ]) + "          ['Death poses', 'Give an enemy"),
    ("          ['Pause menu', 'Menu tool: add, hide", M([
        ('Credits pictures & stats', 'In END CREDITS, a line [img:Name] shows a library image or sprite, and [stats] shows GAME STATS (time, coins, kills, bosses, deaths, rooms, cards) \\u2014 toggle each. A background image with DIM can sit behind it all.'),
    ]) + "          ['Pause menu', 'Menu tool: add, hide"),
    ("['Assets', 'Everything your game uses \\u2014 click any asset to jump to its editor.'],",
     "['Assets', 'Everything your game uses as same-size cards \\u2014 click to select, double-click to open its editor. The inspector shows project size, counts, search, show / hide sections, PNG download, DUPLICATE and sprite-sheet export.'],"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 227 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.6'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.6'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 226 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 227 bundle")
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
