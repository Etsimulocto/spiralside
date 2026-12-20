"""Patch the spiralside.com BloomStudio bundle from build 218 to build 219: delete any library picture.

  Assets > IMAGES > DELETE only showed for unused pictures. It now shows for every library picture.
  A picture still in use asks first ("used in N places - remove it from those too?") and then is
  taken off every place: room backgrounds / image layers / overlays, the title screen (logo,
  background, overlay), pause-menu image slots, the credits background and credits [img:...] lines.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build219_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.12.0", "2.12.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "218", "219"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

NEW_DEL = r"""  bsLibStrip(s, id) {
    // State patch that removes every use of library picture `id` (and the picture itself).
    const ref = 'lib:' + id, lib = s.imageLib || [], x = lib.find(e => e.id === id) || {};
    const rooms = (s.rooms || []).map(r => {
      if (!r) return r; let o = r;
      if (r.bgLib === id) o = Object.assign({}, o, { bgLib: null, bg: r.bg === 'image' ? 'none' : r.bg });
      if (r.bgLayer && r.bgLayer.lib === id) o = Object.assign({}, o, { bgLayer: null });
      if (r.overlay && r.overlay.lib === id) o = Object.assign({}, o, { overlay: null });
      return o;
    });
    const out = { imageLib: lib.filter(e => e.id !== id), rooms: rooms, assetSel: null };
    const T = s.titleDesign;
    if (T && (T.logo === ref || T.bgImg === ref || T.ovImg === ref)) {
      const t2 = Object.assign({}, T);
      if (t2.logo === ref) t2.logo = null; if (t2.ovImg === ref) t2.ovImg = null;
      if (t2.bgImg === ref) { t2.bgImg = null; if (t2.bg === 'image') t2.bg = 'none'; }
      out.titleDesign = t2;
    }
    const M = s.menuDesign;
    if (M && M.style) { const st = Object.assign({}, M.style); let ch = false;
      Object.keys(st).forEach(k => { if (st[k] && st[k].imgU === ref) { st[k] = Object.assign({}, st[k]); delete st[k].imgU; ch = true; } });
      if (ch) out.menuDesign = Object.assign({}, M, { style: st }); }
    const C = s.credits;
    if (C) { let c2 = null;
      if (C.bgImg === ref) c2 = Object.assign({}, C, { bgImg: null });
      if (typeof C.text === 'string') { const nm = String(x.name || '').toLowerCase();
        const L = C.text.split('\n'), keep = L.filter(l => { const m = /^\s*\[img:(.+)\]\s*$/i.exec(l); return !(m && (m[1].trim().toLowerCase() === nm || m[1].trim() === id)); });
        if (keep.length !== L.length) c2 = Object.assign({}, c2 || C, { text: keep.join('\n') }); }
      if (c2) out.credits = c2; }
    return out;
  }
  bsLibDelete(id) {
    // Delete a library picture. If something uses it, ask, then take it off every place.
    const s = this.state, x = (s.imageLib || []).find(e => e.id === id); if (!x) return;
    const rooms = this.syncCurrentRoom ? this.syncCurrentRoom() : s.rooms;
    const uses = this.bsLibUses(s.imageLib, rooms)[id] || 0;
    const q = uses ? '\u201c' + (x.name || 'image') + '\u201d is used in ' + uses + ' place' + (uses > 1 ? 's' : '') + ' (rooms, title, menu or credits).\n\nDelete it and remove it from those too?' : 'Delete \u201c' + (x.name || 'image') + '\u201d from the project?';
    if (!window.confirm(q)) return;
    this.setState(st => this.bsLibStrip(Object.assign({}, st, { rooms: rooms }), id));
    setTimeout(() => this.saveState(), 0);
    this.log('Picture \u201c' + (x.name || 'image') + '\u201d deleted' + (uses ? ' and removed from ' + uses + ' place' + (uses > 1 ? 's' : '') : '') + ' \u2014 ' + Math.round((x.url || '').length * 0.75 / 1024) + ' KB lighter', '#ff6f91');
  }
"""

SELF_TEST = r"""      // Build 219: deleting a used library picture clears every use.
      {
        const st = { imageLib: [{ id: 'a', name: 'Sky', url: 'x' }, { id: 'b', name: 'B', url: 'y' }],
          rooms: [{ bg: 'image', bgLib: 'a', bgLayer: { src: 'lib', lib: 'a' }, overlay: { src: 'lib', lib: 'b' } }],
          titleDesign: { bg: 'image', bgImg: 'lib:a', logo: 'lib:b' }, menuDesign: { style: { backdrop: { imgU: 'lib:a' } } }, credits: { bgImg: 'lib:a', text: '# X\n[img:Sky]\nhi' } };
        const o = this.bsLibStrip(st, 'a');
        const r = [o.imageLib.length === 1, o.rooms[0].bg === 'none' && !o.rooms[0].bgLayer && o.rooms[0].overlay.lib === 'b', o.titleDesign.bg === 'none' && o.titleDesign.logo === 'lib:b',
          !o.menuDesign.style.backdrop.imgU, !o.credits.bgImg && o.credits.text.indexOf('[img:Sky]') < 0];
        ok('image library: delete clears rooms, title, menu and credits uses', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.12.1', color: '#d85cff', rows: [
          ['Delete any picture', 'Assets \u203a IMAGES \u203a DELETE works on every library picture. One that is still used asks first, then is taken off its rooms, title screen, menu and credits.']
        ] },
"""

PATCHES = [
    ("  bsLibDelete(id) {\n    // Only pictures no room uses can be deleted.\n    const uses = this.bsLibUses(this.state.imageLib, this.syncCurrentRoom ? this.syncCurrentRoom() : this.state.rooms)[id] || 0;\n    if (uses) { this.log('That picture is still used in ' + uses + ' place' + (uses > 1 ? 's' : '') + ' \\u2014 take it off those layers first.', '#ff9d5c'); return; }\n    if (!window.confirm('Delete this picture from the project?')) return;\n    this.setState(s => ({ imageLib: (s.imageLib || []).filter(e => e.id !== id), assetSel: null }));\n    setTimeout(() => this.saveState(), 0);\n    this.log('Picture deleted from the image library', '#ff6f91');\n  }", NEW_DEL),
    ("del: u ? null : () => this.bsLibDelete(x.id),", "del: () => this.bsLibDelete(x.id),"),
    ("sel.del ? chip('\\u2715 DELETE', false, () => sel.del(), 'Nothing uses this picture \\u2014 remove it from the project', '#ff6f91') : null))",
     "sel.del ? chip('\\u2715 DELETE FROM LIBRARY', false, () => sel.del(), 'Remove this picture from the project (and from anything that uses it)', '#ff6f91') : null))"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 219 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.12.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.12.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 218 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 219 bundle")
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
