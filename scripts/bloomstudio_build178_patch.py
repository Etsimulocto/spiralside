"""Patch the spiralside.com BloomStudio bundle from build 177 to build 178: hookshot unstick + RESPAWN menu button.

  The bug: at the end of a hookshot pull the hero was only backed off ALONG the chain. If the hero sat
  beside the chain's line (next to a wall column), backing off never cleared the wall and the hero was
  left inside it.

  The fix + new button:
  * bsUnstick(): if the hero overlaps anything solid, search outward (4px steps, up to 3 tiles) for the
    nearest spot that is clear and move there. Runs at the end of every hookshot pull.
  * Pause menu: new RESPAWN action - sends the hero to this room's Spawn flag (the active one, else the
    first), else the last checkpoint, else the nearest open tile; then unsticks. Hearts are not refilled.
    Added to the default menu and, once, to existing menus (above BACK TO EDITOR / EDIT HUD). Can be
    removed or moved in Tool 13 Menu like any other button.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build178_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.69", "2.10.70"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "177", "178"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Unstick + RESPAWN (build 178) ----
  bsUnstick() {
    // If the hero overlaps a wall, move to the nearest clear spot (4px steps, up to 3 tiles out).
    const p = this.player;
    if (!p || !this.collides(p.px, p.py, true)) return false;
    const maxX = (this.state.cols - 1) * 32, maxY = (this.state.rows - 1) * 32;
    for (let r = 4; r <= 96; r += 4) {
      let best = null, bd = 1e9;
      for (let dx = -r; dx <= r; dx += 4) for (let dy = -r; dy <= r; dy += 4) {
        if (Math.max(Math.abs(dx), Math.abs(dy)) !== r) continue;   // only the ring at this distance
        const x = p.px + dx, y = p.py + dy;
        if (x < 0 || y < 0 || x > maxX || y > maxY || this.collides(x, y, true)) continue;
        const d = dx * dx + dy * dy;
        if (d < bd) { bd = d; best = [x, y]; }
      }
      if (best) { p.px = best[0]; p.py = best[1]; return true; }
    }
    return false;
  }
  bsRespawnHere() {
    // Pause menu RESPAWN: back to this room's Spawn flag (or checkpoint / open tile). No heal.
    if (!this.player) return;
    const cols = this.state.cols, rows = this.state.rows, sp = (this.runSpawns || []).filter(s => s.cx < cols && s.cy < rows);
    const s0 = sp.find(s => s.active) || sp[0];
    let to = s0 ? { cx: s0.cx, cy: s0.cy } : null;
    if (!to && this._checkpoint && this._checkpoint.cx < cols && this._checkpoint.cy < rows) to = this._checkpoint;
    if (to) { this.player.px = to.cx * 32; this.player.py = to.cy * 32; }
    else { const f = this.findSpawn(this.state.mapTiles, cols, rows, this.runDoors); this.player.px = f.px; this.player.py = f.py; }
    if (this._hook) this.clearHook();
    this._vy = 0; this._jumping = false; this._launch = null; this._spider = false;
    this.bsUnstick();
    this._invulnUntil = Math.max(this._invulnUntil || 0, performance.now() + 1000);
    this.sfx('key');
    this.log('Respawned at ' + (s0 ? 'the Spawn flag' : to ? 'the checkpoint' : 'an open tile') + ' \u2691', '#59e391');
  }
  bsMenuMigrate() {
    // One time (menu design v3): add RESPAWN above the editor-only buttons of an existing menu.
    const d = this.state.menuDesign;
    if (!d || typeof d !== 'object' || (d.v || 0) >= 3 || !Array.isArray(d.items)) return;
    const items = d.items.slice();
    if (!items.some(x => x && x.action === 'respawn')) {
      let at = items.findIndex(x => x && (x.action === 'hud-edit' || x.action === 'quit'));
      if (at < 0) at = items.length;
      items.splice(at, 0, { id: 'mr' + Date.now().toString(36), label: 'RESPAWN', action: 'respawn', on: true });
    }
    const nd = Object.assign({}, d, { v: 3, items: items });
    this.state.menuDesign = nd;
    this.setState({ menuDesign: nd });
    setTimeout(() => this.saveState(), 0);
  }
  bsMenuDesign() {"""

SELF_TEST = r"""      // Build 178: unstick finds the nearest clear spot; RESPAWN is a menu action in the default menu.
      {
        const keep = { p: this.player, t: this.state.mapTiles, c: this.state.cols, r: this.state.rows, run: this.state.running };
        let r = [];
        try {
          this.state.cols = 5; this.state.rows = 3; this.state.mapTiles = [3, 3, 1, 1, 1, 3, 3, 1, 1, 1, 3, 3, 1, 1, 1];
          this.player = { px: 40, py: 32, facing: 1 };
          r.push(this.collides(40, 32, true), this.bsUnstick(), !this.collides(this.player.px, this.player.py, true), this.player.px === 64);
          r.push(!!this.BS_MENU_ACTIONS.respawn, this.bsMenuDefault().items.some(i => i.action === 'respawn'));
        } finally { this.player = keep.p; this.state.mapTiles = keep.t; this.state.cols = keep.c; this.state.rows = keep.r; }
        ok('unstick: hero in a wall moves to the nearest clear spot; RESPAWN in the menu', JSON.stringify(r) === '[true,true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.70', color: '#59e391', rows: [
          ['Fix: hookshot into walls', 'A hookshot pull can no longer leave you inside a wall \u2014 if you\u2019d end up overlapping one, you\u2019re moved to the nearest clear spot.'],
          ['RESPAWN button', 'The pause menu has RESPAWN: stuck? It sends you to this room\u2019s Spawn flag (no heal). Move or remove it in Tool 13 Menu.']
        ] },
"""

PATCHES = [
    ("  bsMenuDesign() {", CODE),
    # Hookshot: unstick at the end of the pull.
    ("        this._invulnUntil = Math.max(this._invulnUntil || 0, t + 250); this.clearHook(); return;",
     "        this.bsUnstick();\n        this._invulnUntil = Math.max(this._invulnUntil || 0, t + 250); this.clearHook(); return;"),
    # Menu action.
    ("    'hud-edit': { label: 'EDIT HUD', tip: 'Editor only: edit the HUD while playing' },",
     "    respawn: { label: 'RESPAWN', tip: 'Stuck? Back to this room\u2019s Spawn flag (no heal)' },\n    'hud-edit': { label: 'EDIT HUD', tip: 'Editor only: edit the HUD while playing' },"),
    ("    else if (action === 'restart') { this.restartRoom(); this.setState({ paused: false }); }\n",
     "    else if (action === 'restart') { this.restartRoom(); this.setState({ paused: false }); }\n"
     "    else if (action === 'respawn') { this.bsRespawnHere(); if (this.state.paused) this.togglePause(); }\n"),
    # Default menu has it; existing menus get it once (design v3).
    ("        { id: 'm4', label: 'EDIT HUD', action: 'hud-edit', on: true },\n        { id: 'm5', label: 'BACK TO EDITOR', action: 'quit', on: true }\n      ],",
     "        { id: 'm6', label: 'RESPAWN', action: 'respawn', on: true },\n        { id: 'm4', label: 'EDIT HUD', action: 'hud-edit', on: true },\n        { id: 'm5', label: 'BACK TO EDITOR', action: 'quit', on: true }\n      ],"),
    # The old self-test's expected default list now includes RESPAWN.
    ("this.PAUSE_MENU.map(m => m.action).join(',') === 'resume,dog,fullscreen,hud-edit,quit'", "this.PAUSE_MENU.map(m => m.action).join(',') === 'resume,dog,fullscreen,respawn,hud-edit,quit'"),
    ("    return { v: 2, title: '', layout: 'ro", "    return { v: 3, title: '', layout: 'ro"),
    ("  startPlay() {\n    this.bsLoadoutSnap();", "  startPlay() {\n    this.bsMenuMigrate();\n    this.bsLoadoutSnap();"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 178 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.69'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.69'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 177 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 178 bundle")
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
