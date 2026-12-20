"""Patch the spiralside.com BloomStudio bundle from build 213 to build 214: pet GLOW like the hero's.

  Actor > Pet > LOOK already had GLOW colour + GLOW SIZE. It now matches the hero's GLOW section:
  GLOW ON / OFF, COLOUR, SIZE, STRENGTH (each with its reset) and a live preview of the pet sprite.
  STRENGTH starts at 100% so existing pets look exactly the same. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build214_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.5", "2.11.6"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "213", "214"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  bsPetGlow(PC) {
    // CSS filter for the pet's glow ('' when off).
    PC = PC || this.bsPetCfg();
    if (!Number(PC.glowOn) || !(Number(PC.glowSize) > 0) || !(Number(PC.glowStr) > 0)) return '';
    const m = /^#([0-9a-f]{6})$/i.exec(PC.glow || '');
    const col = m ? (() => { const v = parseInt(m[1], 16); return 'rgba(' + (v >> 16) + ',' + ((v >> 8) & 255) + ',' + (v & 255) + ',' + (Number(PC.glowStr) / 100) + ')'; })() : (PC.glow || '#ffd36b');
    return 'drop-shadow(0 0 ' + Number(PC.glowSize) + 'px ' + col + ')';
  }
  bsPetCfg() {"""

SELF_TEST = r"""      // Build 214: pet glow on / off, strength.
      {
        const keep = this.state.petCfg; let r = [];
        try {
          this.state.petCfg = { glow: '#00ff00', glowSize: 10 }; const a = this.bsPetGlow();
          this.state.petCfg = { glow: '#00ff00', glowSize: 10, glowStr: 50 }; const b = this.bsPetGlow();
          this.state.petCfg = { glow: '#00ff00', glowSize: 10, glowOn: 0 }; const c = this.bsPetGlow();
          r = [a === 'drop-shadow(0 0 10px rgba(0,255,0,1))', b === 'drop-shadow(0 0 10px rgba(0,255,0,0.5))', c === ''];
        } finally { this.state.petCfg = keep; }
        ok('pet GLOW: colour/size, strength, off', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.6', color: '#d85cff', rows: [
          ['Pet glow', 'Actor \u203a Pet \u203a LOOK gets the hero\u2019s glow controls: GLOW ON / OFF, COLOUR, SIZE, STRENGTH and a live preview.']
        ] },
"""

PATCHES = [
    ("  bsPetCfg() {", CODE),
    ("fetch: 1, dig: 1, heal: 0, healEvery: 10, size: 1, glow: '#ffd36b', glowSize: 0,", "fetch: 1, dig: 1, heal: 0, healEvery: 10, size: 1, glow: '#ffd36b', glowSize: 0, glowOn: 1, glowStr: 100,"),
    ("num('size', 0.4, 3); num('glowSize', 0, 30); num('hp', 1, 20);", "num('size', 0.4, 3); num('glowSize', 0, 30); num('glowStr', 0, 100); num('hp', 1, 20);"),
    ("      const glow = PC.glowSize > 0 ? 'drop-shadow(0 0 ' + PC.glowSize + 'px ' + (PC.glow || '#ffd36b') + ')' : '';", "      const glow = this.bsPetGlow(PC);"),
    ("      colour('glow', 'GLOW'),\n      slider('glowSize', 'GLOW SIZE', 0, 30, 1, px),\n",
     "      toggle('glowOn', 'GLOW', 'A coloured halo around the pet'),\n"
     "      colour('glow', 'COLOUR'),\n"
     "      slider('glowSize', 'GLOW SIZE', 0, 30, 1, px),\n"
     "      slider('glowStr', 'STRENGTH', 0, 100, 1, v => v + '%'),\n"
     "      h('div', { key: 'glowpv', style: { display: 'flex', justifyContent: 'center', padding: '10px', marginBottom: '8px', borderRadius: '4px', background: 'repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/12px 12px' } },\n"
     "        h('div', { 'data-art': '1', title: 'Preview', style: { width: Math.round(48 * Math.min(1.5, c.size || 1)) + 'px', height: Math.round(48 * Math.min(1.5, c.size || 1)) + 'px', backgroundImage: (this.state.petSprite != null && this.spriteHasArt(this.state.petSprite)) ? 'url(' + this.spriteDataURL(this.state.petSprite) + ')' : 'none', backgroundColor: (this.state.petSprite != null && this.spriteHasArt(this.state.petSprite)) ? 'transparent' : (c.color || '#ff9d5c'), borderRadius: (this.state.petSprite != null && this.spriteHasArt(this.state.petSprite)) ? 0 : '30%', backgroundSize: 'contain', backgroundRepeat: 'no-repeat', backgroundPosition: 'center', imageRendering: 'pixelated', filter: this.bsPetGlow(c) || 'none' } })),\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 214 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.5'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.5'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 213 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 214 bundle")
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
