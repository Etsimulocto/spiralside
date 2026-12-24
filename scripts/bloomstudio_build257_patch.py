"""Patch the spiralside.com BloomStudio bundle from build 256 to build 257: sprite thumbnails as pictures (fixes "page not responding").

  buildSpritePreview drew every sprite thumbnail as one DIV per pixel (256 / 1024 / 4096 divs). The Actor
  tool shows dozens of sprite pickers, so a big project put 180,000 - 270,000 elements on the page
  (BloomTest + the DOOM rooms: 266,839) and opening / leaving the Actor tool froze the tab for seconds,
  long enough for the browser's "page not responding". A thumbnail is now one <img> of the sprite drawn
  on a canvas (cached per pixel array and palette), the same size and pixel-crisp. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build257_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.29.1", "2.29.2"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "256", "257"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: a 64x64 thumbnail is 2 elements, not 4097, and the picture is cached and refreshed on change.
SELF_TEST = r"""      // Build 257: sprite thumbnails are one picture, not a div per pixel.
      {
        const px = new Array(4096).fill(0); px[0] = 1;
        const el = this.buildSpritePreview(2, px), kids = [].concat(el.props.children);
        const u1 = this.bsPxURL(px), u2 = this.bsPxURL(px), px2 = px.slice(); px2[1] = 2;
        const r = [kids.length === 1 && kids[0].type === 'img', el.props.style.width === '32px', typeof u1 === 'string' && u1.indexOf('data:image/png') === 0, u1 === u2, this.bsPxURL(px2) !== u1];
        ok('sprite thumbnails are one <img>', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.29.2', color: '#d85cff', rows: [
          ['Fixed: freezes in big projects', 'Sprite thumbnails were built from one tiny box per pixel \u2014 a big project put over 250,000 of them in the Actor tool, and opening or leaving it froze the page (\u201cpage not responding\u201d). Thumbnails are now single pictures: same look, a fraction of the work.']
        ] },
"""

PATCHES = [
    ("""  buildSpritePreview(scale, pixels) {
    const px = pixels || this.curSprite();
    const n = this.pxN(px);
    const cell = (scale * 16) / n;
    const pc = this.state.penColors || this.PEN_COLORS;
    const cells = px.map((v, i) => React.createElement('div', { key: i, style: { width: cell + 'px', height: cell + 'px', background: v ? pc[v] : 'transparent' } }));
    return React.createElement('div', { 'data-art': '1', style: { display: 'grid', gridTemplateColumns: 'repeat(' + n + ',' + cell + 'px)', gridTemplateRows: 'repeat(' + n + ',' + cell + 'px)', lineHeight: 0 } }, cells);
  }""",
     """  buildSpritePreview(scale, pixels) {
    // build 257: one pixel-crisp <img> (was one DIV per pixel: up to 4096 elements per thumbnail).
    const px = pixels || this.curSprite();
    const sz = (scale * 16) + 'px';
    return React.createElement('div', { 'data-art': '1', style: { width: sz, height: sz, lineHeight: 0 } },
      React.createElement('img', { src: this.bsPxURL(px), alt: '', draggable: false, style: { width: sz, height: sz, display: 'block', imageRendering: 'pixelated', pointerEvents: 'none' } }));
  }
  bsPxURL(px) {
    // A sprite pixel array as a PNG data URL, cached per array (checked by a cheap checksum) and palette.
    const pc = this.state.penColors || this.PEN_COLORS;
    if (this._pxUrlPal !== pc || !this._pxUrl) { this._pxUrlPal = pc; this._pxUrl = new WeakMap(); }
    const arr = px || [], n = this.pxN(arr);
    let sum = arr.length; for (let i = 0; i < arr.length; i++) { const v = arr[i]; if (v) sum = (sum * 31 + v * (i + 7)) | 0; }
    const hit = this._pxUrl.get(arr);
    if (hit && hit.sum === sum) return hit.url;
    const cv = document.createElement('canvas'); cv.width = n; cv.height = n;
    const g = cv.getContext('2d');
    for (let i = 0; i < n * n; i++) { const v = arr[i]; if (v) { g.fillStyle = pc[v] || '#000'; g.fillRect(i % n, (i / n) | 0, 1, 1); } }
    const url = cv.toDataURL();
    try { this._pxUrl.set(arr, { sum: sum, url: url }); } catch (e) {}
    return url;
  }"""),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 257 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.1'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 246 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 247 bundle")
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
