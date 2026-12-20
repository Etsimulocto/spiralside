"""Patch the spiralside.com BloomStudio bundle from build 222 to build 223: LOOKS starter kit.

  Actor > Hero > LOOKS > + STARTER KIT draws simple placeholder sprites for the whole looks system,
  named, marked and wired, ready to redraw:
  * Street clothes: all 8 hero poses (2-frame walk) - only fills hero pose slots that are EMPTY.
  * Outfits: Gravity Suit (WHEN Tunic + Fins) above Power Suit (WHEN Tunic), all 8 poses each.
  * Parts (DOWN / UP / SIDE each): Boots, Fins (Feet), Gauntlet (Hands), Shield, Cape (behind),
    each worn WHEN the hero has that gear.
  Colours are looked up in the pen palette and only missing ones are appended (existing colours
  never move). Drawn on a 16-grid and scaled to the hero's size. Running it again only adds what is
  missing - never overwrites a redraw. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build223_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.2", "2.13.3"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "222", "223"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- LOOKS starter kit (build 223) ----
  bsLooksKitArt() {
    // Pure: the kit's art on a 16-grid, as hex colours. { base: {pose: [frames]}, outfits: [...], parts: [...] }
    const G = () => new Array(256).fill(null);
    const R = (g, x0, y0, x1, y1, c) => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (x >= 0 && y >= 0 && x < 16 && y < 16) g[y * 16 + x] = c; return g; };
    const P = (g, x, y, c) => R(g, x, y, x, y, c);
    // One body in a palette: hair, skin, eye, shirt, arm, hand, pants, shoe, visor (suits).
    const front = (k, step) => { const g = G();
      R(g, 5, 1, 10, 6, k.skin); R(g, 5, 1, 10, 2, k.hair); R(g, 5, 3, 5, 4, k.hair); R(g, 10, 3, 10, 4, k.hair);
      if (k.visor) R(g, 6, 3, 9, 4, k.visor); else { P(g, 6, 4, k.eye); P(g, 9, 4, k.eye); }
      R(g, 5, 7, 10, 11, k.shirt); R(g, 4, 7, 4, 10, k.arm); R(g, 11, 7, 11, 10, k.arm); P(g, 4, 11, k.hand); P(g, 11, 11, k.hand);
      const l = step ? 1 : 0, r = step ? 0 : 1;
      R(g, 6, 12, 7, 13 - l, k.pants); R(g, 8, 12, 9, 13 - r, k.pants); R(g, 5, 14 - l, 7, 14 - l, k.shoe); R(g, 8, 14 - r, 10, 14 - r, k.shoe); return g; };
    const back = (k, step) => { const g = front(k, step); R(g, 5, 1, 10, 6, k.hair); if (k.visor) R(g, 5, 1, 10, 6, k.hair); return g; };
    const side = (k, step, tuck) => { const g = G();
      R(g, 6, 1, 10, 6, k.skin); R(g, 6, 1, 10, 2, k.hair); R(g, 6, 3, 7, 5, k.hair);
      if (k.visor) R(g, 8, 3, 10, 4, k.visor); else P(g, 9, 4, k.eye);
      R(g, 6, 7, 9, 11, k.shirt); R(g, 8, 8, 8, 10, k.arm); P(g, 8, 11, k.hand);
      if (tuck) { R(g, 6, 12, 9, 12, k.pants); R(g, 6, 13, 10, 13, k.shoe); }
      else if (step) { R(g, 7, 12, 8, 13, k.pants); R(g, 7, 14, 9, 14, k.shoe); }
      else { R(g, 5, 12, 6, 13, k.pants); R(g, 8, 12, 9, 13, k.pants); R(g, 4, 14, 6, 14, k.shoe); R(g, 8, 14, 10, 14, k.shoe); }
      return g; };
    const up1 = g => g.slice(16).concat(new Array(16).fill(null));
    const tint = (g, c) => g.map(v => v ? c : null);
    const ball = (k, f) => { const g = G(); for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { const d = Math.hypot(x - 7.5, y - 10); if (d <= 4.6) g[y * 16 + x] = d > 3.4 ? k.pants : k.shirt; } const hl = [[6, 8], [9, 8], [9, 11], [6, 11]][f]; P(g, hl[0], hl[1], '#f7f3ff'); return g; };
    const swim = (k, step) => { const g = side(k, step); R(g, 9, 8, 11, 8, k.arm); P(g, 12, 8, k.hand); return g; };
    const poses = (k) => ({ down: [front(k, 0), front(k, 1)], up: [back(k, 0), back(k, 1)], side: [side(k, 0), side(k, 1)], profile: [side(k, 0), side(k, 1)],
      jump: [up1(side(k, 0, true)), up1(up1(side(k, 0, true)))], swim: [swim(k, 0), swim(k, 1)], hurt: [tint(front(k, 0), '#ff6f91'), tint(front(k, 0), '#f7f3ff')], ball: [0, 1, 2, 3].map(f => ball(k, f)) });
    const street = { hair: '#6b3e26', skin: '#f2c29b', eye: '#151a30', shirt: '#3d7fd6', arm: '#3d7fd6', hand: '#f2c29b', pants: '#33415c', shoe: '#2a2a2a' };
    const power = { hair: '#ff9d5c', skin: '#ff9d5c', visor: '#59e391', shirt: '#ff9d5c', arm: '#f8d66d', hand: '#f8d66d', pants: '#c96a2b', shoe: '#c96a2b' };
    const gravity = { hair: '#d85cff', skin: '#d85cff', visor: '#59e391', shirt: '#d85cff', arm: '#7b5fff', hand: '#7b5fff', pants: '#5a3d9e', shoe: '#5a3d9e' };
    const part = (fn) => ({ down: fn('down'), up: fn('up'), side: fn('side') });
    const parts = [
      { name: 'Boots', slot: 'Feet', when: ['gear:boots'], art: part(p => p === 'side' ? R(R(G(), 4, 13, 6, 14, '#8a5a33'), 8, 13, 10, 14, '#8a5a33') : R(R(G(), 5, 13, 7, 14, '#8a5a33'), 8, 13, 10, 14, '#8a5a33')) },
      { name: 'Fins', slot: 'Feet', when: ['gear:fins'], art: part(p => p === 'side' ? R(R(G(), 4, 14, 12, 14, '#37d0ff'), 9, 15, 12, 15, '#37d0ff') : R(R(G(), 3, 14, 7, 15, '#37d0ff'), 8, 14, 12, 15, '#37d0ff')) },
      { name: 'Gauntlet', slot: 'Hands', when: ['gear:gauntlet'], art: part(p => p === 'side' ? R(G(), 8, 10, 9, 11, '#a0a8c0') : R(R(G(), 3, 10, 4, 11, '#a0a8c0'), 11, 10, 12, 11, '#a0a8c0')) },
      { name: 'Shield', slot: 'Shield', when: ['gear:shield'], art: part(p => { const g = p === 'side' ? R(G(), 10, 8, 12, 12, '#78a9ff') : p === 'up' ? R(G(), 11, 8, 13, 12, '#78a9ff') : R(G(), 2, 8, 4, 12, '#78a9ff'); const x = p === 'side' ? 11 : p === 'up' ? 12 : 3; P(g, x, 10, '#f8d66d'); return g; }) },
      { name: 'Cape', slot: 'Cape', when: ['gear:cape'], behind: true, art: part(p => p === 'side' ? R(R(G(), 3, 7, 5, 12, '#c2304f'), 2, 13, 4, 13, '#c2304f') : p === 'up' ? R(R(G(), 4, 7, 11, 13, '#c2304f'), 5, 14, 10, 14, '#c2304f') : R(G(), 4, 7, 11, 14, '#c2304f')) }
    ];
    return { base: poses(street), outfits: [{ name: 'Gravity Suit', when: ['gear:tunic', 'gear:fins'], art: poses(gravity) }, { name: 'Power Suit', when: ['gear:tunic'], art: poses(power) }], parts: parts };
  }
  bsLooksKit() {
    // Add the starter kit: sprites (missing ones only), palette colours, hero poses, outfits, parts.
    const s = this.state, A = this.bsLooksKitArt();
    const pAt = s.sprites[s.playerSprite], hn = pAt ? this.pxN(pAt.pixels) : 16, n = hn % 16 === 0 && hn >= 16 ? hn : 16, k = n / 16;
    const cols = (s.penColors || this.PEN_COLORS).slice(), names = (s.penNames || this.PEN_NAMES).slice();
    const ci = (hex) => { if (!hex) return 0; let i = cols.findIndex((c, j) => j > 0 && String(c).toLowerCase() === hex.toLowerCase()); if (i < 0) { cols.push(hex); names.push('Kit ' + hex); i = cols.length - 1; } return i; };
    const toPx = (g) => { const out = new Array(n * n).fill(0); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const v = g[Math.floor(y / k) * 16 + Math.floor(x / k)]; if (v) out[y * n + x] = ci(v); } return out; };
    const sprites = s.sprites.slice(), byName = {};
    sprites.forEach((sp, i) => { if (sp && sp.name) byName[sp.name.toLowerCase()] = i; });
    let added = 0;
    const put = (name, frames, slot) => {
      const ex = byName[name.toLowerCase()];
      if (ex != null) return sprites[ex].id ? ex : ex;
      const px = frames.map(toPx);
      const sp = { id: 'kit_' + name.toLowerCase().replace(/[^a-z0-9]+/g, '_') + '_' + Math.random().toString(36).slice(2, 6), name: name, pixels: px[0], frames: px.slice(1) };
      if (slot) sp.slot = slot;
      sprites.push(sp); byName[name.toLowerCase()] = sprites.length - 1; added++;
      return sprites.length - 1;
    };
    const POSES = this.BS_POSE_SLOTS.hero, hp = Object.assign({}, s.heroPoses || {});
    let filled = 0;
    POSES.forEach(p => { const cur = hp[p]; const has = cur != null && this.bsOkSpr(cur) || (p === 'down' && this.bsOkSpr(s.playerSprite)); if (!has && A.base[p]) { hp[p] = put('Street Clothes ' + p, A.base[p]); filled++; } });
    let playerSprite = s.playerSprite;
    if (!this.bsOkSpr(playerSprite) && hp.down != null) playerSprite = hp.down;
    const L = JSON.parse(JSON.stringify(s.heroLooks || {})); L.outfits = L.outfits || []; L.parts = L.parts || [];
    A.outfits.forEach(o => {
      const poses = {};
      POSES.forEach(p => { if (o.art[p]) { const i = put(o.name + ' ' + p, o.art[p]); if (sprites[i] && sprites[i].id) poses[p] = sprites[i].id; } });
      if (!L.outfits.some(x => (x.name || '').toLowerCase() === o.name.toLowerCase())) L.outfits.push({ id: 'of_' + o.name.toLowerCase().replace(/\W+/g, '_'), name: o.name, when: o.when.slice(), poses: poses });
    });
    A.parts.forEach(pt => {
      ['down', 'up', 'side'].forEach(p => put(pt.name + ' ' + p, [pt.art[p]], pt.slot));
      const key = pt.slot + '|' + pt.name.toLowerCase();
      if (!L.parts.some(x => x.part === key)) L.parts.push({ id: 'wp_' + pt.name.toLowerCase(), part: key, when: pt.when.slice(), behind: !!pt.behind });
    });
    this.setState({ sprites: sprites, penColors: cols, penNames: names, heroPoses: hp, playerSprite: playerSprite, heroLooks: L });
    setTimeout(() => this.saveState(), 0);
    this.log('LOOKS starter kit: ' + added + ' sprite' + (added === 1 ? '' : 's') + ' added' + (filled ? ' (' + filled + ' empty hero pose' + (filled > 1 ? 's' : '') + ' filled with street clothes)' : '') + ', outfits + parts wired. Redraw any of them in Sprite.', '#59e391');
  }
"""

SELF_TEST = r"""      // Build 223: the LOOKS starter kit art covers every hero pose, both outfits and five parts.
      {
        const A = this.bsLooksKitArt(), hp = this.BS_POSE_SLOTS.hero;
        const r = [hp.every(p => A.base[p] && A.base[p].length >= 1 && A.base[p][0].length === 256), A.outfits.length === 2 && A.outfits.every(o => hp.every(p => o.art[p])),
          A.parts.length === 5 && A.parts.every(pt => ['down', 'up', 'side'].every(p => pt.art[p] && pt.art[p].some(Boolean))), A.parts.find(p => p.name === 'Cape').behind === true];
        ok('LOOKS starter kit: base poses, 2 outfits x 8 poses, 5 parts x 3 poses', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.13.3', color: '#ff75bd', rows: [
          ['Looks starter kit', 'Actor \u203a Hero \u203a LOOKS \u203a \uff0b STARTER KIT draws simple placeholder art for everything: street clothes (only empty hero poses), Power Suit and Gravity Suit outfits, and Boots, Fins, Gauntlet, Shield and Cape parts \u2014 named, marked and wired to their gear. Redraw them in Sprite; running it again never overwrites your art.']
        ] },
"""

INTRO = "      h('div', { 'data-secskip': '1', style: { fontSize: '9px', color: '#7a7f9c', lineHeight: 1.55 } }, 'BASE = the hero\\u2019s normal poses (Sprite \\u203a POSES) \\u2014 street clothes. An OUTFIT swaps in its own poses when its WHEN holds (first one wins). WORN PARTS layer on top.'),\n"

PATCHES = [
    ("  bsLookCondOpts() {", CODE + "  bsLookCondOpts() {"),
    (INTRO, INTRO + "      h('div', { 'data-secskip': '1', style: { display: 'flex', marginTop: '7px' } }, btn('\\uff0b STARTER KIT \\u00b7 placeholder art for every look', () => { if (window.confirm('Add simple placeholder sprites for the looks system?\\n\\n\\u2022 Street clothes (only for EMPTY hero poses)\\n\\u2022 Power Suit + Gravity Suit outfits (all poses)\\n\\u2022 Boots, Fins, Gauntlet, Shield, Cape parts (down / up / side)\\n\\nAll named and wired to their gear \\u2014 redraw any of them in Sprite. Nothing you drew is replaced.')) this.bsLooksKit(); }, '#59e391', 'Adds named, wired placeholder sprites you can redraw', true)),\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 223 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.2'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.2'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 222 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 223 bundle")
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
