"""Patch the spiralside.com BloomStudio bundle from build 216 to build 217: image library for Run / title / menu.

  The image library (build 209) now reaches the title screen and the pause menu:
  * Run > TITLE SCREEN DESIGNER: LOGO, BACKGROUND and OVERLAY LAYER each get the IMAGE... picker
    (any picture already in the project, or + import new...). Same on the Project home title card.
  * Menu > image slots (backdrop, picture): a library picker next to the sprite picker.
  * Every import button there now adds to the library (shared, stored once) instead of a copy.
  * Fields store a short "lib:<id>" reference; bsTitleD / bsMenuImg resolve it (old data URLs work).
  * Existing title / menu pictures move into the library on load and merge with identical ones.
  * Assets counts title / menu uses (a used picture cannot be deleted).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build217_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.8", "2.11.9"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "216", "217"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Image library refs for title / menu (build 217) ----
  bsImgSrc(v) {
    // A picture field: "lib:<id>" (shared library picture) or a plain data URL.
    return (typeof v === 'string' && v.indexOf('lib:') === 0) ? this.bsLibUrl(v.slice(4)) : (v || null);
  }
  bsLibPickEl(cur, onPick, max, col, label) {
    // IMAGE... picker: a library picture, or + import new (added to the library). onPick('lib:<id>').
    const h = React.createElement, lib = this.state.imageLib || [];
    const v = (typeof cur === 'string' && cur.indexOf('lib:') === 0) ? cur.slice(4) : '';
    return h('select', { value: v, onKeyDown: e => e.stopPropagation(), title: 'A picture already in your project (shared, stored once) or a new import',
      onChange: e => { const x = e.target.value; if (x === '__new') this.bsImgImport(max || 1024, id => onPick('lib:' + id)); else if (x) onPick('lib:' + x); },
      style: { flex: 1, minWidth: 0, padding: '4px', border: '1px solid ' + (v ? (col || '#78a9ff') : '#2b3150'), borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' } },
      [h('option', { key: 'n', value: '' }, label || 'IMAGE\u2026')].concat(lib.map(x => h('option', { key: x.id, value: x.id }, (x.name || 'image') + ' \u00b7 ' + Math.round((x.url || '').length * 0.75 / 1024) + ' KB'))).concat([h('option', { key: 'new', value: '__new' }, '\uff0b import new\u2026')]));
  }
"""

NEW_PICK = r"""    const pick = (key, max, png) => this.bsImgImport(max, id => set(key === 'bgImg' ? { bg: 'image', bgImg: 'lib:' + id } : { [key]: 'lib:' + id }));
    const RAW = s.titleDesign || {};
"""

NEW_PTI = r"""  bsPickTitleImage(key, max, png) {
    // Title LOGO / BACKGROUND import, through the image library (shared, stored once).
    this.bsImgImport(max, id => this.bsTitleSet(key === 'logo' ? { logo: 'lib:' + id } : { bg: 'image', bgImg: 'lib:' + id }));
  }
"""

NEW_MU = r"""  bsMenuUpload(el) {
    // Menu image slot import (backdrop 640px, picture 192px), through the image library.
    const MAX = el === 'backdrop' ? 640 : 192;
    this.bsImgImport(MAX, id => this.bsMenuSetImgU(el, 'lib:' + id));
  }
  bsMenuSetImgU(el, ref) {
    this.bsMenuEdit(dd => { dd.style = Object.assign({}, dd.style || {}); dd.style[el] = Object.assign({}, dd.style[el] || {}, { imgU: ref }); delete dd.style[el].imgS; });
    this.log('Menu ' + el + ' image set from the image library', '#78a9ff');
  }
"""

NEW_USES = r"""  bsLibUses(lib, rooms) {
    // How many places use each library id: room slots, the title screen and the pause menu.
    const n = {}, add = (id) => { if (id) n[id] = (n[id] || 0) + 1; }, ref = (v) => { if (typeof v === 'string' && v.indexOf('lib:') === 0) add(v.slice(4)); };
    (rooms || []).forEach(r => {
      if (!r) return;
      if (r.bg === 'image') add(r.bgLib);
      if (r.bgLayer && r.bgLayer.src === 'lib') add(r.bgLayer.lib);
      if (r.overlay && r.overlay.src === 'lib') add(r.overlay.lib);
    });
    const T = this.state.titleDesign || {}; ref(T.logo); ref(T.bgImg); ref(T.ovImg);
    const M = (this.state.menuDesign || {}).style || {}; Object.keys(M).forEach(k => ref((M[k] || {}).imgU));
    return n;
  }
"""

SELF_TEST = r"""      // Build 217: title / menu picture refs resolve through the library and count as uses.
      {
        const keep = { lib: this.state.imageLib, td: this.state.titleDesign };
        let r = [];
        try {
          this.state.imageLib = [{ id: 'img_t', name: 'T', url: 'data:image/png;base64,AAAA' }];
          this.state.titleDesign = Object.assign({}, keep.td || {}, { bg: 'image', bgImg: 'lib:img_t', logo: 'data:image/png;base64,BBBB' });
          const T = this.bsTitleD();
          r = [T.bgImg === 'data:image/png;base64,AAAA', T.logo === 'data:image/png;base64,BBBB', (this.bsLibUses(this.state.imageLib, []) || {}).img_t === 1, this.bsImgSrc('lib:nope') === null];
        } finally { this.state.imageLib = keep.lib; this.state.titleDesign = keep.td; }
        ok('image library: title refs resolve, counted as uses', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.9', color: '#d85cff', rows: [
          ['Library on the title + menu', 'Run \u203a TITLE SCREEN DESIGNER (logo, background, overlay), the Project home title card and Menu image slots all get the IMAGE\u2026 library picker \u2014 reuse any picture in your project or + import new. Their imports go into the library too.']
        ] },
"""

LOGO_TE_OLD = "btn(T.logo ? 'CHANGE LOGO' : '\\u2b06 LOGO IMAGE', () => pick('logo', 900, true), '#78a9ff')"
LOGO_TE_NEW = "this.bsLibPickEl(RAW.logo, ref => set({ logo: ref }), 900, '#78a9ff', T.logo ? 'LOGO \\u00b7 own copy' : 'LOGO IMAGE\\u2026')"
OV_TE_OLD = "btn(T.ovImg ? 'CHANGE IMAGE' : '\\u2b06 OVERLAY IMAGE', () => pick('ovImg', 1024, true), '#78a9ff')"
OV_TE_NEW = "this.bsLibPickEl(RAW.ovImg, ref => set({ ovImg: ref }), 1024, '#78a9ff', T.ovImg ? 'OVERLAY \\u00b7 own copy' : 'OVERLAY IMAGE\\u2026')"
LOGO_PH_OLD = "btn(T.logo ? 'CHANGE LOGO' : '\\u2b06 LOGO IMAGE (instead of text)', () => this.bsPickTitleImage('logo', 640, true), '#78a9ff')"
LOGO_PH_NEW = "this.bsLibPickEl((this.state.titleDesign || {}).logo, ref => this.bsTitleSet({ logo: ref }), 640, '#78a9ff', T.logo ? 'LOGO \\u00b7 own copy' : 'LOGO IMAGE (instead of text)\\u2026')"

PATCHES = [
    ("  bsPickTitleImage(key, max, png) {", CODE + "  bsPickTitleImage(key, max, png) {"),
    ("    const pick = (key, max, png) => {\n      const inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*';\n      inp.onchange = () => { const f = inp.files && inp.files[0]; if (!f) return; const rd = new FileReader();\n        rd.onload = () => { const img = new Image(); img.onload = () => {\n          const sc = Math.min(1, max / Math.max(img.width, img.height)), cv = document.createElement('canvas');\n          cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));\n          const g = cv.getContext('2d'); g.imageSmoothingEnabled = sc < 1; g.drawImage(img, 0, 0, cv.width, cv.height);\n          let url = png ? cv.toDataURL('image/png') : cv.toDataURL('image/jpeg', 0.86);\n          if (png && url.length > 700000) { const w = cv.toDataURL('image/webp', 0.85); if (w.indexOf('data:image/webp') === 0 && w.length < url.length) url = w; }\n          set(key === 'bgImg' ? { bg: 'image', bgImg: url } : { [key]: url });\n          this.bsSizeNote('Title image set (' + cv.width + '\\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');\n        }; img.onerror = () => this.log('Could not read that image file.', '#ff6f91'); img.src = rd.result; };\n        rd.readAsDataURL(f); };\n      inp.click();\n    };", NEW_PICK),
    ("  bsPickTitleImage(key, max, png) {\n    // Title LOGO (PNG, keeps transparency) or BACKGROUND (JPEG) upload.\n    const inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*';\n    inp.onchange = () => {\n      const f = inp.files && inp.files[0]; if (!f) return;\n      const rd = new FileReader();\n      rd.onload = () => { const img = new Image(); img.onload = () => {\n        const sc = Math.min(1, max / Math.max(img.width, img.height)), cv = document.createElement('canvas');\n        cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));\n        const g = cv.getContext('2d'); g.imageSmoothingEnabled = sc < 1; g.drawImage(img, 0, 0, cv.width, cv.height);\n        const url = png ? cv.toDataURL('image/png') : cv.toDataURL('image/jpeg', 0.86);\n        this.bsTitleSet(key === 'logo' ? { logo: url } : { bg: 'image', bgImg: url });\n        this.bsSizeNote('Title ' + (key === 'logo' ? 'logo' : 'background') + ' set (' + cv.width + '\\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');\n      }; img.onerror = () => this.log('Could not read that image file.', '#ff6f91'); img.src = rd.result; };\n      rd.readAsDataURL(f);\n    };\n    inp.click();\n  }", NEW_PTI),
    ("  bsMenuUpload(el) {\n    // Upload an image into a slot (backdrop 640px, picture 192px), PNG first, JPEG if huge.\n    const MAX = el === 'backdrop' ? 640 : 192;\n    const inp = document.createElement('input');\n    inp.type = 'file'; inp.accept = 'image/*';\n    inp.onchange = () => {\n      const f = inp.files && inp.files[0]; if (!f) return;\n      const rd = new FileReader();\n      rd.onload = () => {\n        const img = new Image();\n        img.onload = () => {\n          const k = Math.min(1, MAX / Math.max(img.width, img.height));\n          const cv = document.createElement('canvas');\n          cv.width = Math.max(1, Math.round(img.width * k)); cv.height = Math.max(1, Math.round(img.height * k));\n          cv.getContext('2d').drawImage(img, 0, 0, cv.width, cv.height);\n          let url = cv.toDataURL('image/png');\n          if (url.length > 500000) url = cv.toDataURL('image/jpeg', 0.85);\n          this.bsMenuEdit(dd => { dd.style = Object.assign({}, dd.style || {}); dd.style[el] = Object.assign({}, dd.style[el] || {}, { imgU: url }); delete dd.style[el].imgS; });\n          this.log('Menu ' + el + ' image set \\u00b7 ' + cv.width + '\\u00d7' + cv.height, '#78a9ff');\n        };\n        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');\n        img.src = rd.result;\n      };\n      rd.readAsDataURL(f);\n    };\n    inp.click();\n  }", NEW_MU),
    ("  bsLibUses(lib, rooms) {\n    // How many room slots use each library id.\n    const n = {};\n    (rooms || []).forEach(r => {\n      if (!r) return;\n      if (r.bg === 'image' && r.bgLib) n[r.bgLib] = (n[r.bgLib] || 0) + 1;\n      if (r.bgLayer && r.bgLayer.src === 'lib' && r.bgLayer.lib) n[r.bgLayer.lib] = (n[r.bgLayer.lib] || 0) + 1;\n      if (r.overlay && r.overlay.src === 'lib' && r.overlay.lib) n[r.overlay.lib] = (n[r.overlay.lib] || 0) + 1;\n    });\n    return n;\n  }", NEW_USES),
    ("  bsTitleD() { return Object.assign({}, this.BS_TITLE_DEF, this.BS_TS_MORE, this.state.titleDesign || {}); }",
     "  bsTitleD() { const T = Object.assign({}, this.BS_TITLE_DEF, this.BS_TS_MORE, this.state.titleDesign || {}); T.logo = this.bsImgSrc(T.logo); T.bgImg = this.bsImgSrc(T.bgImg); T.ovImg = this.bsImgSrc(T.ovImg); return T; }"),
    ("    const u = this.bsMenuVal(el, 'imgU', d);", "    const u = this.bsImgSrc(this.bsMenuVal(el, 'imgU', d));"),
    (LOGO_TE_OLD, LOGO_TE_NEW),
    (OV_TE_OLD, OV_TE_NEW),
    (LOGO_PH_OLD, LOGO_PH_NEW),
    ("T.bgImg ? btn('\\u2b06 NEW', () => pick('bgImg', 1280, false), '#78a9ff', { padding: '3px 6px' }) : null]),", "this.bsLibPickEl(RAW.bgImg, ref => set({ bg: 'image', bgImg: ref }), 1280, '#78a9ff', T.bgImg ? 'own copy' : 'IMAGE\\u2026')]),"),
    ("        T.bgImg ? btn('\\u2b06', () => this.bsPickTitleImage('bg', 1280, false), '#78a9ff', { padding: '3px 8px' }) : null),", "        this.bsLibPickEl((this.state.titleDesign || {}).bgImg, ref => this.bsTitleSet({ bg: 'image', bgImg: ref }), 1280, '#78a9ff', T.bgImg ? 'own copy' : 'IMAGE\\u2026')),"),
    # Menu image slot: library picker beside the sprite picker.
    ("      k === 'imgS' ? h('button', { key: 'u', onClick: () => this.bsMenuUpload(el),",
     "      k === 'imgS' ? h('div', { key: 'lib', style: { flex: 1, minWidth: 0, display: 'flex' } }, this.bsLibPickEl(V('imgU'), ref => this.bsMenuSetImgU(el, ref), el === 'backdrop' ? 640 : 192, '#78a9ff', V('imgU') ? 'own copy' : 'LIBRARY\\u2026')) : null,\n"
     "      k === 'imgS' ? h('button', { key: 'u', onClick: () => this.bsMenuUpload(el),"),
    # Tidy: title + menu pictures into the library too.
    ("      return changed ? { rooms: rooms, imageLib: lib } : null;",
     "      // Build 217: the title screen and pause-menu pictures join the library too.\n"
     "      const isData = v => typeof v === 'string' && v.indexOf('data:image') === 0;\n"
     "      let td = s.titleDesign, md = s.menuDesign;\n"
     "      if (td && typeof td === 'object') { const t2 = Object.assign({}, td); let tc = false;\n"
     "        [['logo', 'title logo'], ['bgImg', 'title background'], ['ovImg', 'title overlay']].forEach(([k, nm]) => { if (isData(t2[k])) { t2[k] = 'lib:' + put(t2[k], nm); tc = true; } });\n"
     "        if (tc) { td = t2; changed = true; } }\n"
     "      if (md && typeof md === 'object' && md.style) { const st = Object.assign({}, md.style); let mc = false;\n"
     "        Object.keys(st).forEach(k => { const o = st[k]; if (o && isData(o.imgU)) { st[k] = Object.assign({}, o, { imgU: 'lib:' + put(o.imgU, 'menu ' + k) }); mc = true; } });\n"
     "        if (mc) { md = Object.assign({}, md, { style: st }); changed = true; } }\n"
     "      return changed ? { rooms: rooms, imageLib: lib, titleDesign: td, menuDesign: md } : null;"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 217 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.8'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.8'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 216 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 217 bundle")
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
