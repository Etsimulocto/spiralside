"""Patch the spiralside.com BloomStudio bundle from build 153 to build 154: the pause-menu ROOM map
shows the real art - your tile art, decor, room background, and the actual sprites of every
thing in the room - instead of coloured squares and symbols.

  * Tiles: the tile art (with its variants), tile sprites, decor and the room's background image,
    exactly as the Tiles / Map tools paint them.
  * Things: every placed thing drawn with the same look it has in the Map tool - your sprite
    skins where you set one, the built-in look otherwise (doors, chests, signs, NPC sprites,
    cards, props, platforms, spikes, weapons ...). Big things (wide doors, gates, platforms)
    keep their size. Collected things still drop off the map.
  * In the room you're in, enemies and bosses show where they are right now (defeated ones are gone),
    and you show as your player sprite with a pink ring.
  * Quest givers still get ! / ? over them; marks still sit on top.
  * The legend shows the little sprites too.
  * Menu editor > MAP PANEL: new SPRITES toggle (on). Off = the old colour-and-symbol map.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build154_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.45", "2.10.46"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "153", "154"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Art helpers + the new room painter. {GLYPH} = the Map tool's own "what does this thing look like"
# expression, copied out of the editor board so the map always matches the Map tool.
ART = r"""  // ---- Pause map with real art (build 154) ----
  BS_MAP_SKIP = { fog: 1, spawn: 1, kill: 1, keydown: 1, mousedown: 1, pushstop: 1, blockreset: 1, slime: 1, boss: 1 };
  bsMapEntGlyph(e) {
    // The look a thing has on the Map tool board (sprite skin if set, else the built-in look).
    return {GLYPH};
  }
  bsMapEntKey(e) { const k = Object.assign({}, e); delete k.cx; delete k.cy; delete k.r; return JSON.stringify(k); }
  bsMapPoll() {
    // Something is still loading: draw again shortly (bounded, so a broken image can't loop).
    if (this._bsMapPollT) return;
    this._bsMapPolls = (this._bsMapPolls || 0) + 1;
    if (this._bsMapPolls > 60) return;
    this._bsMapPollT = setTimeout(() => { this._bsMapPollT = null; this.forceUpdate(); }, 120);
  }
  bsMapEntImg(e) {
    // A rasterized image of a thing's look (cached; re-made when sprite skins change).
    if (!e) return null;
    const sz = Math.max(this.entCellW(e), this.entCellH(e)), key = 'map:' + this.bsMapEntKey(e) + ':' + sz;
    this._spImg = this._spImg || {};
    let rec = this._spImg[key];
    if (!rec) {
      // Rasterizing renders React into a hidden node, which can't happen mid-render: queue it
      // and build right after this render, then draw again.
      this._bsMapQ = this._bsMapQ || {};
      this._bsMapQ[key] = { e: e, sz: sz };
      if (!this._bsMapQT) this._bsMapQT = setTimeout(() => {
        this._bsMapQT = null;
        const q = this._bsMapQ || {}; this._bsMapQ = {};
        Object.keys(q).forEach(k => {
          if (this._spImg[k]) return;
          let el = null;
          try { el = this.bsMapEntGlyph(q[k].e); } catch (err) { el = null; }
          if (!el) { this._spImg[k] = { ready: true, img: null }; return; }
          this.glyphImage(k, el, q[k].sz);
        });
        this._bsMapPolls = 0; this.bsMapPoll();
      }, 0);
      return null;
    }
    if (!rec.ready) { this.bsMapPoll(); return null; }
    return rec.img || null;
  }
  bsMapImg(src) {
    // A plain image (tile art, sprites, room background) by data URL, cached.
    if (!src) return null;
    this._bsMapImgs = this._bsMapImgs || new Map();
    let im = this._bsMapImgs.get(src);
    if (!im) {
      if (this._bsMapImgs.size > 400) this._bsMapImgs.clear();
      im = new Image(); im.onload = () => this.bsMapPoll(); im.src = src;
      this._bsMapImgs.set(src, im);
    }
    return (im.complete && im.naturalWidth) ? im : null;
  }
  bsMapDrawRoom(cv, ri, o, preview) {
    // Paint one room: tiles + decor (real art, or flat colours with SPRITES off), things, marks, you.
    const R = this.bsMapRoomData(ri); if (!cv || !R || !R.cols) return;
    const S = cv.width / R.cols, ctx = cv.getContext('2d'); if (!ctx) return;
    this._bsMapPolls = 0;
    const s = this.state, cols = this.TILE_COLORS, art = o.art !== false, cur = ri === s.roomIndex, room = (s.rooms || [])[ri] || {};
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = '#05070d'; ctx.fillRect(0, 0, cv.width, cv.height);
    const bgu = art ? this.roomBgURL(cur ? Object.assign({}, room) : room) : null, bgi = bgu ? this.bsMapImg(bgu) : null;
    if (bgi) ctx.drawImage(bgi, 0, 0, cv.width, cv.height);
    if (!art) {
      for (let i = 0; i < R.cols * R.rows; i++) {
        const v = R.tiles[i] || 0; if (!v) continue;
        ctx.fillStyle = cols[v] || cols[1]; ctx.globalAlpha = 0.85;
        ctx.fillRect((i % R.cols) * S, Math.floor(i / R.cols) * S, S, S);
      }
      ctx.globalAlpha = 1;
    } else {
      const D = cur ? (s.decorMap || []) : this.roomDecor(room), VM = cur ? (s.varMap || []) : this.roomVar(room);
      const memo = {}, dmemo = {};
      const tileUrl = (v, k) => {
        const mk = v + ':' + k; if (mk in memo) return memo[mk];
        const au = this.tileHasArt(v, k) ? this.tileArtDataURL(v, k) : (this.tileHasArt(v) ? this.tileArtDataURL(v) : null);
        const sp = (s.tileSprites || [])[v];
        return (memo[mk] = au || ((sp != null && this.spriteHasArt(sp)) ? this.spriteDataURL(sp) : null));
      };
      for (let i = 0; i < R.cols * R.rows; i++) {
        const v = R.tiles[i] || 0, x = (i % R.cols) * S, y = Math.floor(i / R.cols) * S;
        if (!(bgi && v === 0)) {
          const c = cols[v] || cols[0];
          if (c !== 'transparent') { ctx.fillStyle = c; ctx.globalAlpha = this.isTri(v) ? 0.55 : 1; ctx.fillRect(x, y, S, S); ctx.globalAlpha = 1; }
        }
        if (!this.isTri(v)) {
          const n = this.tileVarCount(v); let k = 0;
          if (n > 1) {
            const ov = VM[i] | 0;
            if (ov > 0) k = (ov - 1) % n;
            else { let hx = (i + 1) * 2654435761 ^ (ri + 1) * 40503 ^ (v + 1) * 2246822519; hx = (hx ^ (hx >>> 13)) >>> 0; k = hx % n; }
          }
          const u = tileUrl(v, k), im = u ? this.bsMapImg(u) : null;
          if (im) ctx.drawImage(im, x, y, S, S);
        }
        const dv = D[i] || 0;
        if (dv > 0) {
          const di = this.decorBase(dv) - 1, rot = this.decorRotOf(dv), dk = di + ':' + rot;
          if (!(dk in dmemo)) dmemo[dk] = this.decorHasArt(di) ? this.decorDataURL(di, rot) : null;
          const dim = dmemo[dk] ? this.bsMapImg(dmemo[dk]) : null;
          if (dim) ctx.drawImage(dim, x, y, S, S);
        }
      }
    }
    const glyph = (x, y, g, c, big) => {
      const px = (x + 0.5) * S, py = (y + 0.5) * S;
      if (S < 7) { ctx.fillStyle = c; ctx.fillRect(px - S * 0.45, py - S * 0.45, S * 0.9, S * 0.9); return; }
      ctx.font = 'bold ' + Math.round(S * (big ? 1.35 : 1.1)) + 'px sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineWidth = Math.max(2, S * 0.25); ctx.strokeStyle = '#05070d'; ctx.strokeText(g, px, py);
      ctx.fillStyle = c; ctx.fillText(g, px, py);
    };
    const things = o.things ? this.bsMapThings(ri, o) : [];
    if (o.things && art) {
      // Every placed thing with its real look (same skip / collected rules as the symbols).
      const C = this._collected || {}, T = this.BS_MAP_THINGS, got = this.bsCardsGotIds();
      const draw = (e, fx, fy) => {
        const im = this.bsMapEntImg(e), w = this.entCellW(e) / 32, hh = this.entCellH(e) / 32, sz = Math.max(w, hh);
        if (im) { ctx.drawImage(im, (fx + (w - sz) / 2) * S, (fy + (hh - sz) / 2) * S, sz * S, sz * S); return true; }
        return false;
      };
      R.ents.forEach(e => {
        if (!e || e.cx == null || this.BS_MAP_SKIP[e.type]) return;
        if (e.type === 'coin' && !o.coins) return;
        const ct = T[e.type] ? T[e.type][3] : e.type;
        if (ct && C[ri + ':' + e.cx + ',' + e.cy + ':' + ct]) return;
        if (e.type === 'card' && e.cardId && got.has(e.cardId)) return;
        if (!draw(e, e.cx, e.cy) && T[e.type]) glyph(e.cx, e.cy, T[e.type][0], T[e.type][1]);
      });
      // The room you're in: enemies and bosses where they are now.
      if (cur && !preview) (this.runEnemies || []).forEach(en => {
        if (!en || en.dead) return;
        const fake = en.boss ? { type: 'boss', bossId: en.bossId } : { type: 'slime', enemyId: en.enemyId };
        if (!draw(fake, en.px / 32, en.py / 32)) { ctx.fillStyle = en.color || '#59e391'; ctx.beginPath(); ctx.arc((en.px / 32 + 0.5) * S, (en.py / 32 + 0.5) * S, S * 0.38, 0, Math.PI * 2); ctx.fill(); }
      });
      // Quest givers keep their ! / ? over the sprite.
      things.forEach(t => { if (t.g === '!' || t.g === '?') glyph(t.x, t.y - 0.75, t.g, t.c); });
    } else if (o.things) things.forEach(t => glyph(t.x, t.y, t.g, t.c));
    if (o.marks) this.bsMapMarks(ri).forEach(m => { const mk = this.BS_MAP_MARKS.find(z => z[0] === m.k) || this.BS_MAP_MARKS[0]; glyph(m.x, m.y, mk[1], mk[2], true); });
    if (cur) {
      const p = (this._bsDog && this.pet) ? this.pet : this.player;
      if (p) {
        const hx = (p.px + 16) / 32, hy = (p.py + 16) / 32, ps = s.playerSprite;
        const pim = (art && !(this._bsDog && this.pet) && ps != null && this.spriteHasArt(ps)) ? this.bsMapImg(this.spriteDataURL(ps)) : null;
        ctx.beginPath(); ctx.arc(hx * S, hy * S, Math.max(4, S * 0.7), 0, Math.PI * 2);
        ctx.lineWidth = Math.max(2, S * 0.14); ctx.strokeStyle = '#eb94ff';
        if (pim) { ctx.stroke(); ctx.drawImage(pim, (hx - 0.5) * S, (hy - 0.5) * S, S, S); }
        else { ctx.fillStyle = '#eb94ff'; ctx.fill(); ctx.strokeStyle = '#ffffff'; ctx.stroke(); }
      }
    }
  }
"""

# Self-test check (window.bloomHudTest()).
SELF_TEST = r"""      // Pause map art (2.10.46): every thing type has a Map-tool look, keys ignore position, SPRITES on by default.
      {
        const types = ['door', 'chest', 'sign', 'heart', 'key', 'save', 'tele', 'gate', 'spike', 'plat', 'coin', 'potion', 'powerup', 'questitem', 'barricade'];
        const looks = types.filter(t => { try { return !!this.bsMapEntGlyph({ type: t, cx: 0, cy: 0 }); } catch (e) { return false; } });
        ok('pause map art: things get their Map-tool look, cache key ignores position, SPRITES default on',
          looks.length === types.length && this.bsMapEntKey({ type: 'door', cx: 1, cy: 2, w: 2 }) === this.bsMapEntKey({ type: 'door', cx: 9, cy: 9, w: 2 })
          && this.bsMapOpts({}).art === true && !!this.BS_MAP_SKIP.fog, types.filter(t => looks.indexOf(t) < 0));
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.46', color: '#78a9ff', rows: [
          ['Pause map: real art', 'The ROOM map now shows your tile art, decor, room background and the real sprites of everything placed \u2014 doors, chests, NPCs, props, platforms, cards, pickups. In your room, enemies and bosses show where they are, and you show as your player sprite.'],
          ['MAP PANEL: SPRITES', 'Menu editor \u203a PANELS \u203a MAP PANEL \u203a SPRITES. Off gives the simple colour-and-symbol map.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    # New option, default on.
    ("  BS_MAP_OPTS = { world: true, things: true, coins: false, marks: true, unvisited: 'dim' };",
     "  BS_MAP_OPTS = { world: true, things: true, coins: false, marks: true, unvisited: 'dim', art: true };"),
    # The things list carries its entity (for the legend's little sprites).
    ("      out.push({ x: e.cx + (Math.max(1, e.w || 1) - 1) / 2, y: e.cy + (Math.max(1, e.h || 1) - 1) / 2, g: g, c: c, n: n });",
     "      out.push({ x: e.cx + (Math.max(1, e.w || 1) - 1) / 2, y: e.cy + (Math.max(1, e.h || 1) - 1) / 2, g: g, c: c, n: n, e: e });"),
    # Legend: the sprite when there is one.
    ("legend.push(h('span', { key: t.n, style: { whiteSpace: 'nowrap' } }, h('b', { style: { color: t.c } }, t.g), ' ' + t.n));",
     "const li = o.art !== false ? this.bsMapEntImg(t.e) : null; legend.push(h('span', { key: t.n, style: { whiteSpace: 'nowrap', display: 'inline-flex', alignItems: 'center', gap: '3px' } }, li ? h('img', { src: li.src, alt: '', style: { width: '1.5em', height: '1.5em', imageRendering: 'pixelated', objectFit: 'contain' } }) : h('b', { style: { color: t.c } }, t.g), t.n));"),
    # Menu editor toggle.
    ("        tg('coins', 'COINS', 'Coins on the map too'), tg('marks', 'MARKS', 'Players can drop their own marks')),",
     "        tg('coins', 'COINS', 'Coins on the map too'), tg('marks', 'MARKS', 'Players can drop their own marks'), tg('art', 'SPRITES', 'Real tile art and sprites (off = colours and symbols)')),"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def glyph_expr(app):
    """The Map tool board's per-thing look expression (editor branch), without 'const glyph ='."""
    start_txt = "        const glyph = e.type === 'card' ? this.bsCardGlyph(26, e.cardId)"
    if app.count(start_txt) != 1:
        raise ValueError("Map-tool glyph expression not found exactly once")
    a = app.index(start_txt)
    b = app.index(";\n", a)
    return app[a + len("        const glyph = "):b]


def patch_app(app):
    """All build 154 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # Swap build 152's bsMapDrawRoom for the art painter (up to bsMapDrawWorld).
    a = app.index("  bsMapDrawRoom(cv, ri, o, preview) {")
    b = app.index("  bsMapDrawWorld(cv, L, o, preview) {", a)
    app = app[:a] + ART.replace("{GLYPH}", glyph_expr(app)) + app[b:]
    for old, new in PATCHES:
        patch(old, new)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.45'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.45'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 153 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 154 bundle")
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
