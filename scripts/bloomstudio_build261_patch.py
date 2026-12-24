"""Patch the spiralside.com BloomStudio bundle from build 260 to build 261: first-person gamepad buttons.

  Change (first-person rooms only; top-down and side-scroll pads are untouched):
    - A (the bottom face button) now JUMPS (it used to fire),
    - X (the left face button) now FIRES (it still also interacts, as in every mode),
    - R2 still fires, B still drops a bomb, Y no longer jumps.
  The room hint and the manual line about jumping are updated to match. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build261_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.29.5", "2.29.6"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "260", "261"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: the first-person update reads pad button 0 for jump and pad button 2 for fire.
SELF_TEST = r"""      // Build 261: first-person pad = A jumps, X fires.
      {
        const src = String(this.constructor || '');
        const r = [src.indexOf("k.has(' ')) || !!(pad && this._padConnected && pad.buttons[0] && pad.buttons[0].pressed))") >= 0,
                   src.indexOf("((pad.buttons[2] && pad.buttons[2].pressed) || (pad.buttons[7]") >= 0,
                   src.indexOf("const fireHeld = (act" + "ion && !_ml)") < 0];
        ok('first-person gamepad: A jumps, X fires', r.every(Boolean), r);
      }
"""

# WHAT'S NEW entry for the manual's UPDATES tab.
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.29.6', color: '#d85cff', rows: [
          ['First-person gamepad', 'In first-person rooms the bottom button (A) now jumps and X fires. R2 still fires and B still drops a bomb. Top-down and side-scroll controls are unchanged.']
        ] },
"""

PATCHES = [
    # 1. Jump: pad Y (button 3) -> pad A (button 0).
    ("!!(pad && this._padConnected && pad.buttons[3] && pad.buttons[3].pressed));   // build 250: jump + gravity",
     "!!(pad && this._padConnected && pad.buttons[0] && pad.buttons[0].pressed));   // build 250: jump + gravity (261: pad A)"),
    # 2. Fire: pad A (button 0) -> pad X (button 2); R2 unchanged.
    #    `action` also turns on for pad A, so first-person fire reads the SPACE key itself.
    ("const fireHeld = (action && !_ml) || !!this._mouseFire || (pad && this._padConnected && ((pad.buttons[0] && pad.buttons[0].pressed) || (pad.buttons[7]",
     "const fireHeld = (k.has(' ') && !_ml) || !!this._mouseFire || (pad && this._padConnected && ((pad.buttons[2] && pad.buttons[2].pressed) || (pad.buttons[7]"),
    # 3. Room-mode hint in the editor.
    (r"Gamepad: left stick move, right stick turn, A/R2 fire.",
     r"Gamepad: left stick move, right stick turn, X/R2 fire, A jump."),
    # 4. Manual line about jumping.
    ("since the mouse fires; gamepad Y).", "since the mouse fires; gamepad A)."),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 261 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.5'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.5'")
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
