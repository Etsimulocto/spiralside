"""Patch the spiralside.com BloomStudio bundle from build 250 to build 251: first-person HAZARD FLOORS + LIFTS.

  Hazard floors: in a first-person room, standing on a floor look marked HURTS costs a heart (once a
  second, Doom nukage style). Looks are marked per room in FPS . ROOM LOOK > PAINT FLOOR > HURTS TO STAND ON.
  Lava / nukage / acid / slime / magma looks hurt by default (by name). Jumping over or standing on a
  ledge above it is safe; the Heat Suit power protects. Room key rayHurt = { look src: true|false }.

  Lifts: the FLOOR HEIGHT brush gets a LIFT switch. Lift cells rest at the lowest floor next to them and,
  when the hero stands on one, the whole connected lift rises to its painted height (carrying the hero
  and anything on it), waits, and lowers 2.5 s after the hero steps off. Room key rayLift = 1 per lift cell.
  Lift heights are a live overlay on the room's floor heights (bsRayFH), so drawing, collisions,
  monsters and items all follow it. Badges on the map show a double arrow on lift cells.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build251_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.26.0", "2.27.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "250", "251"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: default hazards by name + per-room override, the keys are carried, the lift overlay rests low.
SELF_TEST = r"""      // Build 251: first-person hazard floors and lifts.
      {
        let r = [];
        r.push(this.bsRayHurtOn({}, 'mat:LAVA') === true, this.bsRayHurtOn({}, 'mat:STONE') === false, this.bsRayHurtOn({ rayHurt: { 'mat:LAVA': false } }, 'mat:LAVA') === false, this.bsRayHurtOn({ rayHurt: { 'mat:STONE': true } }, 'mat:STONE') === true, this.bsRayHurtOn({}, 'mat:LAVA', true) === false);
        r.push(Component.ROOM_XKEYS.indexOf('rayHurt') >= 0, Component.ROOM_XKEYS.indexOf('rayLift') >= 0, typeof this.bsRayHurtUI() === 'object');
        const n = this.state.cols * this.state.rows, base = new Float32Array(n), lift = new Array(n).fill(0);
        base[1] = 2; lift[1] = 1;
        const keep = this._rayLifts; this._rayLifts = null;
        try {
          const room = { rayLift: lift }, out = this.bsRayLiftF(room, base);
          r.push(!!out && out[1] === 0 && this._rayLifts.groups.length === 1 && this._rayLifts.groups[0].top === 2);
        } finally { this._rayLifts = keep; }
        ok('first-person hazard floors and lifts', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.27.0', color: '#d85cff', rows: [
          ['Hazard floors', 'First-person rooms: painted lava, nukage, acid and slime cells now hurt (a heart a second) while you stand in them; a room\u2019s own floor look stays safe unless you switch it on. Choose which looks hurt per room in FPS \u00b7 ROOM LOOK \u203a PAINT FLOOR \u203a HURTS TO STAND ON. Jump over them; the Heat Suit protects.'],
          ['Lifts', 'FLOOR HEIGHT \u203a \u21d5 LIFT: paint lift cells at the height they should rise to. A lift rests at the floor beside it, rises when you step on, carries you (and monsters) up, and comes back down after you step off.']
        ] },
"""

# ---------------------------------------------------------------------------------------------
# New methods (placed just before bsRaySetRoom).
# ---------------------------------------------------------------------------------------------
NEW_METHODS = r"""  // ---- Build 251: hazard floors + lifts ----
  bsRayHurtOn(room, src, isBase) {
    // Does standing on this floor look hurt in this room? Per-room choice first; else painted lava / nukage / acid /
    // slime / magma cells hurt by name, while the room's own floor look is safe unless switched on (a whole room of nukage is a theme, not a trap).
    const o = (room && room.rayHurt) || {};
    if (src && Object.prototype.hasOwnProperty.call(o, src)) return !!o[src];
    if (!src || src === 'color' || isBase) return false;
    const nm = (src.indexOf('fl:') === 0 ? this.bsRayLookName(src) : src) || '';
    return /lava|nukage|acid|slime|magma/i.test(nm);
  }
  bsRayFloorSrc(room, i) {
    // The floor look of a cell: painted look, else the room's floor look.
    const P = room.rayPaint || {}, a = P.floor, v = a && a[i];
    if (v && P.looks && P.looks[v - 1]) return P.looks[v - 1];
    return room.rayFloorLook || '';
  }
  bsRayHazardStep(t) {
    // A heart a second while the hero stands on a floor that hurts (not while in the air or on a ledge above it).
    const p = this.player; if (!p || t < (this._invulnUntil || 0)) return;
    const room = (this.state.rooms || [])[this.state.roomIndex] || {};
    const cols = this.state.cols, cx = Math.floor((p.px + 16) / 32), cy = Math.floor((p.py + 16) / 32);
    if (cx < 0 || cy < 0 || cx >= cols || cy >= this.state.rows) return;
    const i = cy * cols + cx, src = this.bsRayFloorSrc(room, i), PF = (room.rayPaint || {}).floor;
    if (!this.bsRayHurtOn(room, src, !(PF && PF[i]))) return;
    const F = this.bsRayFH(room), fz = F ? this.bsRayHClamp(F[i] || 0, this.bsRayHeight(room)) : 0;
    if ((p.z || 0) > fz + 0.08) return;                     // in the air / jumping across
    if (this.bsHasPow && this.bsHasPow('heatSuit')) return;  // heat suit
    this.hp -= 1; this._invulnUntil = t + 1000; this._flashUntil = t + 160; this.updateHud(); this.sfx('hit');
    if (this.hp <= 0) { this.respawnOrGameOver(); return; }
    this.log('Burned by ' + this.bsRayLookName(src).toLowerCase() + '! \u00b7 ' + this.hpText(this.hp) + ' hearts left.', '#ff6f91');
  }
  bsRayHurtUI() {
    // HURTS TO STAND ON: one chip per floor look used in this room.
    const h = React.createElement, s = this.state, r = (s.rooms || [])[s.roomIndex] || {}, P = r.rayPaint || {};
    const used = [];
    if (r.rayFloorLook && r.rayFloorLook !== 'color') used.push(r.rayFloorLook);
    (P.looks || []).forEach((q, k) => { if (q && used.indexOf(q) < 0 && (P.floor || []).indexOf(k + 1) >= 0) used.push(q); });
    return h('div', { 'data-ray-hurt': '1', 'data-secskip': '1', style: { marginTop: '8px' } },
      h('div', { 'data-secskip': '1', title: 'Standing on these floors costs a heart a second in this room. Lava, nukage, acid and slime hurt unless you switch them off.', style: { fontSize: '7px', letterSpacing: '1px', color: '#ff6f91', marginBottom: '5px', cursor: 'help' } }, 'HURTS TO STAND ON'),
      used.length ? h('div', { 'data-secskip': '1', style: { display: 'flex', flexWrap: 'wrap', gap: '4px' } }, used.map(q => {
        const hot = this.bsRayHurtOn(r, q, q === r.rayFloorLook && (P.looks || []).indexOf(q) < 0);
        return h('button', { key: q, type: 'button', title: hot ? 'Hurts \u2014 click to make it safe' : 'Safe \u2014 click to make it hurt',
          onClick: () => { const o = Object.assign({}, r.rayHurt || {}); o[q] = !hot; this.bsRaySetRoom('rayHurt', o); this.log(this.bsRayLookName(q) + (hot ? ' is safe now' : ' hurts now'), '#ff6f91'); },
          style: { padding: '4px 6px', borderRadius: '3px', cursor: 'pointer', fontSize: '8px', fontFamily: 'inherit', border: '1px solid ' + (hot ? '#ff6f91' : '#2b3150'), background: hot ? 'rgba(255,111,145,0.16)' : '#20243b', color: hot ? '#ff9db3' : '#8f93af' } },
          (hot ? '\u26a0 ' : '\u2713 ') + this.bsRayLookName(q));
      })) : h('div', { 'data-secskip': '1', style: { fontSize: '7px', color: '#5b6079' } }, 'Pick a floor look or paint some cells first.'));
  }
  bsRayLiftF(room, base) {
    // Live floor heights with lifts applied (lift cells at their current height). Groups rebuild when the map changes.
    const cols = this.state.cols, rows = this.state.rows, n = cols * rows, LA = room.rayLift;
    let L = this._rayLifts;
    if (!L || L.src !== LA || L.base !== base || L.n !== n) {
      const T = this.state.mapTiles || [], seen = new Uint8Array(n), groups = [];
      const isLift = (i) => !!(LA && LA[i]) && T[i] !== 2 && T[i] !== 3;
      for (let i0 = 0; i0 < n; i0++) {
        if (seen[i0] || !isLift(i0)) continue;
        const cells = [], st = [i0]; seen[i0] = 1;
        while (st.length) {
          const i = st.pop(); cells.push(i);
          const x = i % cols, y = (i / cols) | 0;
          [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].forEach(([nx, ny]) => {
            if (nx < 0 || ny < 0 || nx >= cols || ny >= rows) return;
            const j = ny * cols + nx; if (!seen[j] && isLift(j)) { seen[j] = 1; st.push(j); }
          });
        }
        let top = -9, low = 9, nb = 0;
        cells.forEach(i => {
          top = Math.max(top, base[i] || 0);
          const x = i % cols, y = (i / cols) | 0;
          [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]].forEach(([nx, ny]) => {
            if (nx < 0 || ny < 0 || nx >= cols || ny >= rows) return;
            const j = ny * cols + nx; if (isLift(j) || T[j] === 2 || T[j] === 3) return;
            low = Math.min(low, base[j] || 0); nb++;
          });
        });
        if (!nb) low = 0;
        if (low > top) { const q = low; low = top; top = q; }
        groups.push({ cells: cells, top: top, low: low, cur: low, st: 'low', w: 0 });
      }
      L = this._rayLifts = { src: LA, base: base, n: n, groups: groups, out: Float32Array.from(base) };
      groups.forEach(g => g.cells.forEach(i => { L.out[i] = g.cur; }));
    }
    return L.out;
  }
  bsRayLiftStep(dt) {
    // Run the lifts: rise when the hero stands on one, wait, lower 2.5 s after the hero steps off.
    const room = (this.state.rooms || [])[this.state.roomIndex] || {};
    if (!Array.isArray(room.rayLift)) return;
    if (!this.bsRayFH(room)) return;                     // builds / refreshes the groups
    const L = this._rayLifts, p = this.player; if (!L || !p) return;
    const cols = this.state.cols, pi = Math.floor((p.py + 16) / 32) * cols + Math.floor((p.px + 16) / 32), SP = 1.6;
    L.groups.forEach(g => {
      const on = g.cells.indexOf(pi) >= 0 && (p.z || 0) <= g.cur + 0.12;
      if (g.st === 'low') { g.w = on ? g.w + dt : 0; if (g.w > 0.35) { g.st = 'up'; g.w = 0; try { this.sfx('zap'); } catch (e) {} } }
      else if (g.st === 'up') { g.cur = Math.min(g.top, g.cur + SP * dt); if (g.cur >= g.top) { g.st = 'top'; g.w = 0; } }
      else if (g.st === 'top') { g.w = on ? 0 : g.w + dt; if (g.w > 2.5) { g.st = 'down'; try { this.sfx('zap'); } catch (e) {} } }
      else if (g.st === 'down') { g.cur = Math.max(g.low, g.cur - SP * dt); if (g.cur <= g.low) { g.st = 'low'; g.w = 0; } }
      g.cells.forEach(i => { L.out[i] = g.cur; });
    });
  }
"""

PATCHES = [
    # 1. Room keys travel through .bloom.json.
    ("'rayFloorH','musicMode'", "'rayFloorH','rayHurt','rayLift','musicMode'"),
    # 2. bsRayFH returns the live (lift) heights while playing; the old body becomes bsRayFHBase.
    ("  bsRayFH(room) {\n",
     "  bsRayFH(room) {\n"
     "    // build 251: while playing, lifts ride on top of the painted heights\n"
     "    const _b = this.bsRayFHBase(room);\n"
     "    return (_b && this.state.running && room && Array.isArray(room.rayLift)) ? this.bsRayLiftF(room, _b) : _b;\n"
     "  }\n"
     "  bsRayFHBase(room) {\n"),
    # 3. Per frame in first-person: lifts move before the hero's height step, hazards after it.
    ("        this.bsRayZStep(dt, k.has('j')",
     "        this.bsRayLiftStep(dt);   // build 251\n"
     "        this.bsRayZStep(dt, k.has('j')"),
    ("        const fireHeld = (action && !_ml) || !!this._mouseFire",
     "        this.bsRayHazardStep(t);   // build 251: lava / nukage\n"
     "        const fireHeld = (action && !_ml) || !!this._mouseFire"),
    # 4. Height brush: LIFT switch marks the painted cells as lift cells.
    ("      if ((arr[i] || 0) === v) return null;\n      arr[i] = v;\n      if (arr.every(x => !x)) delete r.rayFloorH; else r.rayFloorH = arr;\n",
     "      const LA = (Array.isArray(r.rayLift) && r.rayLift.length === n) ? r.rayLift.slice() : new Array(n).fill(0), lift = (!!st.rayLiftMode && !!v) ? 1 : 0;   // build 251\n"
     "      if ((arr[i] || 0) === v && (LA[i] || 0) === lift) return null;\n      arr[i] = v; LA[i] = lift;\n"
     "      if (arr.every(x => !x)) delete r.rayFloorH; else r.rayFloorH = arr;\n"
     "      if (LA.every(x => !x)) delete r.rayLift; else r.rayLift = LA;\n"),
    ("    if (doLog) this.log('Floor height ' + this.bsRayHLabel(v) + ' @ ' + this.coord(i, this.state.cols), '#59e391');",
     "    if (doLog) this.log((this.state.rayLiftMode && v ? 'Lift up to ' : 'Floor height ') + this.bsRayHLabel(v) + ' @ ' + this.coord(i, this.state.cols), '#59e391');"),
    # 5. Map badges: a double arrow on lift cells.
    ("    const active = s.brushKind === 'rayheight';\n",
     "    const active = s.brushKind === 'rayheight', LF = (Array.isArray(r.rayLift) && r.rayLift.length === n) ? r.rayLift : null;   // build 251\n"),
    ("}, this.bsRayHLabel(v)));", "}, (LF && LF[i] ? '\\u21d5' : '') + this.bsRayHLabel(v)));"),
    # 6. LIFT switch under the FLOOR HEIGHT title; CLEAR ALL also clears lifts.
    (r"'FLOOR HEIGHT' + (on ? ' \u00b7 BRUSH ON' : '')),",
     r"'FLOOR HEIGHT' + (on ? ' \u00b7 BRUSH ON' : '')),"
     "\n      h('button', { 'data-secskip': '1', type: 'button', title: 'When on, cells you paint become a LIFT: it rests at the floor next to it and rises to the painted height when the hero steps on.', onClick: () => { const nv = !s.rayLiftMode; this.setState({ rayLiftMode: nv, brushKind: 'rayheight' }); this.log(nv ? 'LIFT on \\u2014 paint lift cells at the height they rise to' : 'LIFT off \\u2014 painting plain heights', A); },\n"
     "        style: { width: '100%', marginBottom: '6px', padding: '5px', borderRadius: '3px', cursor: 'pointer', fontSize: '8px', letterSpacing: '1px', fontFamily: 'inherit', border: '1px solid ' + (s.rayLiftMode ? '#37d0ff' : '#2b3150'), background: s.rayLiftMode ? 'rgba(55,208,255,0.14)' : '#20243b', color: s.rayLiftMode ? '#8fe0ff' : '#8f93af' } }, '\\u21d5 LIFT ' + (s.rayLiftMode ? 'ON \\u00b7 painting lifts' : 'OFF')),"),
    ("onClick: () => { this.bsRaySetRoom('rayFloorH', null);",
     "onClick: () => { this.bsRaySetRoom('rayFloorH', null); this.bsRaySetRoom('rayLift', null);"),
    # 7. HURTS TO STAND ON chips above the CLEAR PAINTED button.
    ("      h('button', { type: 'button', onClick: () => this.bsRayPaintClear(layer),",
     "      this.bsRayHurtUI(),   // build 251\n"
     "      h('button', { type: 'button', onClick: () => this.bsRayPaintClear(layer),"),
    # 8. New methods.
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 251 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.26.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.26.0'")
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
