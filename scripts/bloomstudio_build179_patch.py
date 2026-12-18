"""Patch the spiralside.com BloomStudio bundle from build 178 to build 179: BLOCK SWITCH (push-block pressure plate).

  * New Map item: Block Switch. Place it on a gate channel (same channel picker as Gate / Gate Switch).
  * In play: while a PUSH BLOCK sits on a Block Switch, that channel's gates are OPEN. Push the block off
    and they close again. If a channel has several Block Switches, one block on any of them is enough.
    The hero standing on it does nothing - it needs a block.
  * The plate lights up in its channel colour when pressed. Gate Switch (player toggle) is unchanged
    and can share a channel; the plate acts when its block arrives or leaves.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build179_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.70", "2.10.71"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "178", "179"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Block Switch: push-block pressure plate for gates (build 179) ----
  bsPlateGlyph(size, on, ch) {
    // A square floor plate in the channel colour; lit and pressed in when a block sits on it.
    const _sk = this.entitySkinGlyph('blockplate', size, on ? 'on' : '', null, ch || 0); if (_sk) return _sk;
    size = size || 30;
    const c = (this.GATE_CHANNELS[ch || 0] || this.GATE_CHANNELS[0])[0], s = size * 0.86;
    return React.createElement('div', { style: { width: s + 'px', height: s + 'px', borderRadius: '4px', boxSizing: 'border-box',
      border: '2px solid ' + (on ? c : 'color-mix(in oklab, ' + c + ', black 45%)'),
      background: on ? 'color-mix(in oklab, ' + c + ', black 30%)' : 'linear-gradient(135deg, color-mix(in oklab, ' + c + ', black 55%), color-mix(in oklab, ' + c + ', black 75%))',
      boxShadow: on ? ('inset 0 2px 5px rgba(0,0,0,0.5), 0 0 10px ' + c + 'cc') : ('inset 0 -2px 0 rgba(0,0,0,0.45), 0 0 6px ' + c + '44'),
      display: 'flex', alignItems: 'center', justifyContent: 'center' } },
      React.createElement('div', { style: { width: (s * 0.42) + 'px', height: (s * 0.42) + 'px', border: '2px solid ' + (on ? '#0b0e1a' : c), borderRadius: '2px', opacity: on ? 0.55 : 0.8 } }));
  }
  bsPlateHasBlock(p) {
    // Is any push block sitting on this plate (multi-tile blocks count anywhere on their footprint)?
    return (this.runPushBlocks || []).some(b => b && !b.gone && p.cx >= b.cx && p.cx < b.cx + Math.max(1, b.w || 1) && p.cy >= b.cy && p.cy < b.cy + Math.max(1, b.h || 1));
  }
  bsCheckPlates(t) {
    // Per channel: open while a block rests on any of its plates; act only when that changes.
    if (!this.runPlates || !this.runPlates.length) return;
    this._plateOcc = this._plateOcc || {};
    const occ = {};
    this.runPlates.forEach(p => { const ch = p.ch || 0; p.on = this.bsPlateHasBlock(p); occ[ch] = occ[ch] || p.on; });
    Object.keys(occ).forEach(k => {
      const ch = Number(k), now = !!occ[k];
      if (this._plateOcc[ch] === now) return;
      const first = this._plateOcc[ch] === undefined;
      this._plateOcc[ch] = now;
      if (first && !now) return;   // empty at the start: leave the channel as it is
      this._gatesOpen = this._gatesOpen || {};
      this._gatesOpen[ch] = now;
      this.bsPersistGate(ch, null);
      const gc = this.GATE_CHANNELS[ch] || this.GATE_CHANNELS[0];
      if (!first) { this.sfx(now ? 'key' : 'hit'); this.log(now ? ('Block switch pressed \u2014 ' + gc[1] + ' gates OPEN \u25b2') : ('Block switch released \u2014 ' + gc[1] + ' gates CLOSED \u25bc'), gc[0]); }
      this.forceUpdate();
    });
  }
  gateSwitchGlyph(size, on, ch) {"""

SELF_TEST = r"""      // Build 179: a push block on a Block Switch opens its channel; moving it off closes it.
      {
        const keep = { p: this.runPlates, b: this.runPushBlocks, g: this._gatesOpen, o: this._plateOcc };
        let r = [];
        try {
          this.runPlates = [{ cx: 4, cy: 4, ch: 2 }]; this._plateOcc = {}; this._gatesOpen = {};
          this.runPushBlocks = [{ cx: 3, cy: 4, w: 1, h: 1 }];
          this.bsCheckPlates(0); r.push(!this._gatesOpen[2]);
          this.runPushBlocks[0].cx = 4; this.bsCheckPlates(0); r.push(this._gatesOpen[2] === true, this.runPlates[0].on === true);
          this.runPushBlocks[0].cx = 5; this.bsCheckPlates(0); r.push(this._gatesOpen[2] === false);
          r.push(!!this.bsPlateGlyph(30, true, 2));
        } finally { this.runPlates = keep.p; this.runPushBlocks = keep.b; this._gatesOpen = keep.g; this._plateOcc = keep.o; }
        ok('block switch: closed empty, block on = channel open, block off = closed, glyph', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.71', color: '#59e391', rows: [
          ['Block Switch', 'New Map item: a pressure plate for gates. While a push block sits on it, gates on its channel are open; push the block off and they close. Pick its channel like a Gate Switch.']
        ] },
"""

PLATE_RUN = ("this._gatesOpen = {}; this._onGateSwitch = false;",
             "this._gatesOpen = {}; this._onGateSwitch = false;\n    this.runPlates = ents.filter(e => e.type === 'blockplate').map(e => ({ cx: e.cx, cy: e.cy, r: e.r || 0, ch: e.ch || 0, on: false })); this._plateOcc = {};")

PATCHES = [
    ("  gateSwitchGlyph(size, on, ch) {", CODE),
    # Palette, names, channel picker, placement, project listing.
    ("['gateswitch', '\u2299 Gate Switch', '#59e391'],", "['gateswitch', '\u2299 Gate Switch', '#59e391'], ['blockplate', '\u25a3 Block Switch', '#59e391'],"),
    ("gateswitch:'Gate Switch', ", "gateswitch:'Gate Switch', blockplate:'Block Switch', "),
    ("gateswitch: 'Gate Switch', ", "gateswitch: 'Gate Switch', blockplate: 'Block Switch', "),
    ("(s.brushKind === 'gate' || s.brushKind === 'gateswitch')", "(s.brushKind === 'gate' || s.brushKind === 'gateswitch' || s.brushKind === 'blockplate')"),
    ("    if (type === 'gate' || type === 'gateswitch') extra = { ch: this.state.gateChannel || 0 };",
     "    if (type === 'gate' || type === 'gateswitch' || type === 'blockplate') extra = { ch: this.state.gateChannel || 0 };"),
    ("if ((e.type === 'gate' || e.type === 'gateswitch'))", "if ((e.type === 'gate' || e.type === 'gateswitch' || e.type === 'blockplate'))"),
    # Every frame in play.
    ("      this.checkGateSwitches(t);\n", "      this.checkGateSwitches(t);\n      this.bsCheckPlates(t);\n"),
    # Drawn in play, under the blocks.
    ("this.gateSwitchGlyph(30, !!(this._gatesOpen || {})[sw.ch || 0], sw.ch)));\n      });\n",
     "this.gateSwitchGlyph(30, !!(this._gatesOpen || {})[sw.ch || 0], sw.ch)));\n      });\n"
     "      (this.runPlates || []).forEach((pl, idx) => {\n"
     "        layers.push(React.createElement('div', { key: 'bplate' + (this._runGen || 0) + '_' + idx, style: { position: 'absolute', left: 0, top: 0, transform: 'translate(' + (pl.cx * 32) + 'px,' + (pl.cy * 32) + 'px)', width: '32px', height: '32px', display: 'flex', alignItems: 'center', justifyContent: 'center', pointerEvents: 'none', zIndex: 0 } }, this.bsPlateGlyph(30, !!pl.on, pl.ch)));\n"
     "      });\n"),
]

MULTI = [
    (PLATE_RUN[0], PLATE_RUN[1], 3),
    (": e.type === 'gateswitch' ? this.gateSwitchGlyph(30, false, e.ch) :", ": e.type === 'gateswitch' ? this.gateSwitchGlyph(30, false, e.ch) : e.type === 'blockplate' ? this.bsPlateGlyph(30, false, e.ch) :", 2),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 179 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.70'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.70'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 178 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 179 bundle")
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
