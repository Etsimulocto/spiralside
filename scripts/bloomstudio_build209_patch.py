"""Patch the spiralside.com BloomStudio bundle from build 208 to build 209: shared IMAGE LIBRARY.

  Before: every IMAGE... pick stored the whole picture again inside that room, so one cloud overlay
  used in seven rooms was saved seven times (~1 MB of copies in every save).

  * New project IMAGE LIBRARY (imageLib): each picture is stored ONCE; image layers, overlays and
    image backgrounds point at it by id.
  * IMAGE LAYER and OVERLAY get an IMAGE picker: any picture already in the library, or
    + IMPORT NEW... (an import of a picture you already have reuses it, no copy).
  * Existing projects are tidied automatically on load: identical pictures merge into one library
    entry (the console says how much was saved).
  * Assets > IMAGES now lists the library: size, how many rooms use each picture, RENAME and
    DELETE for unused ones.
  * Bug fix: BACKUP .bloom.json now keeps each room's RANDOM background settings, background
    motion, effects, image layer and overlay (they were dropped), plus the image library.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build209_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.0", "2.11.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "208", "209"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- IMAGE LIBRARY: each picture stored once, layers point at it (build 209) ----
  bsLibUrl(id) {
    // Picture for a library id (null when missing).
    if (!id) return null;
    const lib = this.state.imageLib || [];
    if (this._libRef !== lib) { this._libRef = lib; this._libMap = {}; lib.forEach(x => { if (x && x.id) this._libMap[x.id] = x.url; }); }
    return this._libMap[id] || null;
  }
  bsLibUses(lib, rooms) {
    // How many room slots use each library id.
    const n = {};
    (rooms || []).forEach(r => {
      if (!r) return;
      if (r.bg === 'image' && r.bgLib) n[r.bgLib] = (n[r.bgLib] || 0) + 1;
      if (r.bgLayer && r.bgLayer.src === 'lib' && r.bgLayer.lib) n[r.bgLayer.lib] = (n[r.bgLayer.lib] || 0) + 1;
      if (r.overlay && r.overlay.src === 'lib' && r.overlay.lib) n[r.overlay.lib] = (n[r.overlay.lib] || 0) + 1;
    });
    return n;
  }
  bsLibNewId() { return 'img_' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6); }
  bsImgLibTidy(silent) {
    // Move every picture stored inside a room into the library, merging identical ones.
    let moved = 0, merged = 0, savedB = 0;
    this.setState(s => {
      const lib = (s.imageLib || []).slice(), byUrl = new Map();
      lib.forEach(x => { if (x && x.url) byUrl.set(x.url, x.id); });
      const put = (url, name) => {
        if (byUrl.has(url)) { merged++; savedB += url.length; return byUrl.get(url); }
        const id = this.bsLibNewId(); lib.push({ id: id, name: name, url: url }); byUrl.set(url, id); moved++; return id;
      };
      let changed = false;
      const rooms = (s.rooms || []).map((r, i) => {
        if (!r) return r;
        const nm = r.name || ('room ' + (i + 1));
        let o = r;
        if (r.bg === 'image' && typeof r.bgImage === 'string' && r.bgImage.indexOf('data:image') === 0) { o = Object.assign({}, o, { bgLib: put(r.bgImage, nm + ' background'), bgImage: null }); changed = true; }
        if (r.bgLayer && r.bgLayer.src !== 'sprite' && typeof r.bgLayer.img === 'string' && r.bgLayer.img.indexOf('data:image') === 0) { o = Object.assign({}, o, { bgLayer: Object.assign({}, r.bgLayer, { src: 'lib', lib: put(r.bgLayer.img, nm + ' layer'), img: null }) }); changed = true; }
        if (r.overlay && r.overlay.src !== 'sprite' && typeof r.overlay.img === 'string' && r.overlay.img.indexOf('data:image') === 0) { o = Object.assign({}, o, { overlay: Object.assign({}, r.overlay, { src: 'lib', lib: put(r.overlay.img, nm + ' overlay'), img: null }) }); changed = true; }
        return o;
      });
      return changed ? { rooms: rooms, imageLib: lib } : null;
    }, () => {
      if (moved || merged) {
        this.saveState();
        if (merged) this.log('Image library: ' + merged + ' duplicate picture' + (merged > 1 ? 's' : '') + ' merged \u2014 every save is ~' + Math.round(savedB * 0.75 / 1024) + ' KB lighter', '#59e391');
        else if (!silent) this.log('Image library: ' + moved + ' picture' + (moved > 1 ? 's' : '') + ' moved into the library', '#59e391');
      }
    });
  }
  bsImgImport(max, done) {
    // Pick a file, shrink it to max px, add it to the library (reusing an identical picture), done(id).
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*';
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => {
        const img = new Image();
        img.onload = () => {
          const sc = Math.min(1, max / Math.max(img.width, img.height));
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));
          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);
          let url = cv.toDataURL('image/png');
          if (url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }
          const lib = this.state.imageLib || [], hit = lib.find(x => x && x.url === url);
          const name = String(f.name || 'image').replace(/\.[a-z0-9]+$/i, '').slice(0, 32) || 'image';
          if (hit) { this.log('Image library: \u201c' + hit.name + '\u201d is already in your project \u2014 reused, no copy', '#59e391'); done(hit.id); return; }
          const id = this.bsLibNewId();
          this.setState(s => ({ imageLib: (s.imageLib || []).concat([{ id: id, name: name, url: url }]) }));
          this.log('Image library \u2190 \u201c' + name + '\u201d (' + cv.width + '\u00d7' + cv.height + ', ' + Math.round(url.length * 0.75 / 1024) + ' KB)', '#59e391');
          done(id);
        };
        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');
        img.src = rd.result;
      };
      rd.readAsDataURL(f);
    };
    inp.click();
  }
  bsLibRename(id) {
    const x = (this.state.imageLib || []).find(e => e.id === id); if (!x) return;
    const nm = window.prompt('Name this picture', x.name || ''); if (nm == null) return;
    this.setState(s => ({ imageLib: (s.imageLib || []).map(e => e.id === id ? Object.assign({}, e, { name: String(nm).slice(0, 40) || e.name }) : e) }));
    setTimeout(() => this.saveState(), 0);
  }
  bsLibDelete(id) {
    // Only pictures no room uses can be deleted.
    const uses = this.bsLibUses(this.state.imageLib, this.syncCurrentRoom ? this.syncCurrentRoom() : this.state.rooms)[id] || 0;
    if (uses) { this.log('That picture is still used in ' + uses + ' place' + (uses > 1 ? 's' : '') + ' \u2014 take it off those layers first.', '#ff9d5c'); return; }
    if (!window.confirm('Delete this picture from the project?')) return;
    this.setState(s => ({ imageLib: (s.imageLib || []).filter(e => e.id !== id), assetSel: null }));
    setTimeout(() => this.saveState(), 0);
    this.log('Picture deleted from the image library', '#ff6f91');
  }
  pickBgLayerImage() {
    // IMAGE...: import (or reuse) a picture and put it on this room's IMAGE LAYER.
    this.bsImgImport(1024, id => { const old = this.bsRoomNow().bgLayer || {}; this.bsRoomFxSet('bgLayer', { src: 'lib', lib: id, img: null, opacity: old.opacity == null ? 1 : old.opacity }); });
  }
  pickOverlayImage() {
    // Overlay IMAGE...: import (or reuse) a picture for this room's OVERLAY.
    this.bsImgImport(1024, id => { const old = this.bsRoomNow().overlay || {}; this.bsRoomFxSet('overlay', { src: 'lib', lib: id, img: null, opacity: old.opacity == null ? 1 : old.opacity }); });
  }
"""

NEW_IMGS = r"""    const imgs = [], uses = this.bsLibUses(s.imageLib, s.rooms);
    (s.imageLib || []).forEach(x => { if (!x || !x.url) return; const k = kb(x.url), u = uses[x.id] || 0;
      imgs.push({ id: 'lib' + x.id, name: x.name || 'image', url: x.url, kb: k, sub: k + ' KB \u00b7 used ' + u + '\u00d7', badge: u ? (k >= 300 ? 'BIG' : '') : 'UNUSED', png: x.url,
        rename: () => this.bsLibRename(x.id), del: u ? null : () => this.bsLibDelete(x.id), open: () => { go({ activeTool: 'Map' }); } }); });
    (s.rooms || []).forEach((r, i) => {
      // Pictures not yet moved into the library (tidied on the next load).
      const nm = r.name || ('room ' + (i + 1)), at = () => { go({ activeTool: 'Map' }); this.switchRoom(i); };
      if (r.bgImage && r.bg === 'image') imgs.push({ id: 'ib' + i, name: nm + ' \u00b7 background', url: r.bgImage, kb: kb(r.bgImage), sub: kb(r.bgImage) + ' KB \u00b7 own copy', open: at });
      if (r.bgLayer && r.bgLayer.img && r.bgLayer.src !== 'sprite' && r.bgLayer.src !== 'lib') imgs.push({ id: 'il' + i, name: nm + ' \u00b7 image layer', url: r.bgLayer.img, kb: kb(r.bgLayer.img), sub: kb(r.bgLayer.img) + ' KB \u00b7 own copy', open: at });
      if (r.overlay && r.overlay.img && r.overlay.src !== 'sprite' && r.overlay.src !== 'lib') imgs.push({ id: 'io' + i, name: nm + ' \u00b7 overlay', url: r.overlay.img, kb: kb(r.overlay.img), sub: kb(r.overlay.img) + ' KB \u00b7 own copy', open: at });
    });
    imgs.sort((a, b) => b.kb - a.kb);
    sec('images', 'IMAGES \u00b7 library, biggest first', '#ff75bd', imgs, true);"""

SELF_TEST = r"""      // Build 209: identical room pictures merge into ONE library entry; layers resolve through it.
      {
        const keep = { rooms: this.state.rooms, lib: this.state.imageLib };
        let r = [];
        try {
          const px = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
          this.state.imageLib = [];
          this.state.rooms = [{ name: 'A', overlay: { src: 'upload', img: px } }, { name: 'B', overlay: { src: 'upload', img: px } }, { name: 'C', bg: 'image', bgImage: px, bgLayer: { img: px } }];
          // run the tidy synchronously against this.state
          const real = this.setState; let next = null;
          this.setState = (fn, cb) => { next = typeof fn === 'function' ? fn(this.state) : fn; };
          this.bsImgLibTidy(true);
          this.setState = real;
          const lib = (next && next.imageLib) || [], rm = (next && next.rooms) || [];
          this.state.imageLib = lib;
          r = [lib.length === 1, rm.every(x => !x.overlay || (x.overlay.src === 'lib' && !x.overlay.img)), rm[2].bgLib === lib[0].id && rm[2].bgImage == null,
            this.bsLibUrl(lib[0].id) === px, this.roomBgURL(rm[2]) === px, Component.ROOM_XKEYS.indexOf('overlay') >= 0 && Component.ROOM_XKEYS.indexOf('bgRand') >= 0, Component.PROJECT_KEYS.indexOf('imageLib') >= 0];
        } finally { this.state.rooms = keep.rooms; this.state.imageLib = keep.lib; }
        ok('image library: duplicates merge into one entry, layers + backgrounds resolve, backups keep room FX', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.1', color: '#d85cff', rows: [
          ['Image library', 'Pictures are stored ONCE. IMAGE LAYER and OVERLAY get an IMAGE picker: reuse any picture already in your project, or + IMPORT NEW. Old projects merge their duplicate pictures automatically on load.'],
          ['Assets \u203a IMAGES', 'Lists the library with sizes and how many rooms use each picture \u2014 RENAME it, or DELETE it when nothing uses it.'],
          ['Backup fix', 'BACKUP .bloom.json now keeps each room\u2019s RANDOM background, background motion, effects, image layer and overlay.']
        ] },
"""

LIBSEL = r"""    const libSel = (cur, onPick, onImport, col) => h('select', { value: cur || '', onKeyDown: e => e.stopPropagation(),
      onChange: e => { const v = e.target.value; if (v === '__new') onImport(); else if (v) onPick(v); },
      title: 'Pick a picture already in your project (stored once, shared), or import a new one',
      style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid ' + (cur ? col : '#2b3150'), borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
      [h('option', { key: 'n', value: '' }, 'IMAGE\u2026')].concat((this.state.imageLib || []).map(x => h('option', { key: x.id, value: x.id }, (x.name || 'image') + ' \u00b7 ' + Math.round((x.url || '').length * 0.75 / 1024) + ' KB'))).concat([h('option', { key: 'new', value: '__new' }, '\uff0b import new\u2026')]));
"""

PATCHES = [
    ("  pickBgImage() {", CODE + "  pickBgImage() {"),
    ("  pickBgLayerImage() {\n    // Import a picture as this room's IMAGE LAYER (kept settings survive a replace).\n    const inp = document.createElement('input');\n    inp.type = 'file'; inp.accept = 'image/*';\n    inp.onchange = () => {\n      const f = inp.files && inp.files[0]; if (!f) return;\n      const rd = new FileReader();\n      rd.onload = () => {\n        const img = new Image();\n        img.onload = () => {\n          const MAX = 1024;\n          const sc = Math.min(1, MAX / Math.max(img.width, img.height));\n          const cv = document.createElement('canvas');\n          cv.width = Math.max(1, Math.round(img.width * sc));\n          cv.height = Math.max(1, Math.round(img.height * sc));\n          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);\n          let url = cv.toDataURL('image/png');\n          if (url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }\n          const old = this.bsRoomNow().bgLayer || {};\n          this.bsRoomFxSet('bgLayer', { src: 'upload', img: url, opacity: old.opacity == null ? 1 : old.opacity });\n          this.log('Background \\u2192 image layer added (' + cv.width + '\\u00d7' + cv.height + ') over the room background', '#d85cff');\n          this.bsSizeNote('Background image layer added');\n        };\n        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');\n        img.src = rd.result;\n      };\n      rd.readAsDataURL(f);\n    };\n    inp.click();\n  }\n", ""),
    ("  pickOverlayImage() {\n    // Overlay upload: keeps transparency (PNG, else WebP), up to 1024 px on the long side.\n    const inp = document.createElement('input');\n    inp.type = 'file'; inp.accept = 'image/*';\n    inp.onchange = () => {\n      const f = inp.files && inp.files[0]; if (!f) return;\n      const rd = new FileReader();\n      rd.onload = () => {\n        const img = new Image();\n        img.onload = () => {\n          const sc = Math.min(1, 1024 / Math.max(img.width, img.height));\n          const cv = document.createElement('canvas');\n          cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));\n          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);\n          let url = cv.toDataURL('image/png');\n          if (url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }\n          this.bsRoomFxSet('overlay', { src: 'upload', img: url, opacity: (this.bsRoomNow().overlay || {}).opacity == null ? 1 : this.bsRoomNow().overlay.opacity });\n          this.bsSizeNote('Overlay \\u2192 imported image (' + cv.width + '\\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');\n        };\n        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');\n        img.src = rd.result;\n      };\n      rd.readAsDataURL(f);\n    };\n    inp.click();\n  }\n", ""),
    ("    const imgs = [];\n    (s.rooms || []).forEach((r, i) => {\n      const nm = r.name || ('room ' + (i + 1)), at = () => { go({ activeTool: 'Map' }); this.switchRoom(i); };\n      if (r.bgImage && r.bg === 'image') imgs.push({ id: 'ib' + i, name: nm + ' \\u00b7 background', url: r.bgImage, kb: kb(r.bgImage), open: at });\n      if (r.bgLayer && r.bgLayer.img && r.bgLayer.src !== 'sprite') imgs.push({ id: 'il' + i, name: nm + ' \\u00b7 image layer', url: r.bgLayer.img, kb: kb(r.bgLayer.img), open: at });\n      if (r.overlay && r.overlay.img && r.overlay.src !== 'sprite') imgs.push({ id: 'io' + i, name: nm + ' \\u00b7 overlay', url: r.overlay.img, kb: kb(r.overlay.img), open: at });\n    });\n    imgs.sort((a, b) => b.kb - a.kb).forEach(x => { x.sub = x.kb + ' KB'; x.png = x.url; x.badge = x.kb >= 300 ? 'BIG' : ''; });\n    sec('images', 'IMAGES \\u00b7 biggest first', '#ff75bd', imgs, true);", NEW_IMGS),
    # Resolve pictures through the library.
    ("    if (r.bg === 'image') return r.bgImage || null;", "    if (r.bg === 'image') return this.bsLibUrl(r.bgLib) || r.bgImage || null;"),
    ("    return L.img || null;\n  }", "    return (L.src === 'lib' ? this.bsLibUrl(L.lib) : null) || L.img || null;\n  }"),
    ("    return o.img || null;\n  }", "    return (o.src === 'lib' ? this.bsLibUrl(o.lib) : null) || o.img || null;\n  }"),
    ("!!(_rr.bgLayer && (_rr.bgLayer.img || _rr.bgLayer.src === 'sprite'));", "!!(_rr.bgLayer && (_rr.bgLayer.img || _rr.bgLayer.lib || _rr.bgLayer.src === 'sprite'));"),
    # Pickers in the panel.
    ("    const bgSet = p => this.bsRoomFxSet('bgMove', p);\n", LIBSEL + "    const bgSet = p => this.bsRoomFxSet('bgMove', p);\n"),
    ("        btn('IMAGE\\u2026', o.src !== 'sprite' && !!o.img, () => this.pickOverlayImage(), 'Import an image (PNG with transparency is best)', '#78a9ff'),",
     "        libSel(o.src === 'lib' ? o.lib : '', id => ovSet({ src: 'lib', lib: id, img: null }), () => this.pickOverlayImage(), '#78a9ff'),"),
    ("        btn('IMAGE\\u2026', bl.src !== 'sprite' && !!bl.img, () => this.pickBgLayerImage(), 'Import a picture for this layer (keeps these settings)'),",
     "        libSel(bl.src === 'lib' ? bl.lib : '', id => blSet({ src: 'lib', lib: id, img: null }), () => this.pickBgLayerImage(), '#d85cff'),"),
    # Saves: the library rides every save path; backups keep room FX.
    ("'menuDesign','endings','pageTarget'];", "'menuDesign','endings','pageTarget','imageLib'];"),
    ("static ROOM_XKEYS = ['rayCeil','rayFloor','musicMode','musicRef','enterSfx','fx','pages','pagesWhen','wpos','camCols','camRows','vmap'];",
     "static ROOM_XKEYS = ['rayCeil','rayFloor','musicMode','musicRef','enterSfx','fx','pages','pagesWhen','wpos','camCols','camRows','vmap','bgRand','bgMove','bgFx','bgLayer','overlay','bgLib'];"),
    ("      fxRack: this.state.fxRack || {},\n      sfxDefs: this.state.sfxDefs\n    };", "      fxRack: this.state.fxRack || {},\n      imageLib: this.state.imageLib || [],\n      sfxDefs: this.state.sfxDefs\n    };"),
    ("if (Array.isArray(d.wands)) next.wands = d.wands;", "if (Array.isArray(d.wands)) next.wands = d.wands;\n            if (Array.isArray(d.imageLib)) next.imageLib = d.imageLib;"),
    # Tidy on every way a project arrives.
    ("    this.queueSecScan();\n    setTimeout(() => { this.ensureBossDialogues(); this.healTouchTiles(); }, 0);",
     "    this.queueSecScan();\n    setTimeout(() => { this.ensureBossDialogues(); this.healTouchTiles(); }, 0);\n    setTimeout(() => this.bsImgLibTidy(true), 400);"),
    ("    setTimeout(() => { this.ensureBossDialogues(); this.saveState(); }, 0);\n    this.log(msg, '#f8d66d');",
     "    setTimeout(() => { this.ensureBossDialogues(); this.saveState(); this.bsImgLibTidy(true); }, 0);\n    this.log(msg, '#f8d66d');"),
    ("this.setState(next);\n          setTimeout(() => { this.ensureBossDialogues();", "this.setState(next);\n          setTimeout(() => this.bsImgLibTidy(true), 50);\n          setTimeout(() => { this.ensureBossDialogues();"),
    # Assets inspector: rename / delete for library pictures.
    ("          sel.dup != null ? chip('\\u2398 DUPLICATE', false, () => this.bsAssetDupSprite(sel.dup), 'Copy this sprite (all frames) to a new slot', '#78a9ff') : null))",
     "          sel.dup != null ? chip('\\u2398 DUPLICATE', false, () => this.bsAssetDupSprite(sel.dup), 'Copy this sprite (all frames) to a new slot', '#78a9ff') : null,\n"
     "          sel.rename ? chip('\\u270e RENAME', false, () => sel.rename(), 'Name this picture', '#78a9ff') : null,\n"
     "          sel.del ? chip('\\u2715 DELETE', false, () => sel.del(), 'Nothing uses this picture \\u2014 remove it from the project', '#ff6f91') : null))"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 209 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 208 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 209 bundle")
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
