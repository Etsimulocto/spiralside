"""Patch the spiralside.com BloomStudio bundle from build 150 to build 151: the viewport look kit
(SIZE + LOOK, first given to Logic in build 149) now also runs the Dialogue, Music and Settings
viewports.

  * Each header bar gets SIZE  AUTO / - / slider / +  and  LOOK.
      AUTO grows the viewport's contents with the screen; - / + / slider set 50% - 300%.
  * LOOK: background, border, field colour, field text and font, each with a revert; RESET LOOK.
  * Saved per viewport with the project (vpLook.dialogue / .music / .settings).
  * The Map viewport keeps its own zoom (- / + / pan) and its existing appearance button.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build151_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template and walking div nesting
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.42", "2.10.43"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "150", "151"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The full-bleed viewport box every tool view starts with (before the per-view background / border).
BOX = 'width:calc(100% + 52px);height:calc(100% + 52px);margin:-26px;display:flex;flex-direction:column;'

# Per viewport: (key, the old outer opening tag, its new tag, header anchor, header replacement, prop anchor)
VIEWS = [
    ("dialogue",
     '<div style="' + BOX + 'background:#0b0e1a;border-top:1px solid #2f4d7a">',
     '<div ref="{{ dlgVpRef }}" style="{{ dlgVpOuter }}">',
     '<span style="margin-left:auto;font-size:8px;letter-spacing:1px;color:#5b6079">AS SEEN IN PLAY MODE</span>',
     '<div style="margin-left:auto;display:flex;align-items:center">{{ dlgVpBar }}</div>\n'
     '              <span style="font-size:8px;letter-spacing:1px;color:#5b6079">AS SEEN IN PLAY MODE</span>',
     "      showDialogue: mode === 'dialogue',", "mode === 'dialogue'", "dlg"),
    ("music",
     '<div onkeydown="{{ musLiveKey }}" tabindex="0" style="' + BOX + 'background:#0b0e1a;border-top:1px solid #5b2a7d;outline:none">',
     '<div onkeydown="{{ musLiveKey }}" tabindex="0" ref="{{ musVpRef }}" style="{{ musVpOuter }}">',
     "<span style=\"font-family:'Silkscreen',monospace;font-size:10px;color:#d85cff\">MUSIC \u00b7 4-TRACK</span>",
     "<span style=\"font-family:'Silkscreen',monospace;font-size:10px;color:#d85cff\">MUSIC \u00b7 4-TRACK</span>\n"
     '              <div style="display:flex;align-items:center">{{ musVpBar }}</div>',
     "      showMusic: t === 'Music',", "t === 'Music'", "mus"),
    ("settings",
     '<div style="' + BOX + 'background:#0b0e1a;border:none;border-top:1px solid #5b2a7d">\n'
     '            <div style="display:flex;align-items:center;gap:10px;padding:10px 14px;background:#151a30;border-bottom:1px solid #5b2a7d">\n'
     "              <span style=\"font-family:'Silkscreen',monospace;font-size:10px;color:#d85cff\">STUDIO SETTINGS</span>",
     '<div ref="{{ setVpRef }}" style="{{ setVpOuter }}">\n'
     '            <div style="display:flex;align-items:center;gap:10px;padding:10px 14px;background:#151a30;border-bottom:1px solid #5b2a7d">\n'
     "              <span style=\"font-family:'Silkscreen',monospace;font-size:10px;color:#d85cff\">STUDIO SETTINGS</span>",
     '<span style="margin-left:auto;font-size:8px;letter-spacing:1px;color:#5b6079">BLOOM NEON</span>',
     '<div style="margin-left:auto;display:flex;align-items:center">{{ setVpBar }}</div>\n'
     '              <span style="font-size:8px;letter-spacing:1px;color:#5b6079">BLOOM NEON</span>',
     "      showSettings: t === 'Settings',", "t === 'Settings'", "set"),
]

# Kit changes: per-viewport default border, design widths, and one outer-style helper.
KIT_PATCHES = [
    ("  BS_VP_DESIGN_W = { logic: 1100 };",
     "  BS_VP_DESIGN_W = { logic: 1100, dialogue: 1000, music: 1300, settings: 1000 };\n"
     "  BS_VP_KEYDEF = { dialogue: { border: '#2f4d7a' } };  // per-viewport defaults (build 151)"),
    ("  bsVpLook(k) { return Object.assign({}, this.BS_VP_DEFAULT, ((this.state && this.state.vpLook) || {})[k] || {}); }",
     "  bsVpLook(k) { return Object.assign({}, this.BS_VP_DEFAULT, this.BS_VP_KEYDEF[k] || {}, ((this.state && this.state.vpLook) || {})[k] || {}); }\n"
     "  bsVpOuter(k, extra) {\n"
     "    // The full-bleed viewport box, painted with this viewport's LOOK.\n"
     "    const L = this.bsVpLook(k);\n"
     "    return '" + BOX + "background:' + L.bg + ';border:none;border-top:1px solid ' + L.border + (extra || '');\n"
     "  }"),
    # The colour picker's fallback swatch follows the viewport's own default border.
    ("colour('border', 'Border', '#5b2a7d')", "colour('border', 'Border', (this.BS_VP_KEYDEF[k] || {}).border || '#5b2a7d')"),
]

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Viewport look kit on Dialogue / Music / Settings (2.10.43).
      {
        const keep = { l: this.state.vpLook, d: this._bsVp_dialogue };
        this.state.vpLook = { music: { zoom: 1.4, bg: '#112233' } }; this._bsVp_dialogue = { w: 1500, h: 800 };
        ok('viewport look: Dialogue AUTO grows, Dialogue keeps its blue border, Music size + background apply',
          Math.abs(this.bsVpZoom('dialogue') - 1.5) < 1e-6 && this.bsVpLook('dialogue').border === '#2f4d7a'
          && this.bsVpZoom('music') === 1.4 && /background:#112233/.test(this.bsVpOuter('music')) && this.bsVpZoom('settings') >= 1,
          [this.bsVpZoom('dialogue'), this.bsVpOuter('music').slice(-60)]);
        this.state.vpLook = keep.l; this._bsVp_dialogue = keep.d;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.43', color: '#d85cff', rows: [
          ['Size & look on more viewports', 'Dialogue, Music and Settings now have SIZE (AUTO grows with the screen, or 50\u2013300%) and LOOK (background, border, field colour, field text, font) in their header bars, like Logic and Actor.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def wrap_body(app, ref_attr, key):
    """Inside the viewport box that carries ref_attr, wrap everything after the header in the
    scaled, styled content box (the LOOK row sits between header and body)."""
    start = app.index(ref_attr)                 # the viewport's outer tag
    start = app.rindex('<div', 0, start)        # back up to the start of that tag
    tag = re.compile(r'<div\b|</div>')
    # 1) the header is the outer box's first child div: find where it ends
    hdr = app.index('<div', start + 4)
    depth, hdr_end = 0, None
    for m in tag.finditer(app, hdr):
        depth += 1 if m.group() == '<div' else -1
        if depth == 0:
            hdr_end = m.end(); break
    # 2) find where the outer box itself ends
    depth, outer_close = 0, None
    for m in tag.finditer(app, start):
        depth += 1 if m.group() == '<div' else -1
        if depth == 0:
            outer_close = m.start(); break
    pfx = {'dialogue': 'dlg', 'music': 'mus', 'settings': 'set'}[key]
    body_open = ('\n          {{ ' + pfx + 'VpLookRow }}\n          <div class="bs-vp-' + key
                 + '" data-nosec="1" style="{{ ' + pfx + 'VpStyle }}">')
    return app[:hdr_end] + body_open + app[hdr_end:outer_close] + '</div>\n          ' + app[outer_close:]


def view_props(key, show_expr, pfx, extra=''):
    """The six template values one viewport needs (ref, outer style, bar, look row, body style)."""
    return ("      " + pfx + "VpRef: this.bsMenuMeasure('_bsVp_" + key + "'),\n"
            "      " + pfx + "VpOuter: this.bsVpOuter('" + key + "'" + (", '" + extra + "'" if extra else "") + "),\n"
            "      " + pfx + "VpBar: (" + show_expr + ") ? this.bsMenuSafe('" + key + " look', () => this.bsVpBar('" + key + "')) : null,\n"
            "      " + pfx + "VpLookRow: (" + show_expr + ") ? this.bsMenuSafe('" + key + " look', () => this.bsVpLookRow('" + key + "')) : null,\n"
            "      " + pfx + "VpStyle: this.bsVpStyle('" + key + "'),\n")


def patch_app(app):
    """All build 151 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in KIT_PATCHES:
        patch(old, new)
    for key, outer_old, outer_new, hdr_old, hdr_new, prop_anchor, show_expr, pfx in VIEWS:
        patch(outer_old, outer_new)                       # outer box paints from LOOK and is measured
        patch(hdr_old, hdr_new)                           # SIZE / LOOK in the header bar
        app = wrap_body(app, 'ref="{{ ' + pfx + 'VpRef }}"', key)  # scaled body + LOOK row
        extra = ';outline:none' if key == 'music' else ''
        patch(prop_anchor, view_props(key, show_expr, pfx, extra) + prop_anchor)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.42'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.42'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 150 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 151 bundle")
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
