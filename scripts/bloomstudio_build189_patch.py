"""Patch the spiralside.com BloomStudio bundle from build 188 to build 189: connect the loose ends.

  An audit of features added in builds 162-188 against the rest of the engine found pieces that
  never got wired into everything else:
  * GAME REPORT counted every door as needing a key - NO KEY doors (build 181) made it warn
    "not enough keys" for nothing. It also missed keys buried in Dig Spots (build 182 loot).
  * The Block Switch (build 179) had a name on the ENTITIES shelf but wasn't in SKINNABLE, so it
    could not be skinned; no OFF / ON skin slots; and it was invisible in first-person rooms.
  * The pet damage event (build 184) fired 'pet_hurt' but Logic had no WHEN for it. Now two:
    "The pet is hurt" and "The pet is knocked out".
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build189_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.80", "2.10.81"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "188", "189"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 189: loose ends connected (report keys, Block Switch skin, pet Logic events).
      {
        const evs = (this.LOGIC_EVENTS || this.EVENTS || []).map(x => x.id);
        const r = [this.SKINNABLE.indexOf('blockplate') > -1, !!this.SKIN_SLOTS.blockplate, !!this.fpsStaticGlyph({ type: 'blockplate', cx: 0, cy: 0, ch: 0 })];
        ok('Block Switch is skinnable and drawn in first-person', JSON.stringify(r) === '[true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.81', color: '#59e391', rows: [
          ['GAME REPORT keys', 'Doors set to NO KEY no longer count toward the keys you need, and keys buried in Dig Spots now count as keys you have.'],
          ['Block Switch skins', 'The Block Switch can wear your own sprite (OFF and ON looks), and it shows in first-person rooms.'],
          ['Pet events in Logic', 'New WHEN: \u201cThe pet is hurt\u201d and \u201cThe pet is knocked out\u201d.']
        ] },
"""

PATCHES = [
    # GAME REPORT: free doors need no key; dig-spot keys count.
    ("        if (e.type === 'door') { doors++; const j = resolve(i, e.to);",
     "        if (e.type === 'door') { if (e.key !== false) doors++; const j = resolve(i, e.to);"),
    ("        if (e.type === 'chest') { chests++; if (e.reward === 'key') keyFromChests += Number(e.amount) || 1; }\n",
     "        if (e.type === 'chest') { chests++; if (e.reward === 'key') keyFromChests += Number(e.amount) || 1; }\n"
     "        if (e.type === 'digspot' && e.reward === 'key') keyFromChests += Number(e.amount) || 1;\n"),
    # Block Switch: skinnable, OFF / ON slots, default looks.
    ("'gateswitch','heart','key','ladder'", "'gateswitch','blockplate','heart','key','ladder'"),
    ("gateswitch: [['', 'OFF'], ['on', 'ON']], turret:", "gateswitch: [['', 'OFF'], ['on', 'ON']], blockplate: [['', 'OFF'], ['on', 'ON']], turret:"),
    ("kind === 'gateswitch' ? this.gateSwitchGlyph(size, true, vr) :",
     "kind === 'gateswitch' ? this.gateSwitchGlyph(size, true, vr) : kind === 'blockplate' ? this.bsPlateGlyph(size, true, vr) :"),
    ("kind === 'gateswitch' ? this.gateSwitchGlyph(size, false, vr) :",
     "kind === 'gateswitch' ? this.gateSwitchGlyph(size, false, vr) : kind === 'blockplate' ? this.bsPlateGlyph(size, false, vr) :"),
    # First-person rooms draw the Block Switch (lit while a block sits on it).
    ("      case 'spawn': return { el: this.spawnGlyph(30, false), key: 'spawn', size: 32, sc: 0.7, yb: 0.05 };",
     "      case 'blockplate': { const _p = (this.runPlates || []).find(p => p.cx === e.cx && p.cy === e.cy), _on = !!(_p && _p.on); return { el: this.bsPlateGlyph(30, _on, e.ch), key: 'bpl:' + (e.ch || 0) + ':' + (_on ? 1 : 0), size: 32, sc: 0.6, yb: 0.1 }; }\n"
     "      case 'spawn': return { el: this.spawnGlyph(30, false), key: 'spawn', size: 32, sc: 0.7, yb: 0.05 };"),
    # Logic: pet hurt / knocked out triggers.
    ("    { id:'pet_heal',    label:'The pet heals the hero', g:'PET' },\n",
     "    { id:'pet_heal',    label:'The pet heals the hero', g:'PET' },\n"
     "    { id:'pet_hurt',    label:'The pet is hurt', g:'PET' },\n"
     "    { id:'pet_ko',      label:'The pet is knocked out', g:'PET' },\n"),
    ("      this.fireEvent('pet_hurt');\n    } else {", "      this.fireEvent('pet_ko');\n    } else {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 189 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.80'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.80'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 188 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 189 bundle")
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
