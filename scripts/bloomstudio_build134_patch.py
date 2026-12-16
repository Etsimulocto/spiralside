"""Patch the spiralside.com BloomStudio bundle from build 133 to build 134: the Menu editor designs
against a real screen resolution and the pause menu scales to fit any screen.

Before: the pause menu was laid out in fixed screen pixels. On a big fullscreen monitor it looked
small; in the editor's smaller preview box the same pixels looked big, so the preview never
matched play. The preview also picked up the studio's own font and text-size settings.

Now:
  * DESIGN SIZE: the menu is designed against a reference resolution (default 1920 x 1080).
    The viewport header has presets: THIS SCREEN (your monitor's fullscreen size), 1920x1080,
    2560x1440, 1366x768, 1280x720, 1024x768 and PHONE 844x390.
  * The preview is drawn at exactly that resolution and shrunk to fit the viewport, so what you
    see is what fullscreen shows. The header says how much it is shrunk ("SHOWN AT 44%").
  * SCALING (LAYOUT tab): FIT SCREEN (default) scales the whole menu with the player's screen,
    so it keeps the same share of the screen at any resolution or window size; FIXED PX keeps the
    old pixel-exact behaviour.
  * MENU SIZE (header slider and LAYOUT tab): 25% - 400% of the designed size.
  * The preview and the play menu ignore the studio's UI font / UI text-size settings, so the
    preview shows the fonts you picked (the Impact-vs-pixel-font mismatch).
  * Two new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build134_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.25", "2.10.26"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "133", "134"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# New defaults on the LAYOUT element: scaling mode, menu size and the design resolution.
OLD_BOX_DEFAULTS = "      box: { place: 'center', width: 280, gap: 10, pad: 12, ox: 0, oy: 0, enter: 'none', cursor: 1, hint: 0, heads: 1 },"
NEW_BOX_DEFAULTS = ("      box: { place: 'center', width: 280, gap: 10, pad: 12, ox: 0, oy: 0, enter: 'none', cursor: 1, hint: 0, heads: 1,\n"
                    "        scaleMode: 'fit', scale: 1, refW: 1920, refH: 1080 },")

# Helpers placed just before bsPauseScreen: design size, scale factor, overlay measuring.
HELPERS = r"""  // ---- Menu scaling (build 134) ----
  BS_MENU_REFS = [['1920x1080', 1920, 1080], ['2560x1440', 2560, 1440], ['1366x768', 1366, 768], ['1280x720', 1280, 720], ['1024x768', 1024, 768], ['PHONE', 844, 390]];
  bsMenuRef(d) {
    // The resolution the menu is designed against (clamped to something sane).
    const w = Math.max(320, Math.min(7680, Number(this.bsMenuVal('box', 'refW', d)) || 1920));
    const hh = Math.max(240, Math.min(4320, Number(this.bsMenuVal('box', 'refH', d)) || 1080));
    return { w, h: hh };
  }
  bsMenuK(d, W, H) {
    // Menu scale on a W x H overlay: FIT SCREEN follows the screen, FIXED PX stays pixel-exact.
    const us = Math.max(0.25, Math.min(4, Number(this.bsMenuVal('box', 'scale', d)) || 1));
    if (this.bsMenuVal('box', 'scaleMode', d) === 'fixed') return us;
    const r = this.bsMenuRef(d);
    if (!W || !H) return us;
    return us * Math.min(W / r.w, H / r.h);
  }
  bsMenuMeasure(key) {
    // Ref callback: watch an element's layout size and re-render when it changes.
    return el => {
      if (!el || el._bsRO || typeof ResizeObserver === 'undefined') return;
      const read = () => {
        const w = el.clientWidth, hh = el.clientHeight, cur = this[key] || {};
        if (Math.abs((cur.w || 0) - w) > 1 || Math.abs((cur.h || 0) - hh) > 1) { this[key] = { w, h: hh }; this.forceUpdate(); }
      };
      el._bsRO = new ResizeObserver(read);
      el._bsRO.observe(el);
      read();
    };
  }
  bsPauseScreen(preview) {"""

# Placement now scales the menu (transform) around the anchor that matches its place.
OLD_PLACE = """    const place = { center: 'center', top: 'start center', bottom: 'end center', left: 'center start', right: 'center end' }[B('place')] || 'center';
    const ox = Number(B('ox')) || 0, oy = Number(B('oy')) || 0;
    const wrap = h('div', { style: { position: 'relative', zIndex: 1, transform: (ox || oy) ? 'translate(' + ox + 'px,' + oy + 'px)' : 'none', width: 'min(100%, ' + (hudW + (pic ? picW + gap : 0)) + 'px)' } }, row);"""
NEW_PLACE = """    const place = { center: 'center', top: 'start center', bottom: 'end center', left: 'center start', right: 'center end' }[B('place')] || 'center';
    const origin = { center: 'center center', top: 'center top', bottom: 'center bottom', left: 'left center', right: 'right center' }[B('place')] || 'center center';
    const ox = Number(B('ox')) || 0, oy = Number(B('oy')) || 0;
    // Scale: the preview is laid out at the design size; play measures the real overlay.
    const ref = this.bsMenuRef(d), ovs = preview ? { w: ref.w, h: ref.h } : (this._bsMenuOv || { w: ref.w, h: ref.h });
    const k = Math.max(0.05, this.bsMenuK(d, ovs.w, ovs.h));
    const wrap = h('div', { style: { position: 'relative', zIndex: 1, transformOrigin: origin, transform: 'scale(' + k.toFixed(4) + ') translate(' + ox + 'px,' + oy + 'px)',
      width: 'min(' + (100 / k).toFixed(3) + '%, ' + (hudW + (pic ? picW + gap : 0)) + 'px)' } }, row);"""

# The overlay: measured in play; studio font / text-size rules kept out (data-nozoom / data-nosec).
OLD_OVERLAY = "    return h('div', { className: 'bs-overlay', style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, wrap);"
NEW_OVERLAY = ("    return h('div', { className: 'bs-overlay', 'data-nozoom': '1', 'data-nosec': '1', ref: preview ? null : this.bsMenuMeasure('_bsMenuOv'),\n"
               "      style: { background: this.bsMenuTint(BD('color'), Number(BD('opacity'))), placeItems: place } }, bdEl, wrap);")

# The preview viewport: design-size frame shrunk to fit, with resolution presets and a size slider.
OLD_PREVIEW_START = "  bsMenuPreview() {"
OLD_PREVIEW_END = "  bsMenuUpload(el) {"
NEW_PREVIEW = r"""  bsMenuPreview() {
    // Viewport for Tool 13: the pause screen at the design resolution, shrunk to fit, over the room.
    if (this.state.activeTool !== 'Menu') return null;
    const h = React.createElement, s = this.state, d = this.bsMenuDesign();
    const thumb = this.roomThumbURL ? this.roomThumbURL(s.roomIndex) : null;
    const ref = this.bsMenuRef(d), av = this._bsMenuPv || { w: 800, h: 450 };
    const fk = Math.max(0.05, Math.min((av.w - 4) / ref.w, (av.h - 4) / ref.h));
    const scr = { w: (window.screen && window.screen.width) || 1920, h: (window.screen && window.screen.height) || 1080 };
    const chip = (label, w, hh, tip) => {
      const on = ref.w === w && ref.h === hh;
      return h('button', { key: label, title: tip || (w + ' \u00d7 ' + hh), onClick: () => this.bsMenuEdit(dd => { dd.style = Object.assign({}, dd.style || {}); dd.style.box = Object.assign({}, dd.style.box || {}, { refW: w, refH: hh }); }),
        style: { padding: '3px 7px', border: '1px solid ' + (on ? '#d85cff' : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.16)' : '#20243b', color: on ? '#f7f3ff' : '#8f93af', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    };
    const us = Math.max(0.25, Math.min(4, Number(this.bsMenuVal('box', 'scale', d)) || 1));
    const fit = this.bsMenuVal('box', 'scaleMode', d) !== 'fixed';
    return h('div', { style: { width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px', padding: '10px 16px', boxSizing: 'border-box' } },
      h('div', { style: { display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap', justifyContent: 'center' } },
        h('span', { style: { fontSize: '9px', letterSpacing: '2px', color: '#9a6bd0' } }, 'PAUSE MENU \u00b7 ' + ref.w + ' \u00d7 ' + ref.h + ' \u00b7 SHOWN AT ' + Math.round(fk * 100) + '%'),
        h('button', { onClick: () => { this._bsMenuTurn = (this._bsMenuTurn || 0) + 1; this.forceUpdate(); }, title: 'Play the entrance animations again',
          style: { padding: '4px 10px', border: '1px solid #59e391', borderRadius: '3px', background: 'rgba(89,227,145,0.08)', color: '#59e391', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21bb REPLAY')),
      h('div', { style: { display: 'flex', alignItems: 'center', gap: '4px', flexWrap: 'wrap', justifyContent: 'center' } },
        h('span', { style: { fontSize: '8px', letterSpacing: '1px', color: '#5b6079', marginRight: '4px' }, title: 'The screen size you design the menu for. The preview is that screen, shrunk to fit.' }, 'DESIGN SIZE'),
        chip('THIS SCREEN', scr.w, scr.h, 'Your monitor in fullscreen: ' + scr.w + ' \u00d7 ' + scr.h),
        this.BS_MENU_REFS.map(r => chip(r[0], r[1], r[2])),
        h('span', { style: { fontSize: '8px', letterSpacing: '1px', color: '#5b6079', margin: '0 4px 0 12px' }, title: 'Grow or shrink the whole menu' }, 'MENU SIZE'),
        h('input', { type: 'range', min: 0.25, max: 4, step: 0.05, value: us, onChange: e => this.bsMenuSet('box', 'scale', Number(e.target.value)), style: { width: '120px', accentColor: '#d85cff' } }),
        h('span', { style: { fontSize: '9px', color: '#e7c6ff', minWidth: '34px' } }, Math.round(us * 100) + '%'),
        h('button', { onClick: () => this.bsMenuSet('box', 'scaleMode', fit ? 'fixed' : 'fit'), title: fit ? 'FIT SCREEN: the menu grows and shrinks with the player\u2019s screen. Click for FIXED PX.' : 'FIXED PX: the menu keeps the same pixel size on every screen. Click for FIT SCREEN.',
          style: { padding: '3px 7px', border: '1px solid #78a9ff', borderRadius: '3px', background: 'rgba(120,169,255,0.12)', color: '#78a9ff', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, fit ? 'FIT SCREEN' : 'FIXED PX')),
      // The frame: measured holder, then the design-size screen scaled down inside it.
      h('div', { ref: this.bsMenuMeasure('_bsMenuPv'), style: { flex: '1 1 auto', minHeight: 0, width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' } },
        h('div', { 'data-nozoom': '1', 'data-nosec': '1', style: { position: 'relative', width: Math.round(ref.w * fk) + 'px', height: Math.round(ref.h * fk) + 'px', flex: '0 0 auto', border: '1px solid #5b2a7d', borderRadius: '2px', overflow: 'hidden', boxSizing: 'content-box' } },
          h('div', { style: { position: 'absolute', left: 0, top: 0, width: ref.w + 'px', height: ref.h + 'px', transform: 'scale(' + fk.toFixed(5) + ')', transformOrigin: '0 0',
            background: thumb ? '#0e1120 url(' + thumb + ') center/contain no-repeat' : '#0e1120', imageRendering: 'pixelated' } }, this.bsPauseScreen(true)))),
      h('div', { style: { fontSize: '8px', color: '#5b6079' } }, 'Click a button here to edit it on the right \u00b7 RUN, then Start / Esc / P to see it in play'));
  }
"""

# LAYOUT tab: scaling controls at the top.
OLD_LAYOUT = "    if (el === 'box') body = [\n"
NEW_LAYOUT = ("    if (el === 'box') body = [\n"
              "      tabs('scaleMode', 'SCALING', [['fit', 'FIT SCREEN'], ['fixed', 'FIXED PX']], 'FIT SCREEN grows the menu with the player\\u2019s screen; FIXED PX keeps its pixel size'),\n"
              "      slider('scale', 'MENU SIZE', 0.25, 4, 0.05, v => Math.round(v * 100) + '%', 'Grow or shrink the whole menu'),\n"
              "      slider('refW', 'DESIGN W', 320, 3840, 2, v => v + 'px', 'Width of the screen you design for (presets above the preview)'),\n"
              "      slider('refH', 'DESIGN H', 240, 2160, 2, v => v + 'px', 'Height of the screen you design for'),\n")

# Two checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Menu scaling (2.10.26): FIT doubles on a screen twice the design size; FIXED ignores the screen.
      {
        const keep = this.state.menuDesign;
        this.state.menuDesign = { style: { box: { refW: 1920, refH: 1080, scale: 1.5 } } };
        ok('menu scale: FIT follows the screen', Math.abs(this.bsMenuK(null, 3840, 2160) - 3) < 1e-6 && Math.abs(this.bsMenuK(null, 960, 1080) - 0.75) < 1e-6, [this.bsMenuK(null, 3840, 2160), this.bsMenuK(null, 960, 1080)]);
        this.state.menuDesign = { style: { box: { scaleMode: 'fixed', scale: 2 } } };
        ok('menu scale: FIXED keeps its size', this.bsMenuK(null, 3840, 2160) === 2, this.bsMenuK(null, 3840, 2160));
        this.state.menuDesign = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.26', color: '#78a9ff', rows: [
          ['Menu: design size', 'The Menu preview is now a real screen (THIS SCREEN, 1920\u00d71080, 1280\u00d7720, phone\u2026) shrunk to fit, so it matches fullscreen.'],
          ['Menu: scaling', 'FIT SCREEN grows the pause menu with the player\u2019s screen; MENU SIZE makes the whole thing bigger or smaller. FIXED PX keeps the old pixel size.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 134 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- Scaling defaults, helpers, scaled placement, measured overlay. ---
    patch(OLD_BOX_DEFAULTS, NEW_BOX_DEFAULTS)
    patch("  bsPauseScreen(preview) {", HELPERS)
    patch(OLD_PLACE, NEW_PLACE)
    patch(OLD_OVERLAY, NEW_OVERLAY)

    # --- New preview viewport (replace the whole build 133 method). ---
    if app.count(OLD_PREVIEW_START) != 1:
        raise ValueError("bsMenuPreview not found")
    a = app.index(OLD_PREVIEW_START)
    b = app.index(OLD_PREVIEW_END, a)
    app = app[:a] + NEW_PREVIEW + app[b:]

    # --- LAYOUT tab scaling controls. ---
    patch(OLD_LAYOUT, NEW_LAYOUT)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.25'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.25'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 133 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 134 bundle")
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
