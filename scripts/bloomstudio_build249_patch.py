"""Patch the spiralside.com BloomStudio bundle from build 248 to build 249: first-person ROOM HEIGHT.

  Every first-person room was exactly one block tall, so a big monster (an XXL boss) drew up through the
  ceiling. Now each room has a CEILING HEIGHT (1, 1.5, 2, 3 or 4 blocks) in Map > FPS . ROOM LOOK:
    - walls stack their tile art once per block (a partial top block shows the bottom of the art),
    - the textured ceiling is cast at the new height,
    - the camera stays at eye level (half a block up), so floors and monsters look the same size,
    - no billboard ever pokes through the ceiling: a floating one comes down first, then a too-big one
      is shrunk to fit (in a 1-block room an XXL boss now stands just under the ceiling).
  The new room key rayHeight rides through .bloom.json (ROOM_XKEYS). Default 1 = the old view exactly.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build249_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.24.2", "2.25.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "248", "249"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: height clamps to 1-4, defaults to 1, is a carried room key, and the room-look box still builds.
SELF_TEST = r"""      // Build 249: first-person room height.
      {
        let r = [];
        r.push(this.bsRayHeight({}) === 1, this.bsRayHeight({ rayHeight: 3 }) === 3, this.bsRayHeight({ rayHeight: 9 }) === 4, this.bsRayHeight({ rayHeight: 0.2 }) === 1);
        r.push(Component.ROOM_XKEYS.indexOf('rayHeight') >= 0, typeof this.bsRayLookUI() === 'object');
        ok('first-person room height', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.25.0', color: '#d85cff', rows: [
          ['First-person room height', 'Map \u203a FPS \u00b7 ROOM LOOK \u203a CEILING HEIGHT: make a first-person room 1, 1.5, 2, 3 or 4 blocks tall. Walls stack their art, the ceiling rises, your eye level stays the same. Great for halls, caverns and boss arenas.'],
          ['Nothing pokes through the ceiling', 'In first-person, a monster or item taller than the room now fits under the ceiling: floating ones drop down first, then big ones are shrunk to fit. Give a big boss a tall room to see it full size.']
        ] },
"""

# New methods, placed just before bsRaySetRoom.
NEW_METHODS = r"""  // ---- Build 249: first-person room height ----
  bsRayHeight(room) {
    // Ceiling height of a first-person room in blocks (1-4, default 1 = the old view).
    const v = Number((room || {}).rayHeight) || 1;
    return Math.max(1, Math.min(4, v));
  }
  bsRayWallCol(ctx, tex, tx, sx, bottom, lh, hC) {
    // One wall column, the tile art stacked once per block from the floor up; a part block shows the art's bottom.
    for (let k = 0; k < hC; k++) {
      const f = Math.min(1, hC - k), sh = tex.height * f;
      ctx.drawImage(tex, tx, tex.height - sh, 1, sh, sx, bottom - (k + f) * lh, 1, lh * f);
    }
  }
  bsRayHeightUI(r, A) {
    // CEILING HEIGHT buttons for the FPS - ROOM LOOK box.
    const h = React.createElement, cur = this.bsRayHeight(r);
    return h('div', { 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '9px' } },
      h('span', { title: 'How tall this room is, in blocks. Your eye level stays the same; walls and ceiling go up. Big monsters need a tall room to show full size.', style: { flex: '0 0 auto', minWidth: '74px', fontSize: '8px', letterSpacing: '1px', color: '#8f93af', cursor: 'help' } }, 'CEILING HEIGHT'),
      h('div', { style: { flex: 1, display: 'flex', gap: '4px' } }, [1, 1.5, 2, 3, 4].map(v => {
        const on = cur === v;
        return h('button', { key: String(v), type: 'button', title: v + (v === 1 ? ' block (normal)' : ' blocks tall'), onClick: () => this.bsRaySetRoom('rayHeight', v === 1 ? null : v),
          style: { flex: 1, padding: '4px 0', borderRadius: '3px', cursor: 'pointer', fontSize: '9px', fontFamily: 'inherit', border: '1px solid ' + (on ? A : '#2b3150'), background: on ? 'rgba(255,157,92,0.16)' : '#20243b', color: on ? A : '#b6b0ca' } }, v === 1.5 ? '1\u00bd' : String(v));
      })));
  }
"""

PATCHES = [
    # 1. The room key travels through .bloom.json.
    ("'rayPaint','musicMode'", "'rayPaint','rayHeight','musicMode'"),
    # 2. Read the room height once per frame.
    ("    const maxView = Math.max(4, Math.min(40, Number(_room.rayFog) || 18)); // tiles before full fog\n",
     "    const maxView = Math.max(4, Math.min(40, Number(_room.rayFog) || 18)); // tiles before full fog\n"
     "    const hC = this.bsRayHeight(_room);   // build 249: ceiling height in blocks (eye stays half a block up)\n"),
    # 3. Ceiling rows are cast at the room height (floor unchanged).
    ("        const rowDist = (H / 2) / p;   // build 240: camera height stays mid-screen when the view tilts",
     "        const rowDist = (isFloor ? H / 2 : H * (hC - 0.5)) / p;   // build 240 + 249: eye half a block up, ceiling hC up"),
    # 4. Billboards never poke through the ceiling: floaters come down, then too-big ones shrink.
    ("      const fullH = Math.min(H * 3, H / pd);\n      const dh = fullH * s2.sc;",
     "      if (s2.sc + s2.yb > hC - 0.02) { s2.yb = Math.max(0, hC - 0.02 - s2.sc); if (s2.sc > hC - 0.02) s2.sc = hC - 0.02; }   // build 249\n"
     "      const fullH = Math.min(H * 3, H / pd);\n      const dh = fullH * s2.sc;"),
    # 5. CEILING HEIGHT buttons under CEILING LOOK.
    ("      row([lab('CEILING LOOK', 'What the ceiling is made of.'), sel('rayCeilLook', 'Ceiling look')]),\n",
     "      row([lab('CEILING LOOK', 'What the ceiling is made of.'), sel('rayCeilLook', 'Ceiling look')]),\n"
     "      this.bsRayHeightUI(r, A),   // build 249\n"),
    # 6. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

# Wall columns (textured: alpha and solid branches; fog / flat colour fills) grow to the room height.
MULTI = [
    ("ctx.drawImage(wtex, texX, 0, 1, wtex.height, sx, half - lineH / 2, 1, lineH);",
     "this.bsRayWallCol(ctx, wtex, texX, sx, half + lineH / 2, lineH, hC);", 2),
    ("ctx.fillRect(sx, half - lineH / 2, 1, lineH)",
     "ctx.fillRect(sx, half + lineH / 2 - lineH * hC, 1, lineH * hC)", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 249 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.24.2'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.24.2'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 246 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 247 bundle")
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
