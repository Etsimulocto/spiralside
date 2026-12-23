"""Patch the spiralside.com BloomStudio bundle from build 246 to build 247: bosses survive .bloom.json.

  Bug: BACKUP / IMPORT .bloom.json carried only `boss` (the slot-1 mirror), never the `bosses` list, so a
  boss's sprite, weapon damage or any second / third boss were lost on import. Now the list is exported
  and imported (and slot 1's mirror is refreshed from it). Old files without `bosses` import as before.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build247_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.24.0", "2.24.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "246", "247"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 247: the boss list rides through .bloom.json.
      {
        const keep = { b: this.state.bosses, s: this.state.boss };
        let r = [];
        try {
          this.state.bosses = [{ id: 'boss_1', name: 'A', sprite: 7 }, { id: 'boss_2', name: 'B' }];
          const d = this.bloomData(); r.push(Array.isArray(d.bosses) && d.bosses.length === 2);
          const next = this.bloomPatchFrom(d); r.push(next.bosses && next.bosses.length === 2 && next.bosses[0].sprite === 7 && next.boss && next.boss.sprite === 7);
        } finally { this.state.bosses = keep.b; this.state.boss = keep.s; }
        ok('bosses survive .bloom.json export / import', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.24.1', color: '#d85cff', rows: [
          ['Bosses kept in backups', 'Fixed: BACKUP / IMPORT .bloom.json now keeps every boss and all their settings (sprite, weapon damage, phases). Before, only the first boss\u2019s older copy travelled.']
        ] },
"""

PATCHES = [
    ("      boss: this.state.boss,\n", "      boss: this.state.boss,\n      bosses: this.state.bosses || [],   // build 247: the whole boss list\n"),
    ("          if (d.boss && typeof d.boss === 'object') next.boss = Component.bossFromSaved(d.boss, this.state.boss);\n",
     "          if (d.boss && typeof d.boss === 'object') next.boss = Component.bossFromSaved(d.boss, this.state.boss);\n"
     "          if (Array.isArray(d.bosses) && d.bosses.length) { next.bosses = d.bosses; next.boss = Object.assign({}, next.boss || {}, d.bosses[0]); }   // build 247\n"),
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.24.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.24.0'")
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
