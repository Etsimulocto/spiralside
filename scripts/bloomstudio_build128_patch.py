"""Patch the spiralside.com BloomStudio bundle from build 127 to build 128: the ENTITIES shelf.

Every entity look in one list inside the Sprite tool, so redrawing one never means hunting for files:

  * The sprite library gets a fifth shelf, ENTITIES: every skinnable entity (and each of its states,
    like Chest CLOSED / OPEN, Door CLOSED / OPEN) plus every weapon, with its current look.
  * NEW COPY makes a new sprite from the current look and switches the entity to it, ready to draw.
    The original is never touched: a custom sprite stays in the library, and a built-in look is
    copied as pixel art (snapped to your existing palette, so no new colours appear).
  * LOOK switches between the built-in look and every copy you've made (they live in the folder
    Looks/<entity>), so going back to the original is one pick.
  * EDIT jumps to the sprite the entity uses now.
  * Two new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build128_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.19", "2.10.20"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "127", "128"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# Component methods
# ---------------------------------------------------------------------------------------------
LOOK_METHODS = r"""
  // ---- ENTITIES shelf (build 128) ----
  // Readable names for the skinnable entity kinds (anything missing is capitalised as-is).
  BS_ENT_NAMES = { questitem: 'Quest Item', blockreset: 'Block Reset', digspot: 'Dig Spot', hookblock: 'Hook Block',
    petdoor: 'Pet Door', bombwall: 'Bomb Wall', belt: 'Conveyor', gateswitch: 'Gate Switch', light: 'Lamp',
    missiledoor: 'Missile Door', missilepack: 'Missile Pack', pushblock: 'Push Block', save: 'Save Station',
    spike: 'Spikes', plat: 'Platform', ballvent: 'Ball Vent', timerpad: 'Timer Pad', jumppad: 'Jump Pad',
    firebar: 'Fire Bar', tele: 'Teleport' };
  bsEntityLooks() {
    // Every look that can be skinned: entity kinds x their states, plus every weapon. Sorted by name.
    const out = [], nm = k => this.BS_ENT_NAMES[k] || (k.charAt(0).toUpperCase() + k.slice(1));
    this.SKINNABLE.forEach(k => (this.SKIN_SLOTS[k] || [['', '']]).forEach(([st, lab]) =>
      out.push({ key: st ? k + ':' + st : k, kind: k, state: st || '', label: nm(k) + (lab ? ' \u00b7 ' + lab : '') })));
    Object.keys(this.WEAPONS || {}).forEach(id => out.push({ key: 'weapon:' + id, kind: 'weapon', weapon: id, state: '', label: 'Weapon \u00b7 ' + ((this.WEAPONS[id] || {}).name || id) }));
    return out.sort((a, b) => a.label.localeCompare(b.label));
  }
  bsDefaultLook(e, size) {
    // The built-in (vector) look for an entry, ignoring any skin.
    let g = null;
    this._noSkin = true;
    try { g = e.kind === 'weapon' ? this.weaponGlyph(size, e.weapon) : this.entityDefaultGlyph(e.kind, size, e.state || undefined); } catch (x) { g = null; }
    this._noSkin = false;
    return g;
  }
  bsNearestPen(r, g, b) {
    // Closest existing palette colour (never index 0, which is transparent).
    const pc = this.state.penColors || this.PEN_COLORS;
    let bi = 1, bd = Infinity;
    pc.forEach((hx, i) => {
      if (!i) return;
      const m = /^#([0-9a-f]{6})/i.exec(hx || ''); if (!m) return;
      const v = parseInt(m[1], 16), dr = (v >> 16) - r, dg = ((v >> 8) & 255) - g, db = (v & 255) - b;
      const d = dr * dr * 2 + dg * dg * 4 + db * db * 3;
      if (d < bd) { bd = d; bi = i; }
    });
    return bi;
  }
  bsToPalette(img, n) {
    // Draw an image at n x n and snap every solid pixel to the existing palette.
    const cv = document.createElement('canvas'); cv.width = n; cv.height = n;
    const ctx = cv.getContext('2d'); ctx.drawImage(img, 0, 0, n, n);
    const d = ctx.getImageData(0, 0, n, n).data, out = new Array(n * n).fill(0), memo = {};
    for (let i = 0; i < n * n; i++) {
      const p = i * 4; if (d[p + 3] < 128) continue;
      const k = d[p] + ',' + d[p + 1] + ',' + d[p + 2];
      out[i] = memo[k] != null ? memo[k] : (memo[k] = this.bsNearestPen(d[p], d[p + 1], d[p + 2]));
    }
    return out;
  }
  bsCopyLook(e) {
    // New sprite from the current look (custom sprite copied, built-in look rasterised), assigned to the entity.
    if (this.state.sprites.length >= this.capFor('sprites')) { this.openUpgrade('sprites'); return; }
    const folder = 'Looks/' + e.label, cur = this._skinIdx(e.key);
    const finish = (pixels, frames, extra) => {
      const n = (this.state.sprites || []).filter(sp => sp.folder === folder).length;
      const base = e.label.toLowerCase().replace(/ \u00b7 /g, ' ') + ' look';
      const sp = Object.assign({ name: base + (n ? ' ' + (n + 1) : ''), pixels, folder }, (frames && frames.length) ? { frames } : {}, extra || {});
      const idx = this.state.sprites.length;
      this.setState(s => ({ sprites: s.sprites.concat([sp]), spriteIndex: idx, spriteFrame: 0 }), () => this.setEntitySkin(e.key, idx));
      this.log(e.label + ' \u2192 new copy "' + sp.name + '" \u00b7 now editing it. The original is kept (LOOK switches back).', '#59e391');
    };
    if (cur >= 0 && this.state.sprites[cur]) {
      const o = this.state.sprites[cur], extra = {};
      ['spd', 'gscale', 'anchor', 'mask', 'solid'].forEach(k => { if (o[k] != null) extra[k] = o[k]; });
      finish(o.pixels.slice(), (o.frames || []).map(f => f.slice()), extra);
      return;
    }
    const el = this.bsDefaultLook(e, 32);
    if (!el) { finish(new Array(1024).fill(0)); return; }
    const gi = this.glyphImage('bscopy:' + e.key + ':' + Date.now(), el, 32);
    let tries = 0;
    const poll = () => {
      if (!gi.ready) { if (++tries < 50) setTimeout(poll, 60); else finish(new Array(1024).fill(0)); return; }
      finish(gi.img && gi.img.naturalWidth ? this.bsToPalette(gi.img, 32) : new Array(1024).fill(0));
    };
    setTimeout(poll, 0);
  }
  bsEntityRows(q) {
    // The ENTITIES shelf: one row per look with its thumbnail, LOOK picker, EDIT and NEW COPY.
    const h = React.createElement, s = this.state;
    const list = this.bsEntityLooks().filter(e => !q || e.label.toLowerCase().includes(q) || e.key.includes(q));
    if (!list.length) return [h('div', { key: 'none', style: { fontSize: '8px', color: '#5b6079', padding: '6px 0' } }, 'No entities match.')];
    const btn = (label, onClick, title, extra) => h('button', { onClick, title, style: Object.assign({ padding: '4px 6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#b6b0ca', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit', whiteSpace: 'nowrap' }, extra || {}) }, label);
    return list.map(e => {
      const cur = this._skinIdx(e.key), has = cur >= 0 && !!s.sprites[cur] && this.spriteHasArt(cur);
      const thumb = has
        ? h('div', { style: { width: '28px', height: '28px', backgroundImage: 'url(' + this.spriteDataURL(cur, 0) + ')', backgroundSize: '100% 100%', imageRendering: 'pixelated' } })
        : h('div', { style: { width: '28px', height: '28px', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' } }, this.bsDefaultLook(e, 26));
      const folder = 'Looks/' + e.label;
      const opts = s.sprites.map((sp, i) => [sp, i]).filter(([sp, i]) => sp && (sp.folder === folder || i === cur));
      const pick = h('select', {
        value: String(has ? cur : -1), title: 'Which look this entity uses',
        onChange: ev => { const v = Number(ev.target.value); this.setEntitySkin(e.key, v); this.log(e.label + ' \u2192 ' + (v < 0 ? 'built-in look' : ((s.sprites[v] || {}).name || 'sprite')), '#f8d66d'); },
        style: { flex: 1, minWidth: 0, padding: '3px 4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: has ? '#f8d66d' : '#8f93af', fontSize: '8px', fontFamily: 'inherit' }
      }, [h('option', { key: '-1', value: '-1', style: { background: '#151a30' } }, 'BUILT-IN')].concat(opts.map(([sp, i]) => h('option', { key: String(i), value: String(i), style: { background: '#151a30' } }, sp.name))));
      return h('div', { key: 'ent-' + e.key, style: { display: 'flex', alignItems: 'center', gap: '6px', padding: '5px', marginBottom: '4px', border: '1px solid ' + (has && cur === s.spriteIndex ? '#d85cff' : '#1b1f36'), borderRadius: '4px', background: '#12152a' } },
        h('div', { style: { flex: '0 0 28px', borderRadius: '3px', background: 'repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/8px 8px' } }, thumb),
        h('div', { style: { flex: 1, minWidth: 0 } },
          h('div', { style: { fontSize: '9px', color: '#f7f3ff', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', marginBottom: '3px' }, title: e.label }, e.label),
          h('div', { style: { display: 'flex', gap: '4px', alignItems: 'center' } }, pick,
            has ? btn('EDIT', () => this.selectSprite(cur), 'Edit the sprite this entity uses now') : null,
            btn('NEW COPY', () => this.bsCopyLook(e), 'Copy the current look into a new sprite and use it. The original stays.', { borderColor: '#59e391', color: '#59e391' }))));
    });
  }
"""

# Two checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // ENTITIES shelf (2.10.20): states and weapons are listed; palette snapping never picks transparent.
      {
        const keys = this.bsEntityLooks().map(e => e.key);
        ok('entities: chest open/closed and a weapon are listed', keys.includes('chest') && keys.includes('chest:open') && keys.some(k => k.indexOf('weapon:') === 0), keys.length);
        ok('entities: copies snap to a real palette colour', this.bsNearestPen(255, 255, 255) > 0 && this.bsNearestPen(0, 0, 0) > 0, null);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.20', color: '#f8d66d', rows: [
          ['ENTITIES shelf', 'Sprite tool \u2192 SPRITES \u2192 ENTITIES lists every entity look (each chest, door and gate state too) and every weapon, with the look it uses now.'],
          ['NEW COPY', 'Makes a new sprite from the current look and switches the entity to it, ready to draw. The original is kept: pick it again under LOOK. Built-in looks are copied as pixel art in your own palette.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 128 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- New methods, inserted before the library view. ---
    patch("  bsLibrary() {", LOOK_METHODS + "  bsLibrary() {")

    # --- Library: a fifth shelf. The ALL grouping no longer runs for it. ---
    patch("    } else {\n      groups = byKey(all, i => s.sprites[i].folder, 'Unfiled');",
          "    } else if (shelf !== 'entities') {\n      groups = byKey(all, i => s.sprites[i].folder, 'Unfiled');")
    patch("loose: s.sprites.filter((sp, i) => !used[i] && !sp.slot).length",
          "loose: s.sprites.filter((sp, i) => !used[i] && !sp.slot).length,\n      entities: this.bsEntityLooks().length")
    patch("loose: 'Sprites nothing uses yet' }[id],",
          "loose: 'Sprites nothing uses yet', entities: 'Every entity look and weapon: copy one to redraw it, keep the original' }[id],")
    patch("style: { flex: 1, padding: '5px 2px'", "style: { flex: '1 0 28%', padding: '5px 2px'")
    patch("h('div', { key: 'tabs', style: { display: 'flex', gap: '4px', marginBottom: '8px' } }",
          "h('div', { key: 'tabs', style: { display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '8px' } }")
    patch("tab('loose', 'LOOSE'))", "tab('loose', 'LOOSE'), tab('entities', 'ENTITIES'))")
    patch("      loose: q ? 'No loose sprites match.' : 'Every sprite is in use.'",
          "      loose: q ? 'No loose sprites match.' : 'Every sprite is in use.',\n      entities: ''")
    # The ENTITIES shelf draws its own rows instead of sprite groups.
    patch("    if (!groups.length) {", "    if (shelf === 'entities') this.bsEntityRows(q).forEach(r => body.push(r));\n    else if (!groups.length) {")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.19'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.19'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 127 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 128 bundle")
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
