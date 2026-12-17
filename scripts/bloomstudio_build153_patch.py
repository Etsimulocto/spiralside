"""Patch the spiralside.com BloomStudio bundle from build 152 to build 153: the pause-menu MAP fills
its panel and scales, and its controls move to the top.

  * The map fills the MAP panel: a bigger panel (Menu editor > FREE > size it) means a bigger map.
    Long, wide, tall or huge rooms all fit whole (the room keeps its shape, no stretching), and
    the map is drawn at the size it's shown, so it stays sharp at any size.
  * ZOOM: - / FIT / + on the tab row. Zoomed in, the map scrolls (drag the bars or the wheel)
    and opens centred on you - handy in a 96-wide run or a 64-tall tower.
  * Everything sits above the map: ROOM / WORLD tabs + zoom, the mark buttons, the room name,
    and the legend. The "click to mark" tip moved into the map's hover text.
  * WORLD scales the same way.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build153_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.44", "2.10.45"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "152", "153"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The new MAP panel body (replaces build 152's bsMapPanel whole).
MAP_PANEL = r"""  bsMapFit(aspect, z) {
    // Shown size of the map: as big as the map area allows at this aspect (w / h), times the zoom.
    const m = this._bsMapWrap || { w: 260, h: 200 };
    const W = Math.max(60, m.w - 2), H = Math.max(60, m.h - 2);
    let w = Math.min(W, H * aspect), hh = w / aspect;
    return { w: Math.round(w * z), h: Math.round(hh * z), fitW: w, fitH: hh };
  }
  bsMapPanel(d, preview, textSt) {
    // The MAP panel body: controls on top, then the map filling the rest of the panel.
    const h = React.createElement, s = this.state, o = this.bsMapOpts(d);
    const tab = o.world ? (s.bsMapTab || 'room') : 'room';
    let ri = (s.bsMapRoom != null && (s.rooms || [])[s.bsMapRoom]) ? s.bsMapRoom : s.roomIndex;
    if (!this.bsMapSeen(ri, preview) && o.unvisited !== 'show') ri = s.roomIndex;
    const z = Math.max(1, Math.min(6, Number(s.bsMapZoom) || 1));
    const small = Object.assign({}, textSt, { margin: '0 0 5px', fontSize: '0.75em', opacity: 0.85 });
    const chip = (label, on, fn, tip, extra) => h('button', { key: label + (tip || ''), title: tip || '', onClick: e => { e.stopPropagation(); fn(); },
      style: Object.assign({ padding: '3px 7px', border: '1px solid currentColor', borderRadius: '3px', background: on ? 'rgba(255,255,255,0.16)' : 'transparent', color: 'inherit', opacity: on ? 1 : 0.6, cursor: 'pointer', fontFamily: 'inherit', fontSize: '0.75em', letterSpacing: '1px', lineHeight: 1.2 }, extra || {}) }, label);
    const zoomTo = v => this.setState({ bsMapZoom: Math.max(1, Math.min(6, Math.round(v * 4) / 4)) });
    const tabs = h('div', { key: 'tabs', style: { display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '6px', alignItems: 'center' } },
      o.world ? chip('ROOM', tab === 'room', () => this.setState({ bsMapTab: 'room' }), 'This room up close') : null,
      o.world ? chip('WORLD', tab === 'world', () => this.setState({ bsMapTab: 'world' }), 'Every room') : null,
      tab === 'room' && ri !== s.roomIndex ? chip('\u25c2 HERE', false, () => this.setState({ bsMapRoom: null }), 'Back to the room you\u2019re in') : null,
      h('span', { key: 'sp', style: { flex: 1 } }),
      chip('\u2212', false, () => zoomTo(z / 1.5), 'Zoom out'),
      chip(z > 1 ? Math.round(z * 100) + '%' : 'FIT', z === 1, () => zoomTo(1), 'Fit the whole map'),
      chip('+', false, () => zoomTo(z * 1.5), 'Zoom in'));
    // The map area: takes the rest of the panel (a fixed-height panel) or a height that suits
    // the map's shape (an AUTO-height panel). It never sizes itself from the canvas inside it.
    const wrapW = (this._bsMapWrap && this._bsMapWrap.w) || 260;
    const area = (aspect, canvas, key) => h('div', { key: 'wrap-' + key, ref: this.bsMenuMeasure('_bsMapWrap'),
      style: { flex: '1 1 0', minHeight: Math.round(Math.max(120, Math.min(420, wrapW / aspect))) + 'px', overflow: z > 1 ? 'auto' : 'hidden', position: 'relative',
        display: 'flex', alignItems: 'flex-start', justifyContent: z > 1 ? 'flex-start' : 'center', borderRadius: '3px' } }, canvas);
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const cvStyle = (F) => ({ display: 'block', flex: '0 0 auto', width: F.w + 'px', height: F.h + 'px', margin: z > 1 ? '0' : '0 auto', borderRadius: '3px', border: '1px solid rgba(255,255,255,0.15)', boxSizing: 'border-box' });
    // Zoomed in: open centred on you (once per room / zoom / tab).
    const centre = (el, fx, fy) => {
      const k = tab + ':' + ri + ':' + z, box = el && el.parentElement;
      if (!box || z <= 1 || this._bsMapCentred === k) return;
      this._bsMapCentred = k;
      box.scrollLeft = Math.max(0, fx * el.clientWidth - box.clientWidth / 2);
      box.scrollTop = Math.max(0, fy * el.clientHeight - box.clientHeight / 2);
    };
    if (tab === 'world') {
      const L = this.bsMapWorldLayout(o, preview), F = this.bsMapFit(L.cw / L.ch, z);
      L.cell = Math.max(24, Math.min(Math.floor(4096 / Math.max(L.cw, L.ch)), Math.round(F.w * dpr / L.cw)));
      const here = L.gp[s.roomIndex];
      const cv = h('canvas', { key: 'wm', width: L.cw * L.cell, height: L.ch * L.cell, role: 'img', 'aria-label': 'World map', title: 'Click a room to look at its map',
        style: Object.assign(cvStyle(F), { cursor: 'pointer' }),
        ref: el => { if (!el) return; this.bsMapDrawWorld(el, L, o, preview); if (here) centre(el, (here.c - L.c0 + 0.5) / L.cw, (here.r - L.r0 + 0.5) / L.ch); },
        onClick: e => {
          const b = e.currentTarget.getBoundingClientRect(), c = L.c0 + Math.floor((e.clientX - b.left) / b.width * L.cw), r = L.r0 + Math.floor((e.clientY - b.top) / b.height * L.ch);
          const i = L.gp.findIndex((p, k) => p && L.vis[k] && p.c === c && p.r === r);
          if (i < 0) return;
          if (!this.bsMapSeen(i, preview) && o.unvisited !== 'show') return;
          this.setState({ bsMapTab: 'room', bsMapRoom: i === s.roomIndex ? null : i });
        } });
      const seenN = (s.rooms || []).filter((r, i) => this.bsMapSeen(i, preview)).length;
      return h('div', { style: { flex: '1 1 auto', display: 'flex', flexDirection: 'column', minHeight: 0 } }, tabs,
        h('p', { key: 'info', style: Object.assign({}, small, { fontSize: '0.85em', opacity: 1 }) }, 'Rooms visited ' + seenN + ' / ' + (s.rooms || []).length + ' \u00b7 click a room to look'),
        area(L.cw / L.ch, cv, 'w'));
    }
    const R = this.bsMapRoomData(ri);
    if (!R || !R.cols) return h('p', { style: small }, 'No map here.');
    const F = this.bsMapFit(R.cols / R.rows, z);
    const S = Math.max(2, Math.min(48, Math.floor(4096 / Math.max(R.cols, R.rows)), Math.round(F.w * dpr / R.cols)));
    const markK = s.bsMapMark || 'star', canMark = o.marks && !preview;
    const p = ri === s.roomIndex ? ((this._bsDog && this.pet) ? this.pet : this.player) : null;
    const cv = h('canvas', { key: 'rm' + ri, width: R.cols * S, height: R.rows * S, role: 'img', 'aria-label': 'Map of ' + R.name,
      title: canMark ? 'Click to drop a mark \u00b7 click a mark to take it off' : R.name,
      style: Object.assign(cvStyle(F), { cursor: canMark ? 'crosshair' : 'default' }),
      ref: el => { if (!el) return; this.bsMapDrawRoom(el, ri, o, preview); centre(el, p ? (p.px + 16) / 32 / R.cols : 0.5, p ? (p.py + 16) / 32 / R.rows : 0.5); },
      onClick: canMark ? (e => { const b = e.currentTarget.getBoundingClientRect(); this.bsMapMarkAt(ri, Math.floor((e.clientX - b.left) / b.width * R.cols), Math.floor((e.clientY - b.top) / b.height * R.rows), markK); }) : undefined });
    const marksRow = o.marks ? h('div', { key: 'marks', style: { display: 'flex', flexWrap: 'wrap', gap: '3px', marginBottom: '6px', alignItems: 'center' } },
      this.BS_MAP_MARKS.map(m => chip(m[1], markK === m[0], () => this.setState({ bsMapMark: m[0] }), 'Mark with ' + m[1], { color: m[2], borderColor: m[2], minWidth: '24px' })),
      this.bsMapMarks(ri).length && !preview ? chip('CLEAR', false, () => { if (!window.confirm('Take every mark off this room\u2019s map?')) return; const C = this._collected || {}; const all = Object.assign({}, C.__marks || {}); delete all[ri]; C.__marks = all; this.forceUpdate(); }, 'Take every mark off this room', { marginLeft: 'auto' }) : null) : null;
    const seenTypes = {}, legend = [];
    if (o.things) this.bsMapThings(ri, o).forEach(t => { if (!seenTypes[t.n]) { seenTypes[t.n] = 1; legend.push(h('span', { key: t.n, style: { whiteSpace: 'nowrap' } }, h('b', { style: { color: t.c } }, t.g), ' ' + t.n)); } });
    const where = R.name + (ri === s.roomIndex ? ' \u00b7 you are here' : '') + ' \u00b7 ' + R.cols + '\u00d7' + R.rows;
    return h('div', { style: { flex: '1 1 auto', display: 'flex', flexDirection: 'column', minHeight: 0 } }, tabs, marksRow,
      h('p', { key: 'where', style: Object.assign({}, small, { fontSize: '0.85em', opacity: 1 }) }, where),
      legend.length ? h('p', { key: 'legend', style: Object.assign({}, small, { display: 'flex', flexWrap: 'wrap', gap: '2px 9px' }) }, legend) : null,
      area(R.cols / R.rows, cv, 'r' + ri));
  }
"""

# Self-test check (window.bloomHudTest()).
SELF_TEST = r"""      // Pause map scaling (2.10.45): fits any room shape inside the area, zoom multiplies.
      {
        const keep = this._bsMapWrap;
        this._bsMapWrap = { w: 402, h: 302 };
        const wide = this.bsMapFit(96 / 20, 1), tall = this.bsMapFit(24 / 64, 1), z2 = this.bsMapFit(96 / 20, 2);
        ok('pause map: a wide room fills the width, a tall room fills the height, zoom doubles it',
          wide.w === 400 && wide.h <= 300 && tall.h === 300 && tall.w <= 400 && z2.w === 800, [wide, tall, z2]);
        this._bsMapWrap = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.45', color: '#78a9ff', rows: [
          ['Pause map scales', 'The map fills the MAP panel: size the panel (Menu editor \u203a FREE) and the map grows with it. Long, wide, tall and huge rooms all fit whole and stay sharp.'],
          ['Pause map zoom', '\u2212 / FIT / + zooms the map; zoomed in, it scrolls and opens centred on you.'],
          ['Controls on top', 'Tabs, zoom, the mark buttons, the room name and the legend now sit above the map.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 153 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # Swap the whole bsMapPanel function (up to the next method) for the scaling version.
    a = app.index("  bsMapPanel(d, preview, textSt) {")
    b = app.index("  bsMapMenuOpts(d, btn) {", a)
    app = app[:a] + MAP_PANEL + app[b:]
    # The MAP section is a column, so the map can take the panel's remaining height.
    patch("      map: () => h('section', { key: 'map', style: panelStyle }, h2('MAP'),",
          "      map: () => h('section', { key: 'map', style: Object.assign({}, panelStyle, { display: 'flex', flexDirection: 'column' }) }, h2('MAP'),")

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.44'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.44'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 152 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 153 bundle")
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
