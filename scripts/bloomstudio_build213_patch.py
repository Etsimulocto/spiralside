"""Patch the spiralside.com BloomStudio bundle from build 212 to build 213: hero GLOW settings.

  The hero's pink glow was hard-coded. Actor > Hero now has a GLOW section (above WEAPON):
  ON / OFF, colour, size and strength, each with a reset. It drives the glow in play and on the
  editor map. Hit flash and ball form keep their own looks. Saved with the project (and backups).
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build213_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.4", "2.11.5"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "212", "213"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Hero GLOW (build 213) ----
  static HERO_GLOW_DEF = { on: true, color: '#ff75bd', size: 8, strength: 70 };
  bsHeroGlowCfg() { return Object.assign({}, Component.HERO_GLOW_DEF, this.state.heroGlow || {}); }
  bsHeroGlow() {
    // CSS filter for the hero's glow ('none' when off).
    const g = this.bsHeroGlowCfg();
    if (!g.on || !(Number(g.size) > 0) || !(Number(g.strength) > 0)) return 'none';
    const m = /^#([0-9a-f]{6})$/i.exec(g.color || '') || ['', 'ff75bd'], v = parseInt(m[1], 16);
    const a = Math.max(0, Math.min(1, Number(g.strength) / 100));
    return 'drop-shadow(0 0 ' + Math.max(0, Math.min(40, Number(g.size))) + 'px rgba(' + (v >> 16) + ',' + ((v >> 8) & 255) + ',' + (v & 255) + ',' + a + '))';
  }
  bsHeroGlowSet(patch) {
    this.setState(s => ({ heroGlow: patch == null ? null : Object.assign({}, s.heroGlow || {}, patch) }));
    clearTimeout(this._hgT); this._hgT = setTimeout(() => this.saveState(), 300);
  }
  bsHeroGlowUI() {
    // Actor > Hero > GLOW section.
    const h = React.createElement, g = this.bsHeroGlowCfg(), D = Component.HERO_GLOW_DEF;
    const rst = (at, fn) => h('button', { title: 'Back to normal', onClick: () => { if (!at) fn(); }, style: { flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: at ? '#3a3f5c' : '#f8d66d', cursor: at ? 'default' : 'pointer', fontSize: '12px', lineHeight: 1, fontFamily: 'inherit' } }, '\u21ba');
    const lab = t => h('span', { style: { flex: '0 0 auto', minWidth: '58px', whiteSpace: 'nowrap', fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c' } }, t);
    const slider = (k, label, min, max, fmt) => h('div', { key: k, 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px', opacity: g.on ? 1 : 0.45 } }, lab(label),
      h('input', { type: 'range', min: min, max: max, step: 1, value: Number(g[k]), onChange: e => this.bsHeroGlowSet({ [k]: Number(e.target.value) }), style: { flex: 1, minWidth: 0, accentColor: g.color } }),
      h('span', { style: { flex: '0 0 auto', minWidth: '38px', textAlign: 'right', fontSize: '9px', color: '#e7e2f5' } }, fmt(Number(g[k]))),
      rst(Number(g[k]) === D[k], () => this.bsHeroGlowSet({ [k]: D[k] })));
    const tg = (on) => h('button', { onClick: () => this.bsHeroGlowSet({ on: on }), title: on ? 'Hero glows' : 'No glow at all', style: { flex: 1, padding: '6px 4px', border: '1px solid ' + (g.on === on ? g.color : '#2b3150'), borderRadius: '3px', background: g.on === on ? 'rgba(255,117,189,0.12)' : '#20243b', color: g.on === on ? '#f7f3ff' : '#8f93af', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, on ? '\u25c9 ON' : '\u25cc OFF');
    return h('div', { 'data-sec': '1', style: { marginTop: '18px' } },
      h('div', { title: 'The coloured halo around the hero, in play and on the map', style: { display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '9px', cursor: 'help' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: g.on ? g.color : '#8f93af' } }, 'GLOW'),
        h('span', { style: { fontSize: '8px', color: '#5b6079' } }, 'the halo around your hero')),
      h('div', { 'data-secskip': '1', style: { display: 'flex', gap: '4px', marginBottom: '7px' } }, tg(true), tg(false)),
      h('div', { 'data-secskip': '1', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px', opacity: g.on ? 1 : 0.45 } }, lab('COLOUR'),
        h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(g.color) ? g.color : D.color, onChange: e => this.bsHeroGlowSet({ color: e.target.value }), style: { width: '40px', height: '22px', padding: 0, border: '1px solid #2b3150', borderRadius: '3px', background: 'none', cursor: 'pointer' } }),
        h('span', { style: { flex: 1, fontSize: '9px', color: '#e7e2f5' } }, String(g.color).toUpperCase()),
        rst(String(g.color).toLowerCase() === D.color, () => this.bsHeroGlowSet({ color: D.color }))),
      slider('size', 'SIZE', 0, 30, v => v ? v + 'px' : 'none'),
      slider('strength', 'STRENGTH', 0, 100, v => v + '%'),
      h('div', { 'data-secskip': '1', style: { display: 'flex', justifyContent: 'center', padding: '10px', borderRadius: '4px', background: 'repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/12px 12px', marginTop: '2px' } },
        h('div', { 'data-art': '1', style: { width: '48px', height: '48px', backgroundImage: this.spriteHasArt(this.state.playerSprite) ? 'url(' + this.spriteDataURL(this.state.playerSprite) + ')' : 'none', backgroundSize: 'contain', backgroundRepeat: 'no-repeat', backgroundPosition: 'center', imageRendering: 'pixelated', filter: this.bsHeroGlow() } })));
  }
"""

SELF_TEST = r"""      // Build 213: hero glow follows its settings.
      {
        const keep = this.state.heroGlow; let r = [];
        try {
          this.state.heroGlow = null; const a = this.bsHeroGlow();
          this.state.heroGlow = { color: '#00ff00', size: 12, strength: 50 }; const b = this.bsHeroGlow();
          this.state.heroGlow = { on: false }; const c = this.bsHeroGlow();
          r = [a === 'drop-shadow(0 0 8px rgba(255,117,189,0.7))', b === 'drop-shadow(0 0 12px rgba(0,255,0,0.5))', c === 'none', Component.PROJECT_KEYS.indexOf('heroGlow') >= 0];
        } finally { this.state.heroGlow = keep; }
        ok('hero GLOW: default, colour/size/strength, off, saved', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.5', color: '#d85cff', rows: [
          ['Hero glow', 'Actor \u203a Hero \u203a GLOW: turn the halo ON or OFF and set its colour, size and strength (with resets and a preview). Hit flash and ball form keep their own looks.']
        ] },
"""

PATCHES = [
    ("  pickBgImage() {", CODE + "  pickBgImage() {"),
    ("this.playerEl.style.filter = flash ? 'drop-shadow(0 0 14px #f8d66d) brightness(1.7)' : (morphed ? 'drop-shadow(0 0 10px rgba(55,208,255,0.9))' : 'drop-shadow(0 0 8px rgba(255,117,189,0.7))');",
     "this.playerEl.style.filter = flash ? 'drop-shadow(0 0 14px #f8d66d) brightness(1.7)' : (morphed ? 'drop-shadow(0 0 10px rgba(55,208,255,0.9))' : this.bsHeroGlow());"),
    ("transform: 'translate(' + this.player.px + 'px,' + this.player.py + 'px)', filter: 'drop-shadow(0 0 8px rgba(255,117,189,0.7))', willChange: 'transform', zIndex: 3",
     "transform: 'translate(' + this.player.px + 'px,' + this.player.py + 'px)', filter: this.bsHeroGlow(), willChange: 'transform', zIndex: 3"),
    ("wandBuilderEl: (this.bsSyncWands(),", "heroGlowEl: s.actorIndex === 0 ? this.bsMenuSafe('hero glow', () => this.bsHeroGlowUI()) : null,\n      wandBuilderEl: (this.bsSyncWands(),"),
    ('<sc-if value="{{ isPlayerActor }}" hint-placeholder-val="{{ true }}">\n              <div title="the hero\'s attack"',
     '<sc-if value="{{ isPlayerActor }}" hint-placeholder-val="{{ true }}">\n              <div>{{ heroGlowEl }}</div>\n            </sc-if>\n            <sc-if value="{{ isPlayerActor }}" hint-placeholder-val="{{ true }}">\n              <div title="the hero\'s attack"'),
    ("'menuDesign','endings','pageTarget','imageLib'];", "'menuDesign','endings','pageTarget','imageLib','heroGlow'];"),
    ("      playerHp: this.state.playerHp,\n", "      playerHp: this.state.playerHp,\n      heroGlow: this.state.heroGlow || null,\n"),
    ("          if (typeof d.playerHp === 'number') next.playerHp = d.playerHp;", "          if (typeof d.playerHp === 'number') next.playerHp = d.playerHp;\n          if (d.heroGlow && typeof d.heroGlow === 'object') next.heroGlow = d.heroGlow;"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 213 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.4'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.4'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 212 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 213 bundle")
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
