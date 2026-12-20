"""Patch the spiralside.com BloomStudio bundle from build 209 to build 210: BACKGROUND image picker.

  Map > BACKGROUND > IMAGE... was still a plain import-from-device button. It is now the same
  picker as the IMAGE LAYER / OVERLAY boxes: any picture already in the project's image library
  (stored once, shared) or + import new... Either way the picture goes on the room's IMAGE LAYER
  over the background, like build 200. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build210_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.1", "2.11.2"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "209", "210"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  bsBgImageSel() {
    // Map > BACKGROUND: IMAGE picker (library picture or import) for the room's IMAGE LAYER.
    const h = React.createElement, r = this.bsRoomNow(), L = r.bgLayer || {}, cur = L.src === 'lib' ? (L.lib || '') : '';
    const on = r.bg === 'image' || !!(L.img || L.lib || L.src === 'sprite');
    const lib = this.state.imageLib || [];
    return h('select', { value: cur, onKeyDown: e => e.stopPropagation(), title: 'Put a picture on the IMAGE LAYER over this background: one already in your project (shared, stored once) or a new import',
      onChange: e => { const v = e.target.value; if (v === '__new') { this.pickBgLayerImage(); return; } if (!v) return;
        const old = this.bsRoomNow().bgLayer || {}; this.bsRoomFxSet('bgLayer', { src: 'lib', lib: v, img: null, opacity: old.opacity == null ? 1 : old.opacity });
        this.log('Background \u2192 image layer \u201c' + ((lib.find(x => x.id === v) || {}).name || 'image') + '\u201d (shared from the library)', '#d85cff'); },
      style: { width: '100%', minWidth: 0, padding: '7px 3px', borderRadius: '4px', border: '1px solid ' + (on ? '#d85cff' : '#2b3150'), background: on ? 'rgba(216,92,255,0.12)' : '#20243b', color: on ? '#d85cff' : '#b6b0ca', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit', textAlign: 'center' } },
      [h('option', { key: 'n', value: '' }, 'IMAGE\u2026')].concat(lib.map(x => h('option', { key: x.id, value: x.id }, (x.name || 'image') + ' \u00b7 ' + Math.round((x.url || '').length * 0.75 / 1024) + ' KB'))).concat([h('option', { key: 'new', value: '__new' }, '\uff0b import new\u2026')]));
  }
"""

SELF_TEST = r"""      // Build 210: BACKGROUND has the library picker.
      {
        const el = this.bsBgImageSel(), opts = [].concat(el.props.children);
        ok('background IMAGE picker lists the library + import', el.type === 'select' && opts[0].props.value === '' && opts[opts.length - 1].props.value === '__new', opts.length);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.2', color: '#d85cff', rows: [
          ['Background picker', 'Map \u203a BACKGROUND \u203a IMAGE\u2026 is a picker too: reuse any picture in your project or + import new. It goes on the IMAGE LAYER over the background.']
        ] },
"""

PATCHES = [
    ("  pickBgImage() {", CODE + "  pickBgImage() {"),
    ('<button onclick="{{ onBgImagePick }}" style="{{ bgImageBtnStyle }}">IMAGE\u2026</button>', '{{ bgImageSelEl }}'),
    ("onBgImagePick: () => this.pickBgLayerImage(),", "onBgImagePick: () => this.pickBgLayerImage(), bgImageSelEl: this.bsMenuSafe('bg image', () => this.bsBgImageSel()),"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 210 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 209 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 210 bundle")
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
