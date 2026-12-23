"""Patch the spiralside.com BloomStudio bundle from build 241 to build 242: minimap corner.

  FPS - GAME SETTINGS gets MAP CORNER (top-left / top-right / bottom-left / bottom-right), so the
  minimap can sit clear of the game's own HUD badges. Default stays top-right.
  Enemies with a SPRITE draw from its pixels in first-person (true proportions - a boss was squashed -
  and crisp), and a dead enemy no longer hands its hit flash to another billboard.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build242_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.20.0", "2.20.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "241", "242"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 242: minimap corner setting.
      {
        const keep = this.state.fpsCfg;
        let r = [];
        try {
          this.state.fpsCfg = null; r.push(this.bsFpsCfg().mapPos === 'tr');
          this.state.fpsCfg = { mapPos: 'bl' }; r.push(this.bsFpsCfg().mapPos === 'bl');
          this.state.fpsCfg = { mapPos: 'zz' }; r.push(this.bsFpsCfg().mapPos === 'tr');
        } finally { this.state.fpsCfg = keep; }
        ok('first-person minimap corner', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.20.1', color: '#ff9d5c', rows: [
          ['Minimap corner', 'FPS \u00b7 GAME SETTINGS \u203a MAP CORNER puts the minimap in any corner, clear of your HUD.'],
          ['Sharper monsters', 'In first-person, enemies and bosses with a sprite draw straight from its pixels \u2014 crisp, and the right shape.']
        ] },
"""

PATCHES = [
    ("  FPS_CFG_DEF = { fov: 60, sens: 50, mouse: true, pitch: true, invert: false, fill: true, map: 'off', res: 'med' };\n",
     "  FPS_CFG_DEF = { fov: 60, sens: 50, mouse: true, pitch: true, invert: false, fill: true, map: 'off', res: 'med', mapPos: 'tr' };   // build 242: mapPos\n"),
    ("    if (!this.FPS_RES[o.res]) o.res = 'med';\n",
     "    if (!this.FPS_RES[o.res]) o.res = 'med';\n    if (['tl', 'tr', 'bl', 'br'].indexOf(o.mapPos) < 0) o.mapPos = 'tr';   // build 242\n"),
    ("      const cx = W - R - 10, cy = R + 10, ppx = (this.player.px + 16) / 32, ppy = (this.player.py + 16) / 32;\n",
     "      // build 242: MAP CORNER\n"
     "      const cx = c.mapPos[1] === 'l' ? R + 10 : W - R - 10, cy = c.mapPos[0] === 'b' ? H - R - 10 : R + 10, ppx = (this.player.px + 16) / 32, ppy = (this.player.py + 16) / 32;\n"),
    ("      pick('SHARPNESS',",
     "      pick('MAP CORNER', 'Where the minimap sits, so it stays clear of your HUD.', 'mapPos', [['tl', '\\u25e4', 'Top-left'], ['tr', '\\u25e5', 'Top-right'], ['bl', '\\u25e3', 'Bottom-left'], ['br', '\\u25e2', 'Bottom-right']]),\n"
     "      pick('SHARPNESS',"),
]

# Enemies that have a SPRITE draw from its pixels (true proportions, crisp) - a boss's board element
# is not square, so its raster came out squashed. Also: a dead enemy no longer passes its hit flash
# to the previous billboard.
EN_OLD = "    (this.runEnemies || []).forEach((en, i) => { if (!en.dead) add(en.px + 16, en.py + 16, (this.enemyEls || [])[i], 'en:' + en.shape + ':' + en.color + (en.boss ? ':b' : '') + ':s' + (en.sprite != null ? en.sprite : -1), en.color || '#e6604a', (en.scale || 1)); sp[sp.length - 1].fx = this.bsRayFxOf(en); });\n"
EN_NEW = r"""    (this.runEnemies || []).forEach((en, i) => {
      if (en.dead) return;
      add(en.px + 16, en.py + 16, (this.enemyEls || [])[i], 'en:' + en.shape + ':' + en.color + (en.boss ? ':b' : '') + ':s' + (en.sprite != null ? en.sprite : -1), en.color || '#e6604a', (en.scale || 1));
      const _s = sp[sp.length - 1]; _s.fx = this.bsRayFxOf(en);
      _s.rec = this.bsRaySpriteRec(en.sprite);   // build 242: straight from the sprite's pixels
    });
"""
REC_OLD = "      const rec = s2.glyphEl ? this.glyphImage(s2.key, s2.glyphEl, s2.gsize || 32) : (s2.el && s2.key ? this.rasterEl(s2.key, s2.el) : null);\n"
REC_NEW = "      const rec = s2.rec ? s2.rec : s2.glyphEl ? this.glyphImage(s2.key, s2.glyphEl, s2.gsize || 32) : (s2.el && s2.key ? this.rasterEl(s2.key, s2.el) : null);\n      ctx.imageSmoothingEnabled = !s2.rec;   // build 242: sprite pixels stay sharp\n"
SPR_CODE = r"""  bsRaySpriteRec(si) {
    // Build 242: an <img> of sprite si's first frame for first-person billboards (null = no art).
    if (si == null || si < 0 || !(this.state.sprites || [])[si] || !this.spriteHasArt(si)) return null;
    const url = this.spriteDataURL(si, 0); if (!url) return null;
    const C = (this._raySpr = this._raySpr || {}), k = si + ':' + url.length + ':' + url.slice(-24);
    let rec = C[k];
    if (!rec) { rec = C[k] = { img: null, ready: false, aspect: 1 }; const im = new Image(); im.onload = () => { rec.img = im; rec.ready = true; rec.aspect = (im.naturalWidth || 1) / (im.naturalHeight || 1); }; im.src = url; }
    return rec;
  }
"""
PATCHES += [(EN_OLD, EN_NEW), (REC_OLD, REC_NEW), ("  bsRayFxOf(en) {\n", SPR_CODE + "  bsRayFxOf(en) {\n")]

PATCHES += [
    ("          try { tg.drawImage(rec.img, 0, 0, tw, th); } catch (e) { rec.img = null; }\n",
     "          tg.imageSmoothingEnabled = !s2.rec;   // build 242: sprite pixels stay sharp through the fog tint\n          try { tg.drawImage(rec.img, 0, 0, tw, th); } catch (e) { rec.img = null; }\n"),
    ("    this.bsRayShots(ctx, W, H, half, plane, dir, px, py, zbuf);\n",
     "    ctx.imageSmoothingEnabled = true;   // build 242: back to normal after sharp sprites\n    this.bsRayShots(ctx, W, H, half, plane, dir, px, py, zbuf);\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 242 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.20.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.20.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 241 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 242 bundle")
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
