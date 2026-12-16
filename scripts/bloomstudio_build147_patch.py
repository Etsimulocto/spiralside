"""Patch the spiralside.com BloomStudio bundle from build 146 to build 147: the Actor viewport's LOOK
settings Text colour, Title font and Text font now actually apply.

Why they did nothing in build 146:
  * Fonts: the studio's own UI-font setting forces its typeface (with !important) onto anything
    styled in Silkscreen, which beat the preview's font choice.
  * Text colour: each line in the preview carries its own fixed colour, which overrides a
    colour set on the panel.
Fix:
  * The preview box is marked data-nosec (like the game stage and the Menu preview), so the studio
    font rule leaves it alone.
  * The preview's lines are tagged (title / text / dim label) and a small scoped stylesheet applies
    the chosen Title font, Text font and Text colour to them (labels use the text colour, dimmed).
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build147_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.38", "2.10.39"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "146", "147"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

PATCHES = [
    # ---- markup: mark the preview box and tag its lines ----
    ('          <div style="{{ actorPvStyle }}">',
     '          <div class="bs-apv" data-nosec="1" style="{{ actorPvStyle }}">'),
    ('<div style="{{ actorPvTitleStyle }}">{{ actorTitle }}</div>',
     '<div data-apv-title="1" style="{{ actorPvTitleStyle }}">{{ actorTitle }}</div>'),
    ('<div style="font-size:9px;letter-spacing:1px;color:#5b6079;margin-top:5px">{{ actorKind }}</div>',
     '<div data-apv="dim" style="font-size:9px;letter-spacing:1px;color:#5b6079;margin-top:5px">{{ actorKind }}</div>'),
    ('<span style="color:#5b6079;flex:1;white-space:nowrap">{{ ar.k }}</span>',
     '<span data-apv="dim" style="color:#5b6079;flex:1;white-space:nowrap">{{ ar.k }}</span>'),
    ('<span style="color:#e7e2f5;text-align:right">{{ ar.v }}</span>',
     '<span data-apv="txt" style="color:#e7e2f5;text-align:right">{{ ar.v }}</span>'),
    ('<div style="font-size:10px;color:#8f93af;margin-top:14px;line-height:1.5">{{ actorTag }}</div>',
     '<div data-apv="txt" style="font-size:10px;color:#8f93af;margin-top:14px;line-height:1.5">{{ actorTag }}</div>'),
    # ---- the toolbar carries the scoped stylesheet ----
    ("    return h('div', { 'data-nozoom': '1', style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', padding: '8px 12px', borderBottom: '1px solid #23283f'",
     "    return h('div', { 'data-nozoom': '1', style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', padding: '8px 12px', borderBottom: '1px solid #23283f'"),
    ("      h('span', { style: { letterSpacing: '2px', color: '#7a7f9c' } }, 'SIZE'),\n      b('AUTO',",
     "      h('style', { key: 'apv-css' }, this.bsActorPvCss()),\n"
     "      h('span', { style: { letterSpacing: '2px', color: '#7a7f9c' } }, 'SIZE'),\n      b('AUTO',"),
]

HELPERS = r"""  bsActorPvCss() {
    // Scoped rules for the Actor preview: Title font always; Text font and Text colour once set.
    const L = this.bsActorPvLook(), own = this.state.actorPvLook || {};
    let css = '.bs-apv [data-apv-title]{font-family:' + L.titleFont + ' !important}';
    if (own.font) css += '.bs-apv,.bs-apv *:not([data-apv-title]){font-family:' + own.font + ' !important}';
    if (own.text) css += '.bs-apv [data-apv="txt"]{color:' + own.text + ' !important}.bs-apv [data-apv="dim"]{color:' + own.text + ' !important;opacity:0.6}';
    return css;
  }
  bsActorPvBar() {"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Actor preview look (2.10.39): text colour / fonts become scoped rules.
      {
        const keep = this.state.actorPvLook;
        this.state.actorPvLook = { text: '#123456', font: 'Georgia,serif', titleFont: 'Impact,sans-serif' };
        const css = this.bsActorPvCss();
        ok('actor preview: text colour and fonts reach the preview', /\[data-apv="txt"\]\{color:#123456/.test(css) && /font-family:Georgia,serif/.test(css) && /font-family:Impact/.test(css), css.slice(0, 80));
        this.state.actorPvLook = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.39', color: '#d85cff', rows: [
          ['Actor LOOK fixed', 'Text colour, Title font and Text font in Viewport \u2192 Actor \u2192 LOOK now apply.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 147 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        if old != new:
            patch(old, new)
    patch("  bsActorPvBar() {", HELPERS)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.38'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.38'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 146 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 147 bundle")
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
