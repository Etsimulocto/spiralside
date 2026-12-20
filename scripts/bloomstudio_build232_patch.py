"""Patch the spiralside.com BloomStudio bundle from build 231 to build 232: hookshot over water + tuning.

  * The hookshot chain flies over water, lava and FLY OVER tiles (the ones the Cape crosses) instead
    of bouncing off them in top-down rooms. Toggle: OVER WATER & GAPS (on by default). Reeling in lands on the whole tile in front of the
    block when it is free (the old 36px spot overlapped the tile behind it -- over water that sent the
    hero all the way back).
  * Actor > WEAPON > Hookshot > MORE TUNING gets hookshot sliders: Range (tiles), Shoot speed,
    Reel speed, Return speed, Stun time. Range is the same value as the Player's HOOK RANGE stat,
    whose limit goes from 12 to 20 tiles. Defaults = the old numbers. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build232_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.15.0", "2.15.1"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "231", "232"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  bsHookTune() {
    // Hookshot tuning (build 232). Defaults = the engine before this build.
    const tn = ((this.state.weaponTune || {}).hookshot) || {}, n = (k, d, lo, hi) => { const v = Number(tn[k]); return tn[k] == null || isNaN(v) ? d : Math.max(lo, Math.min(hi, v)); };
    return { shoot: n('hshoot', 640, 200, 1600), reel: n('hreel', 560, 150, 1400), back: n('hback', 980, 200, 2000), stun: n('hstun', 1400, 0, 5000), over: tn.hover !== false };
  }
  bsHookPass(cx, cy) {
    // The chain flies over water, lava and FLY OVER tiles (top-down rooms) when OVER WATER & GAPS is on.
    if (!this.bsHookTune().over || this._ssMode) return false;
    const cols = this.state.cols; if (cx < 0 || cy < 0 || cx >= cols || cy >= this.state.rows) return false;
    return this.tileFlyOf(this.state.mapTiles[cy * cols + cx]);
  }
"""

SELF_TEST = r"""      // Build 232: hookshot defaults + flies over water in top-down rooms.
      {
        const keep = { wt: this.state.weaponTune, ss: this._ssMode, tiles: this.state.mapTiles };
        let r = [];
        try {
          this.state.weaponTune = {}; const D = this.bsHookTune();
          r.push(D.shoot === 640, D.reel === 560, D.back === 980, D.stun === 1400, D.over === true);
          const T = this.state.mapTiles.slice(); T[0] = 2; this.state.mapTiles = T; this._ssMode = false;
          r.push(this.bsHookPass(0, 0) === true);
          this.state.weaponTune = { hookshot: { hover: false } }; r.push(this.bsHookPass(0, 0) === false);
          this.state.weaponTune = {}; this._ssMode = true; r.push(this.bsHookPass(0, 0) === false);
        } finally { this.state.weaponTune = keep.wt; this._ssMode = keep.ss; this.state.mapTiles = keep.tiles; }
        ok('hookshot: tuning defaults, flies over water (top-down)', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.15.1', color: '#37d0ff', rows: [
          ['Hookshot over water', 'In top-down rooms the hookshot chain now flies over water, lava and FLY OVER tiles to reach a hook block on the other side (switch: OVER WATER & GAPS).'],
          ['Hookshot tuning', 'Actor \u203a WEAPON \u203a Hookshot \u203a MORE TUNING: Range, Shoot speed, Reel speed, Return speed and Stun time, each with \u21ba.']
        ] },
"""

HOOK_UI = """    if (base.hook) {   // build 232: hookshot sliders
      const H = this.bsHookTune();
      out.push(h('div', { key: 'hrg', title: 'How far the chain reaches, in tiles (same as the Player\\u2019s HOOK RANGE).', style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '6px' } },
        h('span', { style: { fontSize: '10px', color: '#8f93af', flex: '0 0 62px' } }, 'Range'),
        h('input', { type: 'range', min: 3, max: 20, step: 1, value: s.hookRange || 7, onChange: (e) => { this.setState({ hookRange: Number(e.target.value) }); setTimeout(() => this.saveState(), 0); }, style: { flex: 1, minWidth: 0, accentColor: '#f8d66d' } }),
        h('span', { style: { fontSize: '10px', color: (s.hookRange || 7) !== 7 ? '#ffe07a' : '#8f93af', flex: '0 0 62px', textAlign: 'right' } }, (s.hookRange || 7) + ' tiles'),
        h('button', { onClick: () => { this.setState({ hookRange: 7 }); setTimeout(() => this.saveState(), 0); }, title: 'Back to the default (7 tiles)', style: rev((s.hookRange || 7) !== 7) }, '\\u21ba')));
      out.push(row('hshoot', 'Shoot speed', 200, 1600, 20, H.shoot, (v) => v + 'px/s', 'How fast the chain flies out.'));
      out.push(row('hreel', 'Reel speed', 150, 1400, 10, H.reel, (v) => v + 'px/s', 'How fast it pulls you to a hook block.'));
      out.push(row('hback', 'Return', 200, 2000, 20, H.back, (v) => v + 'px/s', 'How fast a miss winds back in.'));
      out.push(row('hstun', 'Stun time', 0, 5000, 100, H.stun, (v) => v ? (v / 1000) + 's' : 'NONE', 'How long an enemy it hits stays stunned.'));
      out.push(h('label', { key: 'hov', title: 'Top-down rooms: the chain flies over water, lava and FLY OVER tiles instead of bouncing off them.', style: { display: 'flex', alignItems: 'center', gap: '7px', fontSize: '10px', color: '#8f93af', cursor: 'pointer', margin: '2px 0 6px' } },
        h('input', { type: 'checkbox', checked: H.over, onChange: (e) => set('hover', e.target.checked ? null : false), style: { accentColor: '#37d0ff' } }), 'Over water & gaps'));
    }
"""

PATCHES = [
    ("  clearHook() {", CODE + "  clearHook() {"),
    ("        } else if (this.solidAt(cx, cy) || h.len >= h.max ||", "        } else if ((this.solidAt(cx, cy) && !this.bsHookPass(cx, cy)) || h.len >= h.max ||"),
    ("      const d = Math.hypot(vx, vy), step = 560 * dt;", "      const d = Math.hypot(vx, vy), step = this.bsHookTune().reel * dt;"),
    ("    h.len += (h.phase === 'out' ? 640 : -980) * dt;", "    h.len += (h.phase === 'out' ? this.bsHookTune().shoot : -this.bsHookTune().back) * dt;"),
    ("          en.stun = t + 1400; this.damageEnemy(idx, h.dmg, t, 'hookshot'); h.phase = 'back';", "          en.stun = t + this.bsHookTune().stun; this.damageEnemy(idx, h.dmg, t, 'hookshot'); h.phase = 'back';"),
    ("dec: () => this.adjStat('hookRange', -1, 3, 12), inc: () => this.adjStat('hookRange', 1, 3, 12) }", "dec: () => this.adjStat('hookRange', -1, 3, 20), inc: () => this.adjStat('hookRange', 1, 3, 20) }"),
    ("        out.push(uwRow());\n      }\n    }\n    return h('div', { style: { margin: '6px 0 8px' } }, out);",
     "        out.push(uwRow());\n      }\n    }\n" + HOOK_UI + "    return h('div', { style: { margin: '6px 0 8px' } }, out);"),
    ("          let tpx = h.ax - h.dx * 36 - 16, tpy = h.ay - h.dy * 36 - 16;\n",
     "          let tpx = h.ax - h.dx * 36 - 16, tpy = h.ay - h.dy * 36 - 16;\n          { const sx = h.ax - Math.round(h.dx) * 32 - 16, sy = h.ay - Math.round(h.dy) * 32 - 16; if (!this.collides(sx, sy, true)) { tpx = sx; tpy = sy; } }   // build 232: land on the whole tile in front of the block\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 232 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.15.0'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.15.0'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 231 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 232 bundle")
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
