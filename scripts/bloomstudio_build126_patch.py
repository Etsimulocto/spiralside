"""Patch the spiralside.com BloomStudio bundle from build 125 to build 126: doors you can retarget.

The bug: the door panel only set the target for doors placed *after* you picked one, and clicking a
placed door just rotated it. A door placed before you chose a room was stuck on "Next room" forever,
so every door seemed to go to the same place. Travel itself was fine (two doors in one room, a door
in every room and round trips all work).

  * With the door brush, clicking a placed door selects it (it gets a purple outline). The panel
    reads THIS DOOR LEADS TO, and clicking a room sends that door there. The choice is also used for
    the next door you place. ROTATE and DESELECT buttons sit under the rooms.
  * A newly placed door is selected straight away, so you can fix its target in one click.
  * In the Map editor every door shows a small tag with where it goes ("-> Tunnel1", "next: Dungeon").
  * Two new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build126_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.17", "2.10.18"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "125", "126"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# Component methods
# ---------------------------------------------------------------------------------------------
DOOR_METHODS = r"""
  // ---- Retargetable doors (build 126) ----
  bsDoorAt(cx, cy) {
    // The placed door covering a cell in the room being edited (doors can be wider/taller than 1).
    return (this.state.entities || []).find(e => e.type === 'door' && cx >= e.cx && cx < e.cx + Math.max(1, e.w || 1) && cy >= e.cy && cy < e.cy + Math.max(1, e.h || 1)) || null;
  }
  bsSelDoor() {
    // The selected door, if it still exists in this room.
    const k = this.state.bsDoorSel;
    if (!k) return null;
    const [x, y] = k.split(',').map(Number);
    return (this.state.entities || []).find(e => e.type === 'door' && e.cx === x && e.cy === y) || null;
  }
  bsDoorLabel(to) {
    // Where a door goes, as a room name ("next: Dungeon" for the relative choices).
    const rooms = this.state.rooms || [];
    const r = rooms[this.resolveDoorTarget(to)] || {};
    const name = r.name || 'room';
    if (to === 'prev') return 'prev: ' + name;
    if (typeof to === 'number') return name;
    return 'next: ' + name;
  }
  bsPickDoorTarget(to) {
    // Clicking a room: retarget the selected door (if any) and use it for new doors too.
    const d = this.bsSelDoor();
    this.setState(s => ({ doorTarget: to, entities: d ? s.entities.map(e => (e.type === 'door' && e.cx === d.cx && e.cy === d.cy) ? Object.assign({}, e, { to }) : e) : s.entities }));
    setTimeout(() => this.saveState(), 0);
    this.log(d ? ('Door @ (' + d.cx + ', ' + d.cy + ') \u2192 ' + this.bsDoorLabel(to)) : ('New doors \u2192 ' + this.bsDoorLabel(to)), '#9a6bd0');
  }
  bsDoorTags(layers) {
    // Map editor: a small tag over every door saying where it goes; the selected door is outlined.
    if (this.state.activeTool !== 'Map') return;
    const sel = this.bsSelDoor();
    (this.state.entities || []).filter(e => e.type === 'door' && e.cx < this.state.cols && e.cy < this.state.rows).forEach((e, i) => {
      const isSel = sel && sel.cx === e.cx && sel.cy === e.cy;
      const w = Math.max(1, e.w || 1) * 32, hgt = Math.max(1, e.h || 1) * 32;
      if (isSel) layers.push(React.createElement('div', { key: 'bsdoorsel' + i, style: { position: 'absolute', left: 0, top: 0, width: w + 'px', height: hgt + 'px', boxSizing: 'border-box', transform: 'translate(' + (e.cx * 32) + 'px,' + (e.cy * 32) + 'px)', border: '2px solid #c9a6f0', borderRadius: '3px', boxShadow: '0 0 10px rgba(201,166,240,0.6)', pointerEvents: 'none', zIndex: 29 } }));
      layers.push(React.createElement('div', { key: 'bsdoortag' + i, style: { position: 'absolute', left: 0, top: 0, transform: 'translate(' + (e.cx * 32) + 'px,' + (e.cy * 32 - 13) + 'px)', maxWidth: Math.max(64, w) + 'px', padding: '1px 4px', borderRadius: '3px', background: isSel ? '#5b2a7d' : 'rgba(11,14,26,0.85)', border: '1px solid ' + (isSel ? '#c9a6f0' : '#5b2a7d'), color: '#e6d6ff', fontSize: '8px', lineHeight: '10px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', pointerEvents: 'none', zIndex: 30 } }, '\u2192 ' + this.bsDoorLabel(e.to)));
    });
  }
"""

# Door panel: a title and info line that follow the selection, plus ROTATE / DESELECT.
OLD_PANEL_TITLE = '<div style="font-size:8px;letter-spacing:2px;color:#9a6bd0;margin-bottom:9px">NEW DOOR LEADS TO</div>'
NEW_PANEL_TITLE = ('<div style="font-size:8px;letter-spacing:2px;color:#9a6bd0;margin-bottom:6px">{{ bsDoorTitle }}</div>\n'
                   '                <div style="font-size:8px;color:#8f93af;margin-bottom:9px;line-height:1.5">{{ bsDoorInfo }}</div>')
DOOR_BUTTONS = """
                <sc-if value="{{ bsDoorHasSel }}" hint-placeholder-val="{{ false }}">
                  <div style="display:flex;gap:6px;margin-top:8px">
                    <button onclick="{{ bsDoorRotate }}" title="Turn the selected door 90 degrees" style="flex:1;padding:6px;border:1px solid #2b3150;border-radius:3px;background:#20243b;color:#b6b0ca;font-size:9px;cursor:pointer;font-family:inherit">ROTATE</button>
                    <button onclick="{{ bsDoorDeselect }}" title="Stop editing this door; the rooms then only set new doors" style="flex:1;padding:6px;border:1px solid #2b3150;border-radius:3px;background:#20243b;color:#b6b0ca;font-size:9px;cursor:pointer;font-family:inherit">DESELECT</button>
                  </div>
                </sc-if>"""

# Two checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Doors (2.10.18): wide doors are found from any cell; tags name the real room.
      {
        const keep = this.state.entities;
        this.state.entities = [{ type: 'door', cx: 2, cy: 2, w: 2, h: 1, to: 0 }];
        ok('doors: a 2-wide door is found from its right cell', !!this.bsDoorAt(3, 2) && !this.bsDoorAt(4, 2), null);
        this.state.entities = keep;
        ok('doors: a numbered target is labelled with its room name', this.bsDoorLabel(0) === ((this.state.rooms || [])[0] || {}).name || !(this.state.rooms || []).length, this.bsDoorLabel(0));
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.18', color: '#9a6bd0', rows: [
          ['Retarget any door', 'With the door brush, click a placed door to select it, then click a room: that door now goes there. New doors are selected as you place them, so a wrong target is one click to fix.'],
          ['Door tags', 'In the Map editor every door shows where it leads, so you can check a whole room at a glance.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 126 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- New methods, inserted before an existing one. ---
    patch("  doorTargetLabel(to) {", DOOR_METHODS + "  doorTargetLabel(to) {")

    # --- Door brush on a placed door selects it (other brushes still rotate whatever is there). ---
    patch("    if (doLog && this.rotateEntityAt(cx, cy, type)) return;",
          "    if (doLog && type === 'door') {\n"
          "      const dx = this.bsDoorAt(cx, cy);\n"
          "      if (dx) { this.setState({ bsDoorSel: dx.cx + ',' + dx.cy }); this.log('Door @ (' + dx.cx + ', ' + dx.cy + ') selected \\u2192 ' + this.bsDoorLabel(dx.to) + ' \\u00b7 click a room to change it', '#9a6bd0'); return; }\n"
          "    }\n"
          "    if (doLog && this.rotateEntityAt(cx, cy, type)) return;")
    # A newly placed door becomes the selected one.
    patch("    if (type === 'door') extra = { to: this.state.doorTarget };",
          "    if (type === 'door') extra = { to: this.state.doorTarget };\n"
          "    if (type === 'door' && doLog) setTimeout(() => this.setState({ bsDoorSel: cx + ',' + cy }), 0);")
    # Switching rooms clears the selection.
    patch("    this.loadRoomData(rooms, idx);\n    this.log('Editing ' + rooms[idx].name",
          "    this.loadRoomData(rooms, idx);\n    this.setState({ bsDoorSel: null });\n    this.log('Editing ' + rooms[idx].name")

    # --- Room buttons: highlight the selected door's target; clicking retargets it. ---
    patch("      const sel = s.doorTarget === c.value;\n      return { label: c.label, onClick: () => { this.setState({ doorTarget: c.value }); this.log('New doors \u2192 ' + this.doorTargetLabel(c.value), '#9a6bd0'); },",
          "      const selDoor = this.bsSelDoor();\n"
          "      const sel = (selDoor ? (selDoor.to == null ? 'next' : selDoor.to) : s.doorTarget) === c.value;\n"
          "      return { label: c.label, onClick: () => this.bsPickDoorTarget(c.value),")

    # --- Panel title / info / buttons. ---
    patch(OLD_PANEL_TITLE, NEW_PANEL_TITLE)
    patch('                  <sc-for list="{{ doorTargetOptions }}" as="dt" hint-placeholder-count="4">\n'
          '                    <button onclick="{{ dt.onClick }}" style="{{ dt.style }}">{{ dt.label }}</button>\n'
          '                  </sc-for>\n'
          '                </div>',
          '                  <sc-for list="{{ doorTargetOptions }}" as="dt" hint-placeholder-count="4">\n'
          '                    <button onclick="{{ dt.onClick }}" style="{{ dt.style }}">{{ dt.label }}</button>\n'
          '                  </sc-for>\n'
          '                </div>' + DOOR_BUTTONS)
    patch('title="Applies to doors you place next. Existing doors keep their own target."',
          'title="Click a placed door with the door brush to select it, then click a room to change where it goes. The choice is also used for the next door you place."')
    patch("      doorTargetOptions,",
          "      doorTargetOptions,\n"
          "      bsDoorHasSel: !!this.bsSelDoor(),\n"
          "      bsDoorTitle: this.bsSelDoor() ? 'THIS DOOR LEADS TO' : 'NEW DOOR LEADS TO',\n"
          "      bsDoorInfo: this.bsSelDoor() ? ('Door @ (' + this.bsSelDoor().cx + ', ' + this.bsSelDoor().cy + ') \\u2192 ' + this.bsDoorLabel(this.bsSelDoor().to) + '. Click a room to send it somewhere else.') : 'Click a placed door to select it and change where it goes.',\n"
          "      bsDoorRotate: () => { const d = this.bsSelDoor(); if (d) this.rotateEntityAt(d.cx, d.cy, 'door'); },\n"
          "      bsDoorDeselect: () => this.setState({ bsDoorSel: null }),")

    # --- Door tags over the map in the editor. ---
    patch("        layers.push(React.createElement('div', { key: 'ent' + idx,",
          "        layers.push(React.createElement('div', { key: 'ent' + idx,")  # sanity: the editor entity layer exists
    start = app.index("        layers.push(React.createElement('div', { key: 'ent' + idx,")
    end = app.index("      });\n    }\n", start) + len("      });\n")
    app = app[:end] + "      this.bsDoorTags(layers);\n" + app[end:]

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.17'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.17'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 125 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 126 bundle")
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
