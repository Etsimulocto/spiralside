"""Patch the spiralside.com BloomStudio bundle from build 242 to build 243: paint first-person floors & ceilings.

  Map > FPS - ROOM LOOK gets PAINT FLOOR & CEILING:
  * pick FLOOR or CEILING, then a swatch (ROOM LOOK = erase, the 14 floor-maker materials, MY FLOORS)
    and paint cells on the map - a lava pit in a stone hall, a grate patch, a skylight of night sky.
  * stored per room in room.rayPaint = { looks: [source...], floor: [cell -> look+1], ceil: [...] }
    (a ROOM_XKEY, so backups keep it); flowing looks flow in their cells too.
  * the Map board of a first-person room now shows the floor you will walk on (the room look, faint,
    with painted cells on top); with the CEILING layer picked it shows the ceiling instead.
  * the first-person floor pictures get their own cache (keyed by settings), so they are no longer
    rebuilt when the background generator's small cache fills up.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build243_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.20.1", "2.21.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "242", "243"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The build 241 plane-texture function, replaced whole (it is split into look / pixels / swatch helpers).
PLANE_OLD = "  bsRayPlaneTex(room, which) {\n    // Pixels for a first-person floor / ceiling LOOK (8 x 8 map tiles of floor-maker art, seamless).\n    const src = which === 'floor' ? room.rayFloorLook : room.rayCeilLook;\n    let L = null;\n    if (src === 'room') L = { cfg: this.bgRandCfg(room), move: this.bsBgMoving(room) ? room.bgMove : null };\n    else L = this.bsRayLookCfg(src);\n    if (!L) return null;\n    let url = '';\n    try { url = this.randBgURL(L.cfg, 8, 8); } catch (e) { return null; }\n    if (!url) return null;\n    const C = (this._rayPT = this._rayPT || {});\n    let rec = C[url];\n    if (!rec) {\n      if (Object.keys(C).length > 24) { this._rayPT = {}; }\n      rec = (this._rayPT[url] = { ready: false });\n      const im = new Image();\n      im.onload = () => { try { const c2 = document.createElement('canvas'); c2.width = im.width; c2.height = im.height; const g = c2.getContext('2d'); g.drawImage(im, 0, 0);\n        rec.d = g.getImageData(0, 0, im.width, im.height).data; rec.w = im.width; rec.h = im.height; rec.ready = true; } catch (e) {} };\n      im.src = url;\n    }\n    if (!rec.ready) return null;\n    const v2 = this.bsBgV2On(Object.assign({}, this.BG_RAND_DEF, L.cfg));\n    const mv = L.move || {};\n    return { d: rec.d, w: rec.w, h: rec.h, ppt: v2 ? rec.w / 8 : 16, mx: (Number(mv.x) || 0) / 32, my: (Number(mv.y) || 0) / 32 };\n  }\n"
PLANE_NEW = r"""  bsRayPlaneTex(room, which) { return this.bsRayPlaneTexSrc(which === 'floor' ? room.rayFloorLook : room.rayCeilLook, room); }
  bsRayLookOf(src, room) {
    // A LOOK source -> { cfg, move }; 'room' = that room's RANDOM background settings.
    if (src === 'room') return { cfg: this.bgRandCfg(room || {}), move: this.bsBgMoving(room || {}) ? room.bgMove : null };
    return this.bsRayLookCfg(src);
  }
  bsRayPlaneTexSrc(src, room) {
    // Pixels for a first-person floor / ceiling look (8 x 8 map tiles of floor-maker art, seamless).
    // Build 243: cached by the generator settings, so a full background cache never forces a rebuild.
    const L = this.bsRayLookOf(src, room); if (!L) return null;
    const cfg = Object.assign({}, this.BG_RAND_DEF, L.cfg), ck = JSON.stringify(cfg);
    let C = (this._rayPT = this._rayPT || {});
    let rec = C[ck];
    if (!rec) {
      if (Object.keys(C).length > 32) C = this._rayPT = {};
      rec = C[ck] = { ready: false };
      let url = ''; try { url = this.randBgURL(cfg, 8, 8); } catch (e) {}
      if (url) {
        const im = new Image();
        im.onload = () => { try { const c2 = document.createElement('canvas'); c2.width = im.width; c2.height = im.height; const g = c2.getContext('2d'); g.drawImage(im, 0, 0);
          rec.d = g.getImageData(0, 0, im.width, im.height).data; rec.w = im.width; rec.h = im.height; rec.ready = true; } catch (e) {} };
        im.src = url;
      }
    }
    if (!rec.ready) return null;
    const mv = L.move || {};
    if (!rec.out) {   // one object per picture; mw / mh = bit masks when the size is a power of two (fast wrap)
      const pw2 = (q) => (q & (q - 1)) === 0 ? q - 1 : 0;
      rec.out = { d: rec.d, w: rec.w, h: rec.h, mw: pw2(rec.w), mh: pw2(rec.h), ppt: this.bsBgV2On(cfg) ? rec.w / 8 : 16, mx: 0, my: 0 };
    }
    rec.out.mx = (Number(mv.x) || 0) / 32; rec.out.my = (Number(mv.y) || 0) / 32;
    return rec.out;
  }
  bsRayLookSwatch(src, room) {
    // Small picture of a look (2 x 2 map tiles) for swatches and the Map board.
    const L = this.bsRayLookOf(src, room); if (!L) return null;
    const cfg = Object.assign({}, this.BG_RAND_DEF, L.cfg), k = JSON.stringify(cfg);
    let C = (this._raySw = this._raySw || {});
    if (!C[k]) {
      if (Object.keys(C).length > 60) C = this._raySw = {};
      let u = ''; try { u = this.randBgURL(cfg, 2, 2); } catch (e) {}
      C[k] = { u: u, v2: this.bsBgV2On(cfg) };
    }
    return C[k].u ? C[k] : null;
  }
  bsRayPaint(i, doLog) {
    // Map brush 'rayfloor': paint one cell of the FLOOR or CEILING layer (empty source = back to the room look).
    const layer = this.state.rayPaintLayer === 'ceil' ? 'ceil' : 'floor', src = this.state.rayPaintSrc || '';
    let changed = false;
    this.setState(st => {
      const n = st.cols * st.rows, rooms = st.rooms.slice(), r = Object.assign({}, rooms[st.roomIndex] || {});
      const P = Object.assign({ looks: [] }, r.rayPaint || {}), looks = (P.looks || []).slice();
      const arr = (P[layer] && P[layer].length === n) ? P[layer].slice() : new Array(n).fill(0);
      let v = 0;
      if (src) { let k = looks.indexOf(src); if (k < 0) { looks.push(src); k = looks.length - 1; } v = k + 1; }
      if (arr[i] === v) return null;
      arr[i] = v; P.looks = looks; P[layer] = arr; r.rayPaint = P; rooms[st.roomIndex] = r; changed = true;
      return { rooms: rooms };
    });
    if (doLog) this.log((layer === 'ceil' ? 'Ceiling' : 'Floor') + ' \u2192 ' + (src ? this.bsRayLookName(src) : 'room look') + ' @ ' + this.coord(i, this.state.cols), '#ff9d5c');
    clearTimeout(this._rayPaintT); this._rayPaintT = setTimeout(() => this.saveState(), 400);
  }
  bsRayPaintClear(layer) {
    this.setState(st => { const rooms = st.rooms.slice(), r = Object.assign({}, rooms[st.roomIndex] || {});
      const P = Object.assign({}, r.rayPaint || {}); delete P[layer]; r.rayPaint = P; rooms[st.roomIndex] = r; return { rooms: rooms }; });
    setTimeout(() => this.saveState(), 0);
    this.log('Painted ' + (layer === 'ceil' ? 'ceiling' : 'floor') + ' cleared \u2014 the room look shows everywhere', '#8a8fac');
  }
  bsRayLookName(src) {
    if (!src || src === 'color') return 'flat colour';
    if (src === 'room') return 'room background';
    if (src.indexOf('mat:') === 0) { const m = src.slice(4); return m.charAt(0) + m.slice(1).toLowerCase(); }
    const f = (this.state.bgFloors || []).find(q => 'fl:' + q.id === src); return f ? f.name : 'floor';
  }
  bsRayPaintPT(room, arr) {
    // Per-cell floor pixels for a painted layer (null = nothing painted / not ready yet).
    const n = this.state.cols * this.state.rows, P = room.rayPaint;
    if (!P || !arr || arr.length !== n || !(P.looks || []).length) return null;
    const pts = P.looks.map(s => this.bsRayPlaneTexSrc(s, room));
    if (!pts.some(Boolean)) return null;
    const out = new Array(n); let any = false;
    for (let k = 0; k < n; k++) { const v = arr[k]; if (v && pts[v - 1]) { out[k] = pts[v - 1]; any = true; } }
    return any ? out : null;
  }
  bsRayPaintLayer(layers, bw, bh) {
    // Map board, first-person room: the floor (or, with the CEILING brush, the ceiling) you will see in play.
    const s = this.state, h = React.createElement, r = (s.rooms || [])[s.roomIndex] || {}, P = r.rayPaint || {};
    const cols = s.cols, n = cols * s.rows, T = s.mapTiles || [];
    const active = s.brushKind === 'rayfloor', layer = active && s.rayPaintLayer === 'ceil' ? 'ceil' : 'floor';
    const baseSrc = layer === 'ceil' ? r.rayCeilLook : r.rayFloorLook;
    const base = (baseSrc && baseSrc !== 'color') ? this.bsRayLookSwatch(baseSrc, r) : null;
    const arr = (P[layer] && P[layer].length === n) ? P[layer] : null, looks = P.looks || [];
    const sws = looks.map(q => this.bsRayLookSwatch(q, r));
    for (let i = 0; i < n; i++) {
      const v = T[i]; if (v === 2 || v === 3) continue;              // walls hide the floor
      const sw = (arr && arr[i] && sws[arr[i] - 1]) || base; if (!sw) continue;
      const cx = i % cols, cy = (i / cols) | 0, painted = !!(arr && arr[i]);
      layers.push(h('div', { key: 'rp' + i, style: { position: 'absolute', left: (cx * 32) + 'px', top: (cy * 32) + 'px', width: '32px', height: '32px',
        backgroundImage: 'url(' + sw.u + ')', backgroundSize: sw.v2 ? '64px 64px' : 'cover', backgroundPosition: sw.v2 ? (-(cx % 2) * 32) + 'px ' + (-(cy % 2) * 32) + 'px' : 'center',
        imageRendering: 'pixelated', opacity: painted ? (active ? 0.95 : 0.7) : (active ? 0.5 : 0.3), pointerEvents: 'none', zIndex: 0 } }));
    }
  }
  bsRayPaintUI() {
    // PAINT FLOOR & CEILING swatches (inside FPS - ROOM LOOK).
    const h = React.createElement, s = this.state, r = (s.rooms || [])[s.roomIndex] || {}, A = '#ff9d5c';
    const layer = s.rayPaintLayer === 'ceil' ? 'ceil' : 'floor', on = s.brushKind === 'rayfloor';
    const pick = (src) => { this.setState({ brushKind: 'rayfloor', rayPaintSrc: src, rayPaintLayer: layer });
      this.log('Brush \u2192 paint ' + (layer === 'ceil' ? 'CEILING' : 'FLOOR') + ' \u00b7 ' + (src ? this.bsRayLookName(src) : 'room look (erase)') + ' \u2014 click or drag on the map', A); };
    const srcs = [''].concat((this.BG_MATERIALS || []).map(m => 'mat:' + m[0]), (s.bgFloors || []).map(f => 'fl:' + f.id));
    const chip = (t, k) => h('button', { type: 'button', onClick: () => this.setState({ rayPaintLayer: k, brushKind: 'rayfloor', rayPaintSrc: s.rayPaintSrc || '' }),
      style: { flex: 1, padding: '5px 4px', border: '1px solid ' + (layer === k ? A : '#2b3150'), borderRadius: '3px', background: layer === k ? 'rgba(255,157,92,0.14)' : '#20243b', color: layer === k ? A : '#7a7f9c', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, t);
    return h('div', { 'data-ray-paint': '1', 'data-secskip': '1', style: { marginTop: '10px' } },
      h('div', { 'data-secskip': '1', title: 'Paint different floors and ceilings onto single cells: a lava pit in a stone hall, a patch of grate, a skylight. ROOM LOOK erases back to the room\u2019s look.', style: { fontSize: '8px', letterSpacing: '2px', color: A, marginBottom: '6px', cursor: 'help' } }, 'PAINT FLOOR & CEILING' + (on ? ' \u00b7 BRUSH ON' : '')),
      h('div', { 'data-secskip': '1', style: { display: 'flex', gap: '4px', marginBottom: '6px' } }, chip('FLOOR', 'floor'), chip('CEILING', 'ceil')),
      h('div', { 'data-secskip': '1', style: { display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: '4px' } }, srcs.map(q => {
        const sw = q ? this.bsRayLookSwatch(q, r) : null, sel = on && (s.rayPaintSrc || '') === q;
        return h('button', { key: q || 'erase', type: 'button', title: q ? this.bsRayLookName(q) : 'Room look (erase painted cells)', onClick: () => pick(q),
          style: { height: '30px', padding: 0, borderRadius: '3px', cursor: 'pointer', border: '2px solid ' + (sel ? A : '#2b3150'), boxShadow: sel ? '0 0 8px rgba(255,157,92,0.6)' : 'none',
            background: sw ? 'url(' + sw.u + ') center / ' + (sw.v2 ? '32px 32px' : 'cover') : '#20243b', imageRendering: 'pixelated', color: '#cfd2e6', fontSize: '7px', fontFamily: 'inherit', overflow: 'hidden' } },
          q ? h('span', { style: { background: 'rgba(8,10,20,0.7)', padding: '1px 2px' } }, this.bsRayLookName(q).slice(0, 7)) : '\u2715 ROOM');
      })),
      h('button', { type: 'button', onClick: () => this.bsRayPaintClear(layer), style: { width: '100%', marginTop: '6px', padding: '5px', border: '1px solid #f8d66d', borderRadius: '3px', background: 'rgba(248,214,109,0.08)', color: '#f8d66d', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } },
        '\u21ba CLEAR PAINTED ' + (layer === 'ceil' ? 'CEILING' : 'FLOOR')));
  }
"""

SELF_TEST = r"""      // Build 243: painted first-person floors - swatches, names, per-cell lookups.
      {
        const room = { rayPaint: { looks: ['mat:LAVA'], floor: null } };
        const r = [!!this.bsRayLookSwatch('mat:LAVA', {}) && this.bsRayLookSwatch('mat:LAVA', {}).u.indexOf('data:image') === 0,
          this.bsRayLookSwatch('color', {}) === null, this.bsRayLookName('mat:STONE TILES') === 'Stone tiles', this.bsRayLookName('') === 'flat colour',
          this.bsRayPaintPT(room, [1, 0]) === null, this.constructor.ROOM_XKEYS.indexOf('rayPaint') >= 0, typeof this.bsRayPaintUI() === 'object'];
        ok('first-person floor & ceiling painting', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.21.0', color: '#ff9d5c', rows: [
          ['Paint floors & ceilings', 'First-person rooms: Map \u203a FPS \u00b7 ROOM LOOK \u203a PAINT FLOOR & CEILING. Pick FLOOR or CEILING and a material or one of MY FLOORS, then paint cells \u2014 lava pits, grates, skylights. ROOM LOOK erases.'],
          ['See the floor while you build', 'The Map board of a first-person room shows the floor you will walk on (or the ceiling, with the CEILING brush).']
        ] },
"""

PATCHES = [
    (PLANE_OLD, PLANE_NEW),
    # renderer: painted cells first, the room's look under them
    ("    const fT = this.bsRayPlaneTex(_room, 'floor'), cT = this.bsRayPlaneTex(_room, 'ceil');\n    if (hasFloorTex || hasCeilTex || fT || cT) {\n",
     "    const fT = this.bsRayPlaneTex(_room, 'floor'), cT = this.bsRayPlaneTex(_room, 'ceil');\n"
     "    const _RP = _room.rayPaint || {}, fP = this.bsRayPaintPT(_room, _RP.floor), cP = this.bsRayPaintPT(_room, _RP.ceil);   // build 243: painted cells\n"
     "    if (hasFloorTex || hasCeilTex || fT || cT || fP || cP) {\n"),
    ("        const pt = isFloor ? fT : cT;\n        if (!map && !pt) continue;\n",
     "        const pt = isFloor ? fT : cT, ptA = isFloor ? fP : cP;\n        if (!map && !pt && !ptA) continue;\n"),
    ("        const ou = pt ? tsec * pt.mx : 0, ov = pt ? tsec * pt.my : 0;   // flowing water / lava\n", ""),
    ("          if (!a) {\n            if (!pt) continue;\n            let u = ((fx + ou) * pt.ppt) | 0, v = ((fy + ov) * pt.ppt) | 0;\n            u %= pt.w; if (u < 0) u += pt.w; v %= pt.h; if (v < 0) v += pt.h;\n            const pi = (v * pt.w + u) * 4; r0 = pt.d[pi]; g0 = pt.d[pi + 1]; b0 = pt.d[pi + 2]; a = 255;\n          }\n",
     "          if (!a) {\n            const pq = (ptA && ptA[ci]) || pt;   // build 243: the painted cell, else the room's look\n            if (!pq) continue;\n"
     "            let u = ((fx + tsec * pq.mx) * pq.ppt) | 0, v = ((fy + tsec * pq.my) * pq.ppt) | 0;   // flowing water / lava\n"
     "            if (pq.mw) u &= pq.mw; else { u %= pq.w; if (u < 0) u += pq.w; }\n            if (pq.mh) v &= pq.mh; else { v %= pq.h; if (v < 0) v += pq.h; }\n"
     "            const pi = (v * pq.w + u) * 4; r0 = pq.d[pi]; g0 = pq.d[pi + 1]; b0 = pq.d[pi + 2]; a = 255;\n          }\n"),
    # map brush
    ("    if (kind === 'fog') { this.paintFog(i, doLog); return; }\n",
     "    if (kind === 'fog') { this.paintFog(i, doLog); return; }\n    if (kind === 'rayfloor') { this.bsRayPaint(i, doLog); return; }   // build 243\n"),
    # map board shows the floor / ceiling of a first-person room
    ("    this.bsRoomFxLayers(layers, bw, bh, running);\n",
     "    if (!running && this.roomModeAt(this.state.roomIndex) === 'raycast') this.bsRayPaintLayer(layers, bw, bh);   // build 243\n    this.bsRoomFxLayers(layers, bw, bh, running);\n"),
    ("static ROOM_XKEYS = ['rayCeil','rayFloor','rayFloorLook','rayCeilLook','rayFog','rayFogCol',",
     "static ROOM_XKEYS = ['rayCeil','rayFloor','rayFloorLook','rayCeilLook','rayFog','rayFogCol','rayPaint',"),
    # inspector
    ("      row([lab('CEILING LOOK', 'What the ceiling is made of.'), sel('rayCeilLook', 'Ceiling look')]),\n",
     "      row([lab('CEILING LOOK', 'What the ceiling is made of.'), sel('rayCeilLook', 'Ceiling look')]),\n      this.bsRayPaintUI(),   // build 243\n"),
    # manual
    ("          ['Room look', 'FPS \\u00b7 ROOM LOOK:",
     "          ['Paint floor & ceiling', 'FPS \\u00b7 ROOM LOOK \\u203a PAINT FLOOR & CEILING: pick FLOOR or CEILING and a swatch, then click or drag on the map. ROOM LOOK erases a cell; CLEAR PAINTED wipes the layer. The Map board shows the floor (or ceiling) you will see.'],\n"
     "          ['Room look', 'FPS \\u00b7 ROOM LOOK:"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 243 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.20.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.20.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 242 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 243 bundle")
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
