"""Patch the spiralside.com BloomStudio bundle from build 210 to build 211: hero SWIM pose.

  * Hero POSES get a SWIM slot (between JUMP and HURT) in the Sprite > POSES panel.
  * In play the hero uses SWIM while swimming (Flippers on a Water tile - the same test that makes
    the hero bob and glow), animating even while treading water. HURT and BALL still win.
  * Empty SWIM = the normal poses, exactly as before.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build211_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.2", "2.11.3"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "210", "211"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 211: the hero has a SWIM pose slot with a tip.
      {
        const r = [this.BS_POSE_SLOTS.hero.indexOf('swim') > 0, !!this.BS_POSE_TIPS.swim, this.bsPoseEmptyNote({ kind: 'hero' }, 'swim') !== 'uses DOWN'];
        ok('hero SWIM pose: slot, tip, empty note', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.3', color: '#d85cff', rows: [
          ['Swim pose', 'Sprite \u203a POSES \u203a Hero has a SWIM slot. The hero uses it while swimming (Flippers on Water) and it animates even while treading water. Empty = normal poses.']
        ] },
"""

PATCHES = [
    ("    hero: ['down', 'up', 'side', 'profile', 'jump', 'hurt', 'ball'],", "    hero: ['down', 'up', 'side', 'profile', 'jump', 'swim', 'hurt', 'ball'],"),
    ("    jump: 'In the air (side-scrolling rooms)', hurt: 'Taking a hit', attack: 'Striking or shooting',",
     "    jump: 'In the air (side-scrolling rooms)', swim: 'Swimming (Flippers in Water). Draw it facing right; it flips for left. Empty = normal poses', hurt: 'Taking a hit', attack: 'Striking or shooting',"),
    ("    if (a.kind === 'hero' && (slot === 'jump' || slot === 'hurt' || slot === 'ball')) return 'uses DOWN';",
     "    if (a.kind === 'hero' && slot === 'swim') return 'uses normal poses';\n    if (a.kind === 'hero' && (slot === 'jump' || slot === 'hurt' || slot === 'ball')) return 'uses DOWN';"),
    # Play: swimming picks SWIM (after BALL and HURT), animates while treading water.
    ("        else if (this.bsHeroHurt(t)) pose = 'hurt';\n",
     "        else if (this.bsHeroHurt(t)) pose = 'hurt';\n        else if (swimming && hpz.swim != null) pose = 'swim';\n"),
    ("        if (!sideMode && !morphed && !flash) {", "        if (!sideMode && !morphed && !flash && pose !== 'swim') {"),
    ("        const animAlways = pose === 'ball' || pose === 'hurt' || pose === 'jump';", "        const animAlways = pose === 'ball' || pose === 'hurt' || pose === 'jump' || pose === 'swim';"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 211 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.2'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.2'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 210 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 211 bundle")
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
