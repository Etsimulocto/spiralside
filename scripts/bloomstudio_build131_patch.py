"""Patch the spiralside.com BloomStudio bundle from build 130 to build 131: play as the dog.

The dog (sidekick) was only playable by a second player (IJKL keys or a second gamepad).

  * Pause menu -> SWITCH TO DOG: your normal controls (WASD / arrows / gamepad 1) now move the dog;
    jump jumps, attack (F / gamepad X / RT) pounces, Shift sprints. The hero stays where it was.
  * Pause menu -> SWITCH TO HERO hands control back. Going through a door switches back too
    (the hero is the one who travels). Not available in first-person rooms.
  * The camera follows whoever you're playing.
  * If the sidekick is off, switching turns it on for this run.
  * One new self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build131_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.22", "2.10.23"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "130", "131"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Switching method.
DOG_METHODS = r"""
  // ---- Play as the dog (build 131) ----
  bsToggleDog() {
    // Hand control between the hero and the dog. The hero waits in place while you're the dog.
    if (!this.state.running) return;
    this.keys.clear();
    if (this._bsDog) {
      this._bsDog = false;
      this.log('Back to the hero', '#a9713f');
      this.forceUpdate();
      return;
    }
    if (this.roomModeAt(this.state.roomIndex) === 'raycast') { this.log('The dog can\u2019t be played in first-person rooms.', '#ff9d5c'); return; }
    if (!this.pet) { this._petOff = false; this._petForced = true; this.spawnPet(); }
    if (!this.pet) { this.log('No dog in this game yet.', '#ff9d5c'); return; }
    this._bsDog = true;
    this.log('Playing as the dog \u00b7 move with your normal controls \u00b7 attack = pounce \u00b7 menu \u2192 SWITCH TO HERO to go back', '#a9713f');
    this.forceUpdate();
  }
"""

# Dog reads the main controls while you're playing it (added to stepPet's input).
DOG_INPUT = r"""    if (this._bsDog) {
      // Playing as the dog: the main keys and gamepad 1 drive it (the hero gets no input).
      if (kk.has('a') || kk.has('arrowleft')) dx -= 1;
      if (kk.has('d') || kk.has('arrowright')) dx += 1;
      if (kk.has('w') || kk.has('arrowup')) dy -= 1;
      if (kk.has('s') || kk.has('arrowdown')) dy += 1;
      if (kk.has(' ') || kk.has('z')) jump = true;
      if (kk.has('f') || this._mouseFire) pounce = true;
      if (kk.has('shift')) sprint = true;
      const p1 = this._padConnected ? this.padSlot(0) : null;
      if (p1) {
        const ax1 = this.padAxis(p1, 0), ay1 = this.padAxis(p1, 1), DZ1 = 0.4;
        if (Math.abs(ax1) > DZ1) dx += (ax1 - Math.sign(ax1) * DZ1) / (1 - DZ1);
        if (Math.abs(ay1) > DZ1) dy += (ay1 - Math.sign(ay1) * DZ1) / (1 - DZ1);
        const b1 = p1.buttons;
        if (b1[12] && b1[12].pressed) dy -= 1;
        if (b1[13] && b1[13].pressed) dy += 1;
        if (b1[14] && b1[14].pressed) dx -= 1;
        if (b1[15] && b1[15].pressed) dx += 1;
        jump = jump || !!(b1[0] && b1[0].pressed);
        sprint = sprint || !!(b1[10] && b1[10].pressed) || !!(b1[6] && b1[6].value > 0.4);
        pounce = pounce || !!(b1[2] && b1[2].pressed) || !!(b1[7] && (b1[7].pressed || b1[7].value > 0.5));
      }
    }
"""

# One check added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Play as the dog (2.10.23): the pause menu offers the switch.
      ok('dog: the pause menu has SWITCH CHARACTER', this.PAUSE_MENU.some(m => m.action === 'dog'), this.PAUSE_MENU.map(m => m.action));
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.23', color: '#a9713f', rows: [
          ['Play as the dog', 'Pause \u2192 SWITCH TO DOG: your normal controls move the dog (attack = pounce) while the hero waits. SWITCH TO HERO hands control back; doors switch back too. The camera follows whoever you play.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 131 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch("  stepPet(dt, t) {", DOG_METHODS + "  stepPet(dt, t) {")
    # The dog reads the main controls while you're playing it.
    patch("    if (kk.has(';')) sprint = true;\n", "    if (kk.has(';')) sprint = true;\n" + DOG_INPUT)
    # The hero gets no movement/action input while you're the dog (pause still works: it's read earlier).
    patch("const k = this._hook ? new Set() : this.keys;", "const k = (this._hook || this._bsDog) ? new Set() : this.keys;")
    patch("      let pause = false;\n      const pad = this.padSlot(0);", "      let pause = false;\n      const pad = this._bsDog ? null : this.padSlot(0);")
    # Camera follows whoever you're playing.
    patch("const p = this.player || { px: 0, py: 0 };", "const p = (this._bsDog && this.pet) ? this.pet : (this.player || { px: 0, py: 0 });")
    # Pause menu entry, with a label that says where it goes.
    patch("{ label: 'RESUME', action: 'resume' }, ", "{ label: 'RESUME', action: 'resume' }, { label: 'SWITCH CHARACTER', action: 'dog' }, ")
    patch("        if (m.action === 'fullscreen') m = { label: document.fullscreenElement ? 'EXIT FULLSCREEN' : 'FULLSCREEN', action: 'fullscreen' };",
          "        if (m.action === 'fullscreen') m = { label: document.fullscreenElement ? 'EXIT FULLSCREEN' : 'FULLSCREEN', action: 'fullscreen' };\n"
          "        if (m.action === 'dog') m = { label: this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO DOG', action: 'dog' };")
    patch("    if (action === 'resume') this.togglePause();",
          "    if (action === 'dog') { this.bsToggleDog(); if (this.state.paused) this.togglePause(); return; }\n"
          "    if (action === 'resume') this.togglePause();")
    # Doors, new runs and stopping all hand control back to the hero.
    patch("  enterRoom(idx) {\n    const rooms = this.state.rooms;", "  enterRoom(idx) {\n    this._bsDog = false;\n    const rooms = this.state.rooms;")
    patch("  startPlay() {\n    this.hudBackfillChrome();", "  startPlay() {\n    this._bsDog = false;\n    this.hudBackfillChrome();")
    patch("  stopPlay() {", "  stopPlay() {\n    this._bsDog = false;")

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.22'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.22'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 130 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 131 bundle")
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
