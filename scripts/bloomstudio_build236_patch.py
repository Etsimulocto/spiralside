"""Patch the spiralside.com BloomStudio bundle from build 235 to build 236: show / hide eye on HUD badges.

  * Every badge row in the HUD . BADGES zone lists gets an eye button: click to hide the badge from the
    game (b.off = true), click again to show it. Hidden rows are dimmed and struck through.
  * A hidden badge never shows in play. In the HUD tool / EDIT HUD it stays as a faint ghost so it
    can still be found, selected and dragged. Saved with the HUD. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build236_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.16.2", "2.16.3"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "235", "236"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  bsHudOffFx(r) {
    // Build 236: a badge switched off with the eye never shows in play; in the editor it is a faint ghost.
    if (!r || !r.cfg || !r.cfg.off || !r.el) return;
    const edit = !!this.state.hudEdit && (this.state.hudSel === r.cfg.id || !!this._hudPreview);
    if (!edit) { r.el.style.display = 'none'; return; }
    if (r.el.style.display === 'none') r.el.style.display = 'inline-flex';
    r.el.style.opacity = this.state.hudSel === r.cfg.id ? '0.55' : '0.18';
  }
  bsHudToggleOff(id) {
    let now = false;
    this.hudMutate(cfg => { const b = this.bsHudFind(cfg, id); if (!b) return; if (b.off) delete b.off; else b.off = true; now = !!b.off; });
    this.log('HUD badge ' + (now ? 'hidden from the game' : 'shown again'), now ? '#8a8fac' : '#00F6D6');
  }
"""

SELF_TEST = r"""      // Build 236: an eye-hidden badge is display:none outside the editor.
      {
        const el = document.createElement('div'), keep = { e: this.state.hudEdit, p: this._hudPreview };
        let r = [];
        try {
          this.state.hudEdit = false; this._hudPreview = false;
          el.style.display = 'inline-flex'; this.bsHudOffFx({ cfg: { id: 'x', off: true }, el }); r.push(el.style.display === 'none');
          this.state.hudEdit = true; this._hudPreview = true; this.bsHudOffFx({ cfg: { id: 'x', off: true }, el }); r.push(el.style.display === 'inline-flex', el.style.opacity === '0.18');
        } finally { this.state.hudEdit = keep.e; this._hudPreview = keep.p; }
        ok('HUD: eye hides a badge in play, ghost in the editor', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.16.3', color: '#00F6D6', rows: [
          ['Show / hide badges', 'Each badge in the HUD lists has an eye button: click to hide it from the game, click again to bring it back. Hidden badges stay as a faint ghost in the HUD tool so you can still find and move them.']
        ] },
"""

EYE_BTN = ('                      <button onclick="{{ bd.onEye }}" title="{{ bd.eyeTitle }}" style="{{ bd.eyeStyle }}">{{ bd.eye }}</button>\n')

PATCHES = [
    ("  hudOffsetOf(b) {", CODE + "  hudOffsetOf(b) {"),
    ("(this._hudRecs || []).forEach(r => this.paintHudBadge(r));", "(this._hudRecs || []).forEach(r => { this.paintHudBadge(r); if (r.cfg && r.cfg.off) this.bsHudOffFx(r); });"),
    ("            dotStyle: 'width:9px;height:9px;border-radius:2px;flex:0 0 9px;background:' + this.hudColor(bb.color),\n",
     "            dotStyle: 'width:9px;height:9px;border-radius:2px;flex:0 0 9px;background:' + this.hudColor(bb.color) + (bb.off ? ';opacity:0.3' : ''),\n"
     "            eye: bb.off ? '\\u25cc' : '\\u25c9',\n"
     "            eyeTitle: bb.off ? 'Hidden from the game \\u2014 click to show it' : 'Shown in the game \\u2014 click to hide it',\n"
     "            eyeStyle: 'padding:3px 6px;min-width:24px;border:1px solid ' + (bb.off ? '#3a3f5c' : '#23492e') + ';border-radius:3px;background:' + (bb.off ? '#141829' : 'rgba(89,227,145,0.12)') + ';color:' + (bb.off ? '#5b6079' : '#59e391') + ';font-size:10px;cursor:pointer;font-family:inherit',\n"
     "            onEye: () => this.bsHudToggleOff(bb.id),\n"),
    ("              + ';color:' + (s.hudSel === bb.id ? '#f7f3ff' : '#c7cbe0'),\n            dotStyle:",
     "              + ';color:' + (s.hudSel === bb.id ? '#f7f3ff' : '#c7cbe0') + (bb.off ? ';opacity:0.5;text-decoration:line-through' : ''),\n            dotStyle:"),
    ('                      <button onclick="{{ bd.onUp }}" title="Move earlier"', EYE_BTN + '                      <button onclick="{{ bd.onUp }}" title="Move earlier"'),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 236 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.2'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.16.2'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 235 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 236 bundle")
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
