"""Patch the spiralside.com BloomStudio bundle from build 190 to build 191: ramp art + Ice replaces Path.

  Ramps:
  * Tiles > TILE ART now has RAMP. Paint it as a full square; each of the four ramp directions
    ((4 directions)) shows only its own half of that art (bsRampArtURL masks it per direction), on top of
    the base colour, in the editor and in play (canvas layer).
  * BASE COLOUR, COLLISION, TILE LAYER and FLY OVER set on RAMP apply to all four directions.
  * Ramp art survives import / cloud restore (tileArt kept to index 7, tileTop to 10).
  * Ramp has no variants (the variant row is hidden for it).

  Ice (replaces Path, tile 6 - Path had no gameplay of its own):
  * Name ICE, pale blue base colour (any project override still wins).
  * Top-down: on ice the hero keeps sliding - speeding up and slowing down gradually, stopping at walls.
  * Side-scroll: Ice is solid ground; on it you slide the same way, and a jump keeps the slide's
    momentum until you land on normal ground.
  * The hero's sliding is stamped as the mover for the "who is moving the hero" probe.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build191_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.82", "2.10.83"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "190", "191"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Ramp art + Ice (build 191) ----
  bsRampIds(v) { return this.isTri(v) ? [7, 8, 9, 10] : [v]; }
  bsRampArtURL(v) {
    // RAMP art (tile 7's art) masked to the filled half of ramp direction v. Null when no art.
    if (!this.isTri(v) || !this.tileHasArt(7)) return null;
    const art = this.tileVarPx(7, 0), pc = this.state.penColors || this.PEN_COLORS;
    if (this._rampSrcA !== art || this._rampSrcP !== pc) { this._rampSrcA = art; this._rampSrcP = pc; this._rampUrl = {}; }
    if (this._rampUrl[v]) return this._rampUrl[v];
    const tn = this.taN(art);
    const cv = document.createElement('canvas'); cv.width = tn; cv.height = tn;
    const ctx = cv.getContext('2d');
    for (let i = 0; i < tn * tn; i++) {
      const p = art[i]; if (!p) continue;
      const x = i % tn, y = (i / tn) | 0;
      const inside = v === 7 ? y >= x : v === 8 ? y >= tn - 1 - x : v === 9 ? y <= tn - 1 - x : y <= x;
      if (inside) { ctx.fillStyle = pc[p] || '#000'; ctx.fillRect(x, y, 1, 1); }
    }
    return (this._rampUrl[v] = cv.toDataURL());
  }
  bsOnIce() {
    // Top-down: the hero's centre cell is Ice (tile 6).
    if (!this.player) return false;
    const cx = Math.floor((this.player.px + 16) / 32), cy = Math.floor((this.player.py + 16) / 32);
    return this.state.mapTiles[cy * this.state.cols + cx] === 6;
  }
  bsIceUnder() {
    // Side-scroll: either foot stands on Ice.
    if (!this.player) return false;
    const cols = this.state.cols, fy = Math.floor((this.player.py + 34) / 32);
    if (fy < 0 || fy >= this.state.rows) return false;
    const T = this.state.mapTiles, l = Math.floor((this.player.px + 6) / 32), r = Math.floor((this.player.px + 26) / 32);
    return T[fy * cols + l] === 6 || T[fy * cols + r] === 6;
  }
  bsIceMoveTD(dx, dy, step, dt) {
    // Top-down move with ice momentum: on ice, velocity eases toward the input (slow grip, long glide).
    if (!(dt > 0) || !this.bsOnIce()) { this._iceOn = false; this._iceVx = 0; this._iceVy = 0; if (dx || dy) this.movePlayer(dx * step, dy * step); return; }
    const sp = step / dt;
    if (!this._iceOn) { this._iceOn = true; this._iceVx = dx * sp; this._iceVy = dy * sp; }
    const k = Math.min(1, ((dx || dy) ? 2.4 : 0.7) * dt);
    this._iceVx += (dx * sp - this._iceVx) * k;
    this._iceVy += (dy * sp - this._iceVy) * k;
    if (!dx && Math.abs(this._iceVx) < 3) this._iceVx = 0;
    if (!dy && Math.abs(this._iceVy) < 3) this._iceVy = 0;
    const bx = this.player.px, by = this.player.py, mx = this._iceVx * dt, my = this._iceVy * dt;
    if (!mx && !my) return;
    this.movePlayer(mx, my);
    if (!dx && !dy) this._mvSrc = 'ICE slide';
    if (Math.abs(mx) > 0.05 && Math.abs(this.player.px - bx) < Math.abs(mx) * 0.25) this._iceVx = 0;
    if (Math.abs(my) > 0.05 && Math.abs(this.player.py - by) < Math.abs(my) * 0.25) this._iceVy = 0;
  }
  bsIceMoveSS(dir, spd, dt, grounded) {
    // Side-scroll move with ice momentum (on ice, and in the air after leaving it).
    const onIce = grounded && this.bsIceUnder();
    if (!this._iceSOn) { this._iceSOn = true; this._iceS = dir * spd; }
    const k = Math.min(1, (onIce ? (dir ? 2.6 : 0.8) : (dir ? 3.5 : 0.4)) * dt);
    this._iceS += (dir * spd - this._iceS) * k;
    if (!dir && Math.abs(this._iceS) < 3) this._iceS = 0;
    const bx = this.player.px, mx = this._iceS * dt;
    if (!mx) return;
    this.moveAxisX(mx);
    if (!dir) this._mvSrc = 'ICE slide';
    if (Math.abs(this.player.px - bx) < Math.abs(mx) * 0.25) this._iceS = 0;
  }
  tileArtDataURL(v, k) {"""

SELF_TEST = r"""      // Build 191: ramp art is masked per direction; Ice is named, solid in side-scroll play, and slides.
      {
        const keep = { ta: this.state.tileArt, run: this.state.running, ss: this._ssMode, mt: this.state.mapTiles, c: this.state.cols, rw: this.state.rows, ts: this.state.tileSolid, p: this.player, io: this._iceOn, vx: this._iceVx, vy: this._iceVy, mv: this.movePlayer };
        let r = [];
        try {
          const art = new Array(256).fill(1); const ta = (this.state.tileArt || []).slice(); ta[7] = art; this.state.tileArt = ta;
          const u7 = this.bsRampArtURL(7), u10 = this.bsRampArtURL(10);
          r.push(!!u7 && !!u10 && u7 !== u10, this.TILE_NAMES[6] === 'Ice');
          this.state.cols = 2; this.state.rows = 1; this.state.mapTiles = [6, 6]; this.state.tileSolid = []; this.state.running = true; this._ssMode = true;
          r.push(this.solidAt(0, 0, true) === true);
          this._ssMode = false;
          r.push(this.solidAt(0, 0, true) === false);
          let moved = 0; this.movePlayer = (x, y) => { moved += x; this.player.px += x; this.player.py += y; };
          this.player = { px: 0, py: 0 }; this._iceOn = false;
          this.bsIceMoveTD(1, 0, 2, 0.016); this.bsIceMoveTD(0, 0, 2, 0.016);
          r.push(moved > 3.5);
        } finally { this.state.tileArt = keep.ta; this.state.running = keep.run; this._ssMode = keep.ss; this.state.mapTiles = keep.mt; this.state.cols = keep.c; this.state.rows = keep.rw; this.state.tileSolid = keep.ts; this.player = keep.p; this._iceOn = keep.io; this._iceVx = keep.vx; this._iceVy = keep.vy; this.movePlayer = keep.mv; this._rampSrcA = null; }
        ok('ramp art per direction; Ice named, solid only in side-scroll play, keeps sliding', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.83', color: '#a8e6ff', rows: [
          ['Ramp art', 'Tiles \u203a TILE ART \u203a RAMP: paint it like a full square \u2014 each ramp direction shows its own half. BASE COLOUR, COLLISION, TILE LAYER and FLY OVER set there cover all four ramps.'],
          ['Ice replaces Path', 'The Path tile is now ICE. Top-down: you slide and take a moment to grip. Side-scroll: ice is solid ground you skid on, and a jump keeps the slide\u2019s speed. Path had no gameplay, so painted Path cells simply become ice.']
        ] },
"""

TRI_OLD = """      if (this.isTri(v)) {
        const tri = this.triBG(v);
        const under = hasBg ? 'transparent' : this.TILE_COLORS[0];
        bg = decorUrl ? { backgroundColor: under, backgroundImage: 'url(' + decorUrl + '),' + tri, backgroundSize: '100% 100%', imageRendering: 'pixelated' } : { backgroundColor: under, backgroundImage: tri };
      }
"""
TRI_NEW = """      const rampUrl = this.isTri(v) ? this.bsRampArtURL(v) : null;
      if (this.isTri(v)) {
        const tri = this.triBG(v);
        const under = hasBg ? 'transparent' : this.TILE_COLORS[0];
        const lay = (decorUrl ? ['url(' + decorUrl + ')'] : []).concat(rampUrl ? ['url(' + rampUrl + ')'] : []).concat([tri]);
        bg = { backgroundColor: under, backgroundImage: lay.join(','), backgroundSize: '100% 100%', imageRendering: 'pixelated' };
      }
"""

PATCHES = [
    ("  tileArtDataURL(v, k) {", CODE),
    # Ice replaces Path.
    ("BS_TILE_COLORS = ['#0e1120','#59e391','#78a9ff','#6b6f8a','#f8d66d','#ff6f91','#d85cff','#8d92b0','#8d92b0','#8d92b0','#8d92b0'];",
     "BS_TILE_COLORS = ['#0e1120','#59e391','#78a9ff','#6b6f8a','#f8d66d','#ff6f91','#a8e6ff','#8d92b0','#8d92b0','#8d92b0','#8d92b0'];"),
    ("TILE_NAMES = ['Void','Grass','Water','Stone','Sand','Lava','Path','Ramp \u25e3','Ramp \u25e2','Ramp \u25e4','Ramp \u25e5'];",
     "TILE_NAMES = ['Void','Grass','Water','Stone','Sand','Lava','Ice','Ramp \u25e3','Ramp \u25e2','Ramp \u25e4','Ramp \u25e5'];"),
    ("    if (v === 3) return true;\n    if (v >= 7 && v <= 10 && !ignoreTri) return true;",
     "    if (v === 3) return true;\n    if (v === 6 && this._ssMode && this.state.running) return true;\n    if (v >= 7 && v <= 10 && !ignoreTri) return true;"),
    ("        const speed = (sprint ? pbase * 1.6 : pbase) * dt;\n        this.tryPushBlocks(dx, dy);\n        if (dx || dy) this.movePlayer(dx * speed, dy * speed);\n",
     "        const speed = (sprint ? pbase * 1.6 : pbase) * dt;\n        this.tryPushBlocks(dx, dy);\n        this.bsIceMoveTD(dx, dy, speed, dt);\n"),
    ("    if (dir !== 0) this.moveAxisX(dir * spd * dt);\n",
     "    if (!this._petMove && ((wasGrounded && this.bsIceUnder()) || (!wasGrounded && this._iceSOn))) this.bsIceMoveSS(dir, spd, dt, wasGrounded);\n"
     "    else { if (!this._petMove) { this._iceSOn = false; this._iceS = 0; } if (dir !== 0) this.moveAxisX(dir * spd * dt); }\n"),
    # Ramp art in the editor grid and the play canvas.
    (TRI_OLD, TRI_NEW),
    ("tcList[i] = { v: v, col: this.TILE_COLORS[v], url: url,", "tcList[i] = { v: v, col: this.TILE_COLORS[v], url: rampUrl || url,"),
    ("      if (p && cellEls[i] && p.v === v && p.dv === dv && p.url === url && p.decorUrl === decorUrl",
     "      if (p && cellEls[i] && p.v === v && p.dv === dv && p.url === url && p.ru === rampUrl && p.decorUrl === decorUrl"),
    ("      cellPrev[i] = { v: v, dv: dv, url: url, decorUrl: decorUrl,", "      cellPrev[i] = { v: v, dv: dv, url: url, ru: rampUrl, decorUrl: decorUrl,"),
    ("        ctx.closePath(); ctx.fill();\n      } else {", "        ctx.closePath(); ctx.fill();\n        draw(c.url, x, y);\n      } else {"),
    # Tiles tool: RAMP in TILE ART; settings cover all four ramp tiles.
    ("      tileEditSwatches: [1, 2, 3, 4, 5, 6].map(v =>", "      tileEditSwatches: [1, 2, 3, 4, 5, 6, 7].map(v =>"),
    ("label: this.TILE_NAMES[v].toUpperCase() + (this.tileHasArt(v) ? ' \u00b7' : ''), onClick: () => this.setTileEdit(v)",
     "label: (v === 7 ? 'RAMP' : this.TILE_NAMES[v].toUpperCase()) + (this.tileHasArt(v) ? ' \u00b7' : ''), onClick: () => this.setTileEdit(v)"),
    ("const assetTiles = [1, 2, 3, 4, 5, 6].map(v =>", "const assetTiles = [1, 2, 3, 4, 5, 6, 7].map(v =>"),
    ("showTileVars: !this.isDecorEditMode(),", "showTileVars: !this.isDecorEditMode() && !this.isTri(s.tileEditIndex || 1),"),
    ("      ts[v] = mode; return { tileSolid: ts };", "      this.bsRampIds(v).forEach(j => { ts[j] = mode; }); return { tileSolid: ts };"),
    ("      tf[v] = on; return { tileFly: tf };", "      this.bsRampIds(v).forEach(j => { tf[j] = on; }); return { tileFly: tf };"),
    ("tt[v] = !tt[v]; return { tileTop: tt };", "const nt = !tt[v]; this.bsRampIds(v).forEach(j => { tt[j] = nt; }); return { tileTop: tt };"),
    ("while (tb.length <= v) tb.push(null); tb[v] = c == null ? null : c; return { tileBase: tb };",
     "while (tb.length <= 10) tb.push(null); this.bsRampIds(v).forEach(j => { tb[j] = c == null ? null : c; }); return { tileBase: tb };"),
    ("this.TILE_NAMES[v].toUpperCase() + ' \\u00b7 BASE COLOUR'", "(this.isTri(v) ? 'RAMP (ALL 4)' : this.TILE_NAMES[v].toUpperCase()) + ' \\u00b7 BASE COLOUR'"),
    ("    this.log('Editing ' + this.TILE_NAMES[v] + ' tile art', '#d85cff');",
     "    this.log(v === 7 ? 'Editing Ramp art \\u2014 paint a full square; each ramp direction shows its own half.' : ('Editing ' + this.TILE_NAMES[v] + ' tile art'), '#d85cff');"),
    # Keep ramp art + ramp tile layer through import / cloud restore.
    ("next.tileArt = d.tileArt.slice(0, 7);", "next.tileArt = d.tileArt.slice(0, 8);"),
    ("if (Array.isArray(d.tileTop)) next.tileTop = d.tileTop.slice(0, 7);", "if (Array.isArray(d.tileTop)) next.tileTop = d.tileTop.slice(0, 11);"),
    # Manual: TILES section.
    ("          ['Ramps', 'Triangle tiles in the Ground palette. Click the swatch again (or \\u27f3 ROTATE RAMP) to spin \\u25e3\\u25e2\\u25e4\\u25e5 \\u2014 you run smoothly up the slope.'],\n",
     "          ['Ramps', 'Triangle tiles in the Ground palette. Click the swatch again (or \\u27f3 ROTATE RAMP) to spin \\u25e3\\u25e2\\u25e4\\u25e5 \\u2014 you run smoothly up the slope. TILE ART \\u203a RAMP: paint a full square; each direction shows its own half.'],\n"
     "          ['Ice', 'Slippery floor. Top-down: you slide and take a moment to grip. Side-scroll: solid ground you skid on \\u2014 a jump keeps the slide\\u2019s speed.'],\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 191 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.82'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.82'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 190 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 191 bundle")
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
