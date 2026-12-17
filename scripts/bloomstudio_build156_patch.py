"""Patch the spiralside.com BloomStudio bundle from build 155 to build 156: moving room backgrounds
and a room OVERLAY layer (clouds, tree canopy, fog, a full painted room outline ...).

  Map tool > room panel, under BACKGROUND:
  * BACKGROUND MOTION - scroll the room background: X and Y speed (pixels per second, either
    direction), STRETCH (one image over the room) or TILE (repeat it at its own size x SCALE).
    Rolling lava, drifting stars, flowing water.
  * OVERLAY - a second image drawn OVER everything (tiles, things, the player), under Blackout:
      IMAGE... (keeps transparency - PNG / WebP up to 1024 px) or a project SPRITE (great tiled)
      X / Y speed, STRETCH / TILE + SCALE, OPACITY, BLEND (normal / screen / multiply / overlay /
      soft light), HIDE IN EDITOR so you can still paint under it, REMOVE.
  * Both loop seamlessly, run in the editor and in play (they pause with the game), and are saved
    per room. A tiling image loops perfectly; a stretched one loops at the room's edges.
  * Image imports report the project size, with a warning as it nears the browser's ~5 MB
    storage (keep a BACKUP .bloom.json).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build156_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.47", "2.10.48"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "155", "156"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Helpers: moving layers, overlay import, the room panel UI. Inserted before roomBgURL.
HELPERS = r"""  // ---- Moving background + room OVERLAY (build 156) ----
  BS_FX_BLENDS = [['normal', 'NORMAL'], ['screen', 'SCREEN'], ['multiply', 'MULTIPLY'], ['overlay', 'OVERLAY'], ['soft-light', 'SOFT']];
  bsRoomNow() { return (this.state.rooms || [])[this.state.roomIndex] || {}; }
  bsRoomFxSet(key, patch) {
    // Merge (or with null, remove) one room's bgMove / overlay settings, then save.
    this.setState(s => {
      const rooms = s.rooms.slice(), r = Object.assign({}, rooms[s.roomIndex]);
      if (patch == null) delete r[key]; else r[key] = Object.assign({}, r[key] || {}, patch);
      rooms[s.roomIndex] = r; return { rooms: rooms };
    });
    clearTimeout(this._fxSaveT); this._fxSaveT = setTimeout(() => this.saveState(), 300);
  }
  bsBgMoving(r) { const m = r && r.bgMove; return !!(m && (Number(m.x) || Number(m.y) || m.mode === 'tile')); }
  bsOverlayURL(r) {
    const o = r && r.overlay; if (!o) return null;
    if (o.src === 'sprite') return (o.sprite != null && this.spriteHasArt(o.sprite)) ? this.spriteDataURL(o.sprite) : null;
    return o.img || null;
  }
  bsImgSize(url) {
    // Natural size of an image (cached); null until it has loaded (then redraw).
    this._bsImgSz = this._bsImgSz || {};
    const c = this._bsImgSz[url];
    if (c) return c.w ? c : null;
    this._bsImgSz[url] = {};
    const im = new Image();
    im.onload = () => { this._bsImgSz[url] = { w: im.naturalWidth, h: im.naturalHeight }; this.forceUpdate(); };
    im.src = url;
    return null;
  }
  bsMoveLayer(key, url, cfg, bw, bh, z, extra) {
    // One image layer that can scroll forever: the outer box slides on X, the inner on Y, each by
    // exactly one image, so the loop is seamless. Speeds are pixels per second (room pixels).
    if (!url) return null;
    const h = React.createElement, c = cfg || {};
    let tw = bw, th = bh;
    if (c.mode === 'tile') {
      const sz = this.bsImgSize(url); if (!sz) return null;
      const sc = Math.max(0.25, Math.min(8, Number(c.scale) || 1));
      tw = Math.max(4, Math.round(sz.w * sc)); th = Math.max(4, Math.round(sz.h * sc));
    }
    const sx = Math.max(-400, Math.min(400, Number(c.x) || 0)), sy = Math.max(-400, Math.min(400, Number(c.y) || 0));
    const run = (this.state.running && this.state.paused) ? 'paused' : 'running';
    const outer = { position: 'absolute', left: 0, top: 0, width: (bw + (sx ? tw : 0)) + 'px', height: (bh + (sy ? th : 0)) + 'px', willChange: sx ? 'transform' : 'auto' };
    if (sx) Object.assign(outer, { animation: 'bsMvX ' + (tw / Math.abs(sx)).toFixed(3) + 's linear infinite', animationPlayState: run, '--m0': (sx > 0 ? -tw : 0) + 'px', '--m1': (sx > 0 ? 0 : -tw) + 'px' });
    const inner = { width: '100%', height: '100%', backgroundImage: 'url(' + url + ')', backgroundSize: tw + 'px ' + th + 'px', backgroundRepeat: 'repeat', imageRendering: 'pixelated', willChange: sy ? 'transform' : 'auto' };
    if (sy) Object.assign(inner, { animation: 'bsMvY ' + (th / Math.abs(sy)).toFixed(3) + 's linear infinite', animationPlayState: run, '--n0': (sy > 0 ? -th : 0) + 'px', '--n1': (sy > 0 ? 0 : -th) + 'px' });
    if (sy) inner.height = 'calc(100% + 0px)';
    return h('div', { key: 'fx-' + key, 'data-fx': key, style: Object.assign({ position: 'absolute', left: 0, top: 0, width: bw + 'px', height: bh + 'px', overflow: 'hidden', pointerEvents: 'none', zIndex: z }, extra || {}) },
      h('style', null, '@keyframes bsMvX{from{transform:translateX(var(--m0))}to{transform:translateX(var(--m1))}}@keyframes bsMvY{from{transform:translateY(var(--n0))}to{transform:translateY(var(--n1))}}'),
      h('div', { style: outer }, h('div', { style: inner })));
  }
  bsRoomFxLayers(layers, bw, bh, running) {
    // Background motion goes under the tiles; the overlay goes over everything but Blackout.
    const r = this.bsRoomNow();
    if (this.bsBgMoving(r)) { const L = this.bsMoveLayer('bg', this.roomBgURL(r), r.bgMove, bw, bh, -1); if (L) layers.unshift(L); }
    const o = r.overlay, ou = this.bsOverlayURL(r);
    if (ou && !(!running && o.hideEd)) {
      const L2 = this.bsMoveLayer('ov', ou, o, bw, bh, 25, { opacity: Math.max(0, Math.min(1, o.opacity == null ? 1 : Number(o.opacity))), mixBlendMode: o.blend || 'normal' });
      if (L2) layers.push(L2);
    }
  }
  bsProjectMB() { try { return JSON.stringify(this.projectData()).length / 1048576; } catch (e) { return 0; } }
  bsSizeNote(what) {
    // After adding an image: how big the project is now, against the browser's ~5 MB.
    setTimeout(() => {
      const mb = this.bsProjectMB();
      this.log(what + ' \u00b7 project is now ' + mb.toFixed(1) + ' MB' + (mb > 3.5 ? ' \u26a0 the browser keeps about 5 MB \u2014 keep a BACKUP .bloom.json (Export)' : ''), mb > 3.5 ? '#ff9d5c' : '#8a8fac');
    }, 400);
  }
  pickOverlayImage() {
    // Overlay upload: keeps transparency (PNG, else WebP), up to 1024 px on the long side.
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*';
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => {
        const img = new Image();
        img.onload = () => {
          const sc = Math.min(1, 1024 / Math.max(img.width, img.height));
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));
          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
          let url = cv.toDataURL('image/png');
          if (url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }
          this.bsRoomFxSet('overlay', { src: 'upload', img: url, opacity: (this.bsRoomNow().overlay || {}).opacity == null ? 1 : this.bsRoomNow().overlay.opacity });
          this.bsSizeNote('Overlay \u2192 imported image (' + cv.width + '\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');
        };
        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');
        img.src = rd.result;
      };
      rd.readAsDataURL(f);
    };
    inp.click();
  }
  bsRoomFxUI() {
    // Map > room panel: BACKGROUND MOTION and OVERLAY controls.
    const h = React.createElement, r = this.bsRoomNow(), m = r.bgMove || {}, o = r.overlay || {}, hasOv = !!this.bsOverlayURL(r);
    const lab = (t) => h('span', { style: { flex: '0 0 46px', fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c' } }, t);
    const btn = (label, on, fn, tip, col) => h('button', { key: label + (tip || ''), title: tip || '', onClick: fn, style: { flex: 1, padding: '5px 4px', border: '1px solid ' + (on ? (col || '#d85cff') : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.14)' : '#20243b', color: on ? '#f7f3ff' : '#b6b0ca', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const slider = (key, label, val, min, max, step, fmt, set) => h('div', { key: key, style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '5px' } }, lab(label),
      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: e => set(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
      h('span', { style: { flex: '0 0 46px', fontSize: '9px', color: '#e7e2f5', textAlign: 'right' } }, fmt(val)));
    const spd = v => v === 0 ? 'still' : (v > 0 ? '+' : '') + v + '/s';
    const box = (title, col, tip, kids) => h('div', { style: { margin: '8px 0', padding: '9px', border: '1px solid #2b3150', borderRadius: '4px', background: '#181c30' } },
      h('div', { title: tip, style: { fontSize: '10px', letterSpacing: '1px', color: col, marginBottom: '7px', cursor: 'help' } }, title), kids);
    const moveRows = (cfg, set) => [
      slider('x', 'X SPEED', Number(cfg.x) || 0, -200, 200, 2, spd, v => set({ x: v })),
      slider('y', 'Y SPEED', Number(cfg.y) || 0, -200, 200, 2, spd, v => set({ y: v })),
      h('div', { key: 'mode', style: { display: 'flex', gap: '4px', marginBottom: '5px' } },
        btn('STRETCH', cfg.mode !== 'tile', () => set({ mode: 'stretch' }), 'One image over the whole room'),
        btn('TILE', cfg.mode === 'tile', () => set({ mode: 'tile' }), 'Repeat the image at its own size \u00d7 SCALE')),
      cfg.mode === 'tile' ? slider('sc', 'SCALE', Number(cfg.scale) || 1, 0.25, 8, 0.25, v => v + '\u00d7', v => set({ scale: v })) : null];
    const bgSet = p => this.bsRoomFxSet('bgMove', p);
    const bgBox = this.roomBgURL(r) ? box('BACKGROUND MOTION', '#ff75bd', 'Scroll the room background \u2014 lava, stars, water. Speeds are pixels per second; minus goes left / up.', [
      ...moveRows(m, bgSet),
      this.bsBgMoving(r) ? h('div', { key: 'stop', style: { display: 'flex' } }, btn('\u25a0 STOP / RESET', false, () => this.bsRoomFxSet('bgMove', null), 'Back to a still background')) : null]) : null;
    const ovSet = p => this.bsRoomFxSet('overlay', p);
    const sprites = (this.state.sprites || []).map((sp, i) => [i, sp && sp.name ? sp.name : 'sprite ' + (i + 1)]);
    const ovBox = box('OVERLAY', '#78a9ff', 'An image drawn OVER the room \u2014 clouds, tree tops, fog, rain, a painted room outline. Transparent parts show the room through.', [
      h('div', { key: 'src', style: { display: 'flex', gap: '4px', marginBottom: '6px' } },
        btn('IMAGE\u2026', o.src !== 'sprite' && !!o.img, () => this.pickOverlayImage(), 'Import an image (PNG with transparency is best)', '#78a9ff'),
        h('select', { value: o.src === 'sprite' && o.sprite != null ? String(o.sprite) : '', onKeyDown: e => e.stopPropagation(),
          onChange: e => { if (e.target.value === '') return; ovSet({ src: 'sprite', sprite: Number(e.target.value), mode: o.mode || 'tile', scale: o.scale || 2 }); },
          title: 'Use a project sprite (tiled pixel clouds, rain, leaves\u2026)', style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid ' + (o.src === 'sprite' ? '#78a9ff' : '#2b3150'), borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
          [h('option', { key: 'n', value: '' }, 'SPRITE\u2026')].concat(sprites.map(s => h('option', { key: s[0], value: String(s[0]) }, s[1]))))),
      hasOv ? [
        ...moveRows(o, ovSet),
        slider('op', 'OPACITY', o.opacity == null ? 1 : Number(o.opacity), 0, 1, 0.05, v => Math.round(v * 100) + '%', v => ovSet({ opacity: v })),
        h('div', { key: 'blend', style: { display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '3px', marginBottom: '5px' } }, this.BS_FX_BLENDS.map(b => btn(b[1], (o.blend || 'normal') === b[0], () => ovSet({ blend: b[0] }), 'How the overlay mixes with the room', '#78a9ff'))),
        h('div', { key: 'ed', style: { display: 'flex', gap: '4px' } },
          btn(o.hideEd ? '\u25cc HIDDEN IN EDITOR' : '\u25c9 SHOWN IN EDITOR', !!o.hideEd, () => ovSet({ hideEd: !o.hideEd }), 'Hide it while you paint (it always shows in play)', '#f8d66d'),
          btn('\u2715 REMOVE', false, () => { if (window.confirm('Remove this room\u2019s overlay?')) this.bsRoomFxSet('overlay', null); }, 'Take the overlay off this room', '#ff6f91'))
      ] : h('div', { key: 'none', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.6 } }, 'No overlay yet \u2014 import an image or pick a sprite.')]);
    return h('div', { 'data-nozoom': '0' }, bgBox, ovBox);
  }
  roomBgURL(r) {"""

# Self-test check (window.bloomHudTest()).
SELF_TEST = r"""      // Moving background + overlay (2.10.48): seamless loop lengths, directions, still = no animation.
      {
        const url = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';
        const L = this.bsMoveLayer('t', url, { x: 40, y: -20 }, 320, 200, 25);
        const outer = L.props.children[1], inner = outer.props.children;
        const still = this.bsMoveLayer('t2', url, {}, 320, 200, -1).props.children[1];
        ok('room fx: X loops one room width at 40px/s rightward, Y one height upward, a still layer has no animation',
          /^bsMvX 8\.000s/.test(outer.props.style.animation) && outer.props.style['--m0'] === '-320px' && outer.props.style['--m1'] === '0px'
          && /^bsMvY 10\.000s/.test(inner.props.style.animation) && inner.props.style['--n0'] === '0px' && inner.props.style['--n1'] === '-200px'
          && !still.props.style.animation && !this.bsBgMoving({ bgMove: { x: 0, y: 0 } }) && this.bsBgMoving({ bgMove: { y: 5 } }),
          [outer.props.style.animation, inner.props.style.animation]);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.48', color: '#ff75bd', rows: [
          ['Moving backgrounds', 'Map \u203a room panel \u203a BACKGROUND MOTION: scroll the background on X and Y (either way), STRETCH or TILE + SCALE. Rolling lava, drifting stars, flowing water \u2014 seamless loops.'],
          ['Room OVERLAY', 'An image over everything: clouds, tree tops, fog, rain, a painted room outline. Import a PNG (keeps transparency) or use a sprite; it moves like the background, with OPACITY, BLEND and HIDE IN EDITOR.'],
          ['Project size', 'Importing an image tells you how big the project is; past 3.5 MB it reminds you the browser keeps about 5 MB \u2014 keep a BACKUP.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    ("  roomBgURL(r) {", HELPERS),
    # The board background stays static only when the room isn't moving it.
    ("    const bgSt = hasBg ? { backgroundImage: 'url(' + bgURL + ')', backgroundSize: '100% 100%', imageRendering: 'pixelated' } : {};",
     "    const bgSt = (hasBg && !this.bsBgMoving((this.state.rooms || [])[this.state.roomIndex])) ? { backgroundImage: 'url(' + bgURL + ')', backgroundSize: '100% 100%', imageRendering: 'pixelated' } : {};"),
    # Layers: moving background under, overlay over (editor and play, both board branches).
    ("    const roomCam = this._driving ? 'close' : (((this.state.rooms || [])[this.state.roomIndex] || {}).camera || 'full');",
     "    this.bsRoomFxLayers(layers, bw, bh, running);\n"
     "    const roomCam = this._driving ? 'close' : (((this.state.rooms || [])[this.state.roomIndex] || {}).camera || 'full');"),
    # Background import reports project size.
    ("          this.log('Background \u2192 imported image (' + cv.width + '\u00d7' + cv.height + ')', '#d85cff');",
     "          this.log('Background \u2192 imported image (' + cv.width + '\u00d7' + cv.height + ')', '#d85cff');\n          this.bsSizeNote('Background image added');"),
    # The panel UI + its template slot.
    ("      onBgImagePick: () => this.pickBgImage(),",
     "      onBgImagePick: () => this.pickBgImage(),\n      bsRoomFxUI: this.state.activeTool === 'Map' ? this.bsMenuSafe('room fx', () => this.bsRoomFxUI()) : null,"),
    ("              </sc-if>\n            </sc-if>\n            <div title=\"Presets or custom width",
     "              </sc-if>\n              {{ bsRoomFxUI }}\n            </sc-if>\n            <div title=\"Presets or custom width"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 156 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.47'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.47'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 155 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 156 bundle")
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
