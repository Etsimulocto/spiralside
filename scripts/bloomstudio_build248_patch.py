"""Patch the spiralside.com BloomStudio bundle from build 247 to build 248: first-person guns on the ENTITIES shelf.

  The first-person gun skin (weapon:<id>:fp) could only be set in Actor > Player > weapon looks, so it was
  hard to find. Now SPRITES > ENTITIES lists "Weapon . <name> . FPS" right under each weapon,
  with the same LOOK picker, EDIT and NEW COPY. NEW COPY of a first-person gun makes a 64x64 sprite and
  starts from the in-hand look if the weapon has one. Wands are left out (they cast, no gun on screen).
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build248_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.24.1", "2.24.2"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "247", "248"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: the shelf has a first-person row for the pistol, it reads the fp skin, and no wand gets one.
SELF_TEST = r"""      // Build 248: first-person gun looks on the ENTITIES shelf.
      {
        const keep = this.state.entitySkins;
        let r = [];
        try {
          const L = this.bsEntityLooks(), e = L.find(x => x.key === 'weapon:pistol:fp');
          r.push(!!e && e.kind === 'wfp');
          this.state.entitySkins = Object.assign({}, keep || {}, { 'weapon:pistol:fp': 3 });
          r.push(!!e && this.bsLookGet(e) === 3);
          r.push(L.every(x => !(x.kind === 'wfp' && (this.WEAPONS[x.weapon] || {}).wand)));
          r.push(!!e && !!this.bsDefaultLook(e, 26));
        } finally { this.state.entitySkins = keep; }
        ok('first-person gun looks on the ENTITIES shelf', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.24.2', color: '#d85cff', rows: [
          ['First-person guns in SPRITES', 'SPRITES \u203a ENTITIES now has a \u201cWeapon \u00b7 <name> \u00b7 FPS\u201d row under each weapon: the gun at the bottom of the screen in first-person rooms. LOOK picks the sprite, EDIT opens it, NEW COPY makes a 64\u00d764 sprite (starting from the in-hand look if there is one). Same slot as Actor \u203a Player \u203a FIRST-PERSON \u00b7 GUN IN HAND.']
        ] },
"""

PATCHES = [
    # 1. List a first-person row for every non-wand weapon (sorted next to its in-hand row by the label).
    ("    (this.GEAR || []).forEach(it => out.push({ key: 'gear:' + it.id, kind: 'gear'",
     "    Object.keys(this.WEAPONS || {}).forEach(id => { const w = this.WEAPONS[id] || {}; if (w.wand) return; out.push({ key: 'weapon:' + id + ':fp', kind: 'wfp', weapon: id, state: '', label: 'Weapon \\u00b7 ' + (w.name || id) + ' \\u00b7 FPS' }); });   // build 248\n"
     "    (this.GEAR || []).forEach(it => out.push({ key: 'gear:' + it.id, kind: 'gear'"),
    # 2. Built-in thumbnail for a first-person row = the weapon's own glyph.
    ("e.kind === 'weapon' ? this.weaponGlyph(size, e.weapon)",
     "(e.kind === 'weapon' || e.kind === 'wfp') ? this.weaponGlyph(size, e.weapon)"),
    # 3. NEW COPY: first-person guns are 64x64 and start from the in-hand look when there is one.
    ("const folder = 'Looks/' + e.label, cur = this.bsLookGet(e);",
     "const folder = 'Looks/' + e.label, N = e.kind === 'wfp' ? 64 : 32, cur0 = this.bsLookGet(e), inHand = e.kind === 'wfp' ? this._skinIdx('weapon:' + e.weapon) : -1, cur = cur0 >= 0 ? cur0 : inHand;   // build 248"),
    ("    const el = this.bsDefaultLook(e, 32);\n    if (!el) { finish(new Array(1024).fill(0)); return; }\n    const gi = this.glyphImage('bscopy:' + e.key + ':' + Date.now(), el, 32);",
     "    const el = this.bsDefaultLook(e, N);\n    if (!el) { finish(new Array(N * N).fill(0)); return; }\n    const gi = this.glyphImage('bscopy:' + e.key + ':' + Date.now(), el, N);"),
    ("if (++tries < 50) setTimeout(poll, 60); else finish(new Array(1024).fill(0)); return; }\n      finish(gi.img && gi.img.naturalWidth ? this.bsToPalette(gi.img, 32) : new Array(1024).fill(0));",
     "if (++tries < 50) setTimeout(poll, 60); else finish(new Array(N * N).fill(0)); return; }\n      finish(gi.img && gi.img.naturalWidth ? this.bsToPalette(gi.img, N) : new Array(N * N).fill(0));"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 247 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.24.1'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.24.1'")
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
