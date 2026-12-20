"""Patch the spiralside.com BloomStudio bundle from build 204 to build 205: font-size + section-arrow audit.

  Font size (Settings) now reaches:
  * the viewport bar (100% - + RECENTER), the viewport look row, the Actor preview toolbar and the
    inspector's EXPAND ALL / COLLAPSE ALL buttons (they were marked "no zoom");
  * 6px text (World Map room tags) - the scaler started at 7px.

  Section arrows (the move / fold cluster):
  * A section whose rows hold controls gets its 72px reserve on its TITLE row only - padding the
    whole block squeezed every slider in it (Actor MORE TUNING, SFX, the skin pickers on doors,
    gates, turrets, chests, switches, plates, belts, fire bars...).
  * A row with its own controls (a stepper like EACH GIVES [- 1 +], a row of option buttons) is
    never a section header, so the cluster no longer sits on top of its buttons.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build205_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.96", "2.10.97"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "204", "205"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 205: control rows are never section headers; viewport bars follow the font size.
      {
        const mk = (html) => { const w = document.createElement('div'); w.innerHTML = html; return w.firstElementChild; };
        const step = mk('<div style="display:flex"><span>EACH GIVES</span><button>?</button><button>-</button><span>1</span><button>+</button></div>');
        const hdr = mk('<div style="display:flex"><span>MAP SIZE</span><span>up to 120</span></div>');
        const help = mk('<div style="display:flex"><span>ROOM SONG</span><span>on enter</span><button>?</button></div>');
        const css = (document.getElementById('bloom-uiscale') || {}).textContent || '';
        const r = [!this._secIsStart(step, 2), this._secIsStart(hdr, 2), this._secIsStart(help, 2), !('data-nozoom' in (this.bsVpLookRow ? (this.bsVpLookRow('map') || { props: {} }).props : {}))];
        ok('section scan: steppers are not headers, help-? headers still are; viewport look row scales', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.97', color: '#d85cff', rows: [
          ['Font size everywhere', 'Settings \u203a font size now also grows the viewport bar (zoom / RECENTER), the look row, the Actor preview toolbar, EXPAND / COLLAPSE ALL and the World Map room tags.'],
          ['Roomier panels', 'The move / fold arrows no longer squeeze whole panels (Actor MORE TUNING, SFX, door / gate / turret / chest skins) or sit on top of steppers like EACH GIVES.']
        ] },
"""

PATCHES = [
    # Reserve on the title row when the section's body holds controls (not only for bordered panels).
    ("    const target = (boxed && hasInner) ? inner : el;\n",
     "    // Build 205: a section whose BODY holds controls (slider rows, skin pickers) is padded on its\n"
     "    // title row too - padding the whole block took 72px off every slider in it. Controls that sit\n"
     "    // directly in the header row itself (a help ?) do not count: that row still pads as before.\n"
     "    const bodyCtl = hasInner && [].slice.call(el.querySelectorAll('input,select,textarea,button')).some(c => !inner.contains(c) && c.parentElement !== el);\n"
     "    const target = (hasInner && (boxed || bodyCtl)) ? inner : el;\n"),
    # A row with its own controls is a control row, never a header.
    ("    const hdr = el.firstElementChild;\n    if (hdr && (hdr.tagName === 'SPAN'",
     "    // Build 205: a row carrying its own controls (a stepper, a row of option buttons) is a CONTROL\n"
     "    // row - a cluster there covered its + button. One help '?' button is still a header.\n"
     "    {\n"
     "      const dc = [].slice.call(el.children).filter(c => c.matches('input,select,textarea') || (c.matches('button') && (c.textContent || '').trim() !== '?'));\n"
     "      if (dc.some(c => !c.matches('button')) || dc.length >= 2) return false;\n"
     "    }\n"
     "    const hdr = el.firstElementChild;\n    if (hdr && (hdr.tagName === 'SPAN'"),
    # Scaler covers 6px text.
    ("    for (let px = 7; px <= 22; px++) {", "    for (let px = 6; px <= 22; px++) {"),
    # Studio chrome that was wrongly marked no-zoom.
    ("    return h('div', { 'data-nozoom': '1', style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', padding: '8px 12px', borderBottom: '1px solid #23283f', background: 'rgba(0,0,0,0.25)',",
     "    return h('div', { style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px', padding: '8px 12px', borderBottom: '1px solid #23283f', background: 'rgba(0,0,0,0.25)',"),
    ("    return h('div', { 'data-nozoom': '1', style: { display: 'flex', alignItems: 'center', gap: '6px', marginRight: '10px', fontSize: '9px', color: '#8f93af' } },",
     "    return h('div', { style: { display: 'flex', alignItems: 'center', gap: '6px', marginRight: '10px', fontSize: '9px', color: '#8f93af' } },"),
    ("    return h('div', { 'data-nozoom': '1', style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', padding: '8px 14px',",
     "    return h('div', { style: { flex: '0 0 auto', display: 'flex', flexWrap: 'wrap', gap: '14px', alignItems: 'center', padding: '8px 14px',"),
    ('<button onclick="{{ expandAllSecs }}" data-nozoom="1" ', '<button onclick="{{ expandAllSecs }}" '),
    ('<button onclick="{{ collapseAllSecs }}" data-nozoom="1" ', '<button onclick="{{ collapseAllSecs }}" '),
]

# Bigger text must not push a slider's value off the panel: sliders may shrink (they refuse to go
# under ~130px by default), and long chip rows may wrap.
PATCHES.append(("    if (!el) { el = document.createElement('style'); el.id = 'bloom-uiscale'; document.head.appendChild(el); }\n",
  "    css += 'input[type=\"range\"]:not([data-nozoom] *){min-width:0 !important;flex-shrink:1 !important;max-width:100%}\\n';\n"
  "    if (!el) { el = document.createElement('style'); el.id = 'bloom-uiscale'; document.head.appendChild(el); }\n"))

# Long button rows wrap instead of running off the panel at big font sizes.
PATCHES.append(("      h('div', { style: { display: 'flex', gap: '4px' } },\n        tg('world', 'WORLD MAP'",
                "      h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '4px' } },\n        tg('world', 'WORLD MAP'"))
PATCHES.append(("const grid = (k, n, kids) => h('div', { key: k, style: { display: 'grid', gridTemplateColumns: 'repeat(' + n + ',1fr)', gap: '6px', marginBottom: '9px' } }, kids);",
                "const grid = (k, n, kids) => h('div', { key: k, style: n >= 5 ? { display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '9px' } : { display: 'grid', gridTemplateColumns: 'repeat(' + n + ',1fr)', gap: '6px', marginBottom: '9px' } }, kids);"))

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 205 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.96'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.96'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 204 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 205 bundle")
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
