"""Patch the spiralside.com BloomStudio bundle from build 139 to build 140: FREE layout for the pause
menu, so every panel can be moved and sized.

  * PANELS: a third layout, FREE, next to SIDE BY SIDE and STACKED. Switching to FREE starts from
    the current arrangement (nothing jumps).
  * In FREE, each panel (Map, Menu, Equipment, Stats) and the PICTURE has X / Y / W / H sliders
    under its name in PANELS. H = AUTO grows with the content; a set height scrolls when the list
    is longer (long Equipment / Stats lists).
  * In the Menu preview: drag a panel to move it, drag its corner handle to size it
    (snaps to 4px). The selected panel shows a dashed outline and its size.
  * MENU SIZE / FIT SCREEN still scale the whole layout to the player's screen.
  * Root-cause fix for build 138's Menu crash: older menus get STATS added in the editor, but edits
    were applied to the saved list without it, so the STATS row's arrows could write an empty slot.
    Edits now use the same list the editor shows.
  * Two new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build140_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.31", "2.10.32"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "139", "140"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

PATCHES = [
    # --- bsMenuEdit: optional no-save (drags), and the same panel list the editor shows. ---
    ("  bsMenuEdit(fn) {", "  bsMenuEdit(fn, noSave) {"),
    ("      if (Array.isArray(cur.panels)) cur.panels = cur.panels.filter(x => x && x.id);\n"
     "      const next = fn(cur) || cur;\n"
     "      return { menuDesign: next };\n"
     "    });\n"
     "    setTimeout(() => this.saveState(), 0);",
     "      if (Array.isArray(cur.panels)) cur.panels = cur.panels.filter(x => x && x.id);\n"
     "      // Same list the editor shows (older menus gain STATS), so row indexes always match.\n"
     "      if (!Array.isArray(cur.panels) || !cur.panels.length) cur.panels = this.bsMenuDefault().panels;\n"
     "      if (!cur.panels.some(x => x.id === 'stats')) cur.panels.push({ id: 'stats', on: true });\n"
     "      const next = fn(cur) || cur;\n"
     "      return { menuDesign: next };\n"
     "    });\n"
     "    if (!noSave) setTimeout(() => this.saveState(), 0);"),
    # --- FREE layout replaces the arranged block when chosen. ---
    ("    return h('div', { className: 'bs-overlay', 'data-nozoom': '1', 'data-nosec': '1', ref: preview ? null : this.bsMenuMeasure('_bsMenuOv'),\n"
     "      style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, wrap);",
     "    if (preview) this._bsMenuKPrev = k;\n"
     "    const content = d.layout === 'free' ? this.bsMenuFreeStage(d, preview, blocks, shown, k, ref, turn, enter) : wrap;\n"
     "    return h('div', { className: 'bs-overlay', 'data-nozoom': '1', 'data-nosec': '1', ref: preview ? null : this.bsMenuMeasure('_bsMenuOv'),\n"
     "      style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, content);"),
    # --- Inspector: FREE layout button (fills positions from the current arrangement). ---
    ("    const layoutBtn = (id, label) => btn(label, () => this.bsMenuEdit(dd => { dd.layout = id; }),",
     "    const layoutBtn = (id, label) => btn(label, () => this.bsMenuEdit(dd => { if (id === 'free') this.bsMenuFreeFill(dd); dd.layout = id; }),"),
    ("layoutBtn('row', 'SIDE BY SIDE'), layoutBtn('stack', 'STACKED')),",
     "layoutBtn('row', 'SIDE BY SIDE'), layoutBtn('stack', 'STACKED'), layoutBtn('free', 'FREE')),\n"
     "      d.layout === 'free' ? h('div', { style: Object.assign({ marginTop: '6px' }, small) }, 'FREE: drag panels in the preview to move them, drag the corner \\u25e2 to size them, or use X / Y / W / H. H = AUTO grows with the content; a set height scrolls.') : null,\n"
     "      d.layout === 'free' && this.bsMenuImg('picture', d) ? h('div', { key: 'picfree', style: { marginTop: '6px' } }, h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: '#f7f3ff' } }, 'PICTURE'), this.bsMenuFreeCtl(d, 'picture')) : null,"),
    # --- Inspector: X / Y / W / H under each panel row in FREE. ---
    ("    const panelRows = d.panels.map((pn, i) => h('div', { key: pn.id,",
     "    const panelRowsBase = d.panels.map((pn, i) => h('div', { key: pn.id,"),
    ("      btn('\\u25bc', () => this.bsMenuEdit(dd => move(dd.panels, i, 1)), 'Move right / down', { padding: '4px 5px' })));\n"
     "    // THEME",
     "      btn('\\u25bc', () => this.bsMenuEdit(dd => move(dd.panels, i, 1)), 'Move right / down', { padding: '4px 5px' })));\n"
     "    const panelRows = d.layout === 'free' ? panelRowsBase.map((r, i) => h('div', { key: 'fr-' + d.panels[i].id, style: { marginBottom: '6px' } }, r, d.panels[i].on !== false ? this.bsMenuFreeCtl(d, d.panels[i].id) : null)) : panelRowsBase;\n"
     "    // THEME"),
]

# FREE layout helpers (placed before bsMenuTint).
HELPERS = r"""  // ---- FREE layout: move and size every panel (build 140) ----
  bsMenuFreeBoxes(d) {
    // Position + size of every panel (and the picture) in design pixels: saved values, else the
    // side-by-side arrangement (STATS under the panel before it).
    const ref = this.bsMenuRef(d), B = k => this.bsMenuVal('box', k, d);
    const w = Math.max(160, Math.min(560, Number(B('width')) || 280)), gap = Math.max(0, Number(B('gap')) || 0);
    const shown = (d.panels || []).filter(x => x && x.id && x.on !== false);
    const groups = [];
    shown.forEach(x => { if (x.id === 'stats' && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });
    const pic = this.bsMenuImg('picture', d), picW = pic ? Math.max(16, Math.min(320, Number(this.bsMenuVal('picture', 'width', d)) || 64)) : 0;
    const total = groups.length * w + Math.max(0, groups.length - 1) * gap + (pic ? picW + gap : 0);
    const x0 = Math.round((ref.w - total) / 2) + (pic ? picW + gap : 0), y0 = Math.round(ref.h * 0.12), colH = Math.round(ref.h * 0.76);
    const out = {};
    groups.forEach((g, gi) => {
      const each = g.length > 1 ? Math.floor((colH - gap * (g.length - 1)) / g.length) : 0;
      g.forEach((x, j) => { out[x.id] = { x: x0 + gi * (w + gap), y: y0 + j * (each + gap), w, h: each }; });
    });
    (d.panels || []).forEach(x => {
      if (!x || !x.id || !out[x.id]) return;
      const o = out[x.id];
      if (x.x != null) o.x = Number(x.x) || 0;
      if (x.y != null) o.y = Number(x.y) || 0;
      if (x.w != null) o.w = Math.max(80, Number(x.w) || w);
      if (x.h != null) o.h = Math.max(0, Number(x.h) || 0);
    });
    if (pic) {
      const P = (d.style || {}).picture || {};
      out.picture = { x: P.fx != null ? Number(P.fx) : Math.round((ref.w - total) / 2), y: P.fy != null ? Number(P.fy) : Math.round(ref.h / 2 - picW / 2), w: picW, h: 0 };
    }
    return out;
  }
  bsMenuFreeFill(dd) {
    // Write the current arrangement into the panels (called when switching to FREE).
    const boxes = this.bsMenuFreeBoxes(dd);
    (dd.panels || []).forEach(p => { const b = boxes[p.id]; if (b && p.x == null) { p.x = b.x; p.y = b.y; p.w = b.w; p.h = b.h; } });
  }
  bsMenuSetBox(id, patch, noSave) {
    // Change one box: panels store x/y/w/h on the panel; the picture stores fx/fy/width in its style.
    this.bsMenuEdit(dd => {
      if (id === 'picture') {
        dd.style = Object.assign({}, dd.style || {});
        const pc = Object.assign({}, dd.style.picture || {});
        if (patch.x != null) pc.fx = Math.round(patch.x);
        if (patch.y != null) pc.fy = Math.round(patch.y);
        if (patch.w != null) pc.width = Math.max(16, Math.min(320, Math.round(patch.w)));
        dd.style.picture = pc;
        return;
      }
      const p = (dd.panels || []).find(x => x.id === id); if (!p) return;
      const boxes = this.bsMenuFreeBoxes(dd), b = boxes[id] || {};
      ['x', 'y', 'w', 'h'].forEach(k => { if (p[k] == null && b[k] != null) p[k] = b[k]; });
      Object.keys(patch).forEach(k => { p[k] = Math.round(patch[k]); });
    }, noSave);
  }
  bsMenuFreeCtl(d, id) {
    // X / Y / W / H sliders for one box in FREE layout.
    const h = React.createElement, ref = this.bsMenuRef(d), b = this.bsMenuFreeBoxes(d)[id];
    if (!b) return null;
    const sl = (k, label, min, max) => h('div', { key: k, style: { display: 'flex', alignItems: 'center', gap: '6px', marginTop: '3px' } },
      h('span', { style: { fontSize: '8px', color: '#8f93af', minWidth: '12px' } }, label),
      h('input', { type: 'range', min, max, step: 2, value: b[k] || 0, onChange: e => this.bsMenuSetBox(id, { [k]: Number(e.target.value) }), style: { flex: 1, minWidth: 0, accentColor: '#78a9ff' } }),
      h('span', { style: { fontSize: '8px', color: '#cfe3ff', minWidth: '34px', textAlign: 'right' } }, k === 'h' && !b.h ? 'AUTO' : Math.round(b[k] || 0)));
    return h('div', { style: { padding: '2px 4px 4px 26px' } },
      sl('x', 'X', -200, ref.w), sl('y', 'Y', -200, ref.h), sl('w', 'W', id === 'picture' ? 16 : 80, id === 'picture' ? 320 : ref.w),
      id === 'picture' ? null : sl('h', 'H', 0, ref.h));
  }
  bsMenuDrag(e, id, mode) {
    // Preview drag: move a box or size it from its corner. Converts screen pixels to design pixels.
    if (e.button != null && e.button !== 0) return;
    const d = this.bsMenuDesign(), b = Object.assign({}, this.bsMenuFreeBoxes(d)[id] || {});
    const el = e.currentTarget && (mode === 'size' ? e.currentTarget.parentElement : e.currentTarget);
    if (mode === 'size') { e.stopPropagation(); e.preventDefault(); if (!b.h && el) b.h = el.offsetHeight; }
    const sc = Math.max(0.01, (this._bsMenuFk || 1) * (this._bsMenuKPrev || 1));
    const sx = e.clientX, sy = e.clientY, snap = v => Math.round(v / 4) * 4;
    let moved = false;
    this.setState({ bsMenuPanelSel: id });
    const mv = ev => {
      const dx = (ev.clientX - sx) / sc, dy = (ev.clientY - sy) / sc;
      if (!moved && Math.abs(dx) + Math.abs(dy) < 3) return;
      moved = true;
      if (mode === 'size') this.bsMenuSetBox(id, id === 'picture' ? { w: snap(b.w + dx) } : { w: Math.max(80, snap(b.w + dx)), h: Math.max(40, snap(b.h + dy)) }, true);
      else this.bsMenuSetBox(id, { x: snap(b.x + dx), y: snap(b.y + dy) }, true);
    };
    const up = () => { window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); if (moved) setTimeout(() => this.saveState(), 0); };
    window.addEventListener('pointermove', mv);
    window.addEventListener('pointerup', up);
  }
  bsMenuFreeStage(d, preview, blocks, shown, k, ref, turn, enter) {
    // FREE layout: a design-size stage, scaled to the screen, with every box placed absolutely.
    const h = React.createElement, s = this.state, boxes = this.bsMenuFreeBoxes(d);
    const items = shown.map(x => {
      const b = boxes[x.id]; if (!b) return null;
      const sec = blocks[x.id]();
      const fixedH = b.h > 0;
      const inner = React.cloneElement(sec, { style: Object.assign({}, sec.props.style, { height: fixedH ? '100%' : 'auto', overflowY: fixedH ? 'auto' : 'visible', boxSizing: 'border-box' }) });
      const sel = preview && s.bsMenuPanelSel === x.id;
      return h('div', { key: 'fb-' + x.id, 'data-menu-box': x.id,
          onPointerDown: preview ? (e => this.bsMenuDrag(e, x.id, 'move')) : undefined,
          style: { position: 'absolute', left: b.x + 'px', top: b.y + 'px', width: b.w + 'px', height: fixedH ? b.h + 'px' : 'auto', cursor: preview ? 'move' : 'default',
            outline: sel ? '2px dashed #78a9ff' : (preview ? '1px dashed rgba(120,169,255,0.25)' : 'none'), outlineOffset: '3px', touchAction: 'none' } },
        inner,
        preview ? h('div', { onPointerDown: e => this.bsMenuDrag(e, x.id, 'size'), title: 'Drag to size',
          style: { position: 'absolute', right: '-6px', bottom: '-6px', width: '16px', height: '16px', background: '#78a9ff', border: '2px solid #0b0e1a', borderRadius: '3px', cursor: 'nwse-resize', zIndex: 3 } }) : null,
        sel ? h('div', { style: { position: 'absolute', left: 0, top: '-22px', fontSize: '12px', color: '#cfe3ff', background: 'rgba(11,14,26,0.85)', padding: '1px 6px', borderRadius: '3px', fontFamily: "'JetBrains Mono',monospace", pointerEvents: 'none' } },
          x.id.toUpperCase() + ' \u00b7 ' + b.x + ', ' + b.y + ' \u00b7 ' + b.w + ' \u00d7 ' + (fixedH ? b.h : 'auto')) : null);
    });
    // Picture as its own movable box.
    const pic = this.bsMenuImg('picture', d), pb = boxes.picture;
    if (pic && pb) {
      const PI = kk => this.bsMenuVal('picture', kk, d);
      const ps = this.dlgPortraitStyle(pic.url, pic.pixel, pb.w, { fill: false, align: PI('align'), fade: Number(PI('fade')), enter: PI('enter'), dur: PI('dur'), idle: PI('idle'), flip: Number(PI('flip')), turn });
      const sel = preview && s.bsMenuPanelSel === 'picture';
      items.push(h('div', { key: 'fb-picture' + turn, 'data-menu-box': 'picture', onPointerDown: preview ? (e => this.bsMenuDrag(e, 'picture', 'move')) : undefined,
          style: { position: 'absolute', left: pb.x + 'px', top: pb.y + 'px', cursor: preview ? 'move' : 'default', outline: sel ? '2px dashed #78a9ff' : (preview ? '1px dashed rgba(120,169,255,0.25)' : 'none'), outlineOffset: '3px', touchAction: 'none' } },
        h('div', { style: ps }),
        preview ? h('div', { onPointerDown: e => this.bsMenuDrag(e, 'picture', 'size'), title: 'Drag to size',
          style: { position: 'absolute', right: '-6px', bottom: '-6px', width: '16px', height: '16px', background: '#78a9ff', border: '2px solid #0b0e1a', borderRadius: '3px', cursor: 'nwse-resize', zIndex: 3 } }) : null));
    }
    // Outer box centres and scales the design-size stage; inner box plays the entrance animation.
    const outer = { position: 'absolute', left: '50%', top: '50%', width: ref.w + 'px', height: ref.h + 'px', transformOrigin: 'center center',
      transform: 'translate(-50%,-50%) scale(' + k.toFixed(4) + ')', zIndex: 1, pointerEvents: 'none' };
    const innerSt = { position: 'relative', display: 'block', width: '100%', height: '100%', color: this.bsMenuVal('text', 'color', d) };
    if (enter) innerSt.animation = enter;
    // Boxes take pointer events; the empty stage lets clicks through.
    return h('div', { key: 'free' + turn, style: outer },
      h('div', { className: 'bs-hud bs-menu', 'aria-label': 'Pause menu', style: innerSt },
        items.filter(Boolean).map(el => React.cloneElement(el, { style: Object.assign({}, el.props.style, { pointerEvents: 'auto' }) }))));
  }
  bsMenuTint(hex, a) {"""

# Preview: remember the frame scale for drag maths.
PREVIEW_PATCH = ("    const fk = Math.max(0.05, Math.min((av.w - 4) / ref.w, (av.h - 4) / ref.h));",
                 "    const fk = Math.max(0.05, Math.min((av.w - 4) / ref.w, (av.h - 4) / ref.h));\n    this._bsMenuFk = fk;")

# Two checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // FREE layout (2.10.32): defaults follow side-by-side (STATS under EQUIPMENT); saved boxes win.
      {
        const keep = this.state.menuDesign;
        this.state.menuDesign = { layout: 'free', panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }] };
        const bx = this.bsMenuFreeBoxes(this.bsMenuDesign());
        ok('menu free: STATS starts under EQUIPMENT', bx.equip && bx.stats && bx.equip.x === bx.stats.x && bx.stats.y > bx.equip.y, [bx.equip, bx.stats]);
        this.state.menuDesign = { layout: 'free', panels: [{ id: 'menu', on: true, x: 40, y: 50, w: 300, h: 200 }, { id: 'stats', on: true }] };
        const b2 = this.bsMenuFreeBoxes(this.bsMenuDesign()).menu;
        ok('menu free: a saved box keeps its place and size', b2.x === 40 && b2.y === 50 && b2.w === 300 && b2.h === 200, b2);
        this.state.menuDesign = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.32', color: '#78a9ff', rows: [
          ['Menu: FREE layout', 'PANELS \u2192 FREE: drag any panel (or the picture) in the preview to move it, drag its corner to size it, or use X / Y / W / H. A set height scrolls long lists.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 140 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    patch("  bsMenuTint(hex, a) {", HELPERS)
    patch(*PREVIEW_PATCH)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.31'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.31'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 139 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 140 bundle")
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
