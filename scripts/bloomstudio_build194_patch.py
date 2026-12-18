"""Patch the spiralside.com BloomStudio bundle from build 193 to build 194: timers can give items and open / close gates.

  Before: a timer could only be wired up through a Logic rule (WHEN a timer finishes ...). The
  timer card itself had no way to do anything when it ran out.

  Now each timer card (Logic > TIMERS) has a WHEN IT ENDS box:
  * GIVE: nothing, or any prize a chest can hold (coins, hearts, keys, ammo, bombs, missiles, mana,
    Max HP +, potion, weapon/wand, gear, power, card, collectible) with an amount and WHICH ONE.
  * GATES IN THIS ROOM: per colour channel - leave alone, OPEN, CLOSE or TOGGLE - for the room the
    player is in when the timer ends (uses the same code as the Logic open / close gate actions).
  * A looping timer does it every time it comes round. Logic's "A timer finishes" still fires too.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build194_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.85", "2.10.86"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "193", "194"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Timers: WHEN IT ENDS - give an item, open / close gates (build 194) ----
  BS_TIMER_GATE_OPS = ['', 'open', 'close', 'toggle'];
  bsTimerEnd(rt) {
    // A timer ran out: hand over its prize and set its gates (in the room the player is in now).
    const c = (this.state.timers || []).find(x => x.id === rt.id);
    if (!c) return;
    if (c.giveKind) {
      const rew = c.giveKind, amt = Math.max(1, Number(c.giveAmt) || 1);
      let msg = this.bsGiveLoot(rew, amt, c.giveVal || null);
      if (msg !== null) {}
      else if (rew === 'hearts') { this.hp = Math.min(this._maxHp || 3, (this.hp || 0) + amt); msg = '+' + amt + ' \u2665'; }
      else if (rew === 'key') { this.keyCount = (this.keyCount || 0) + amt; msg = '+' + amt + ' key' + (amt === 1 ? '' : 's'); }
      else if (rew === 'ammo') { this.ammo = (this.ammo || 0) + amt; msg = '+' + amt + ' ammo'; }
      else if (rew === 'bomb') { this.bombCount = (this.bombCount || 0) + amt; msg = '+' + amt + ' bomb' + (amt === 1 ? '' : 's'); }
      else { this.score = (this.score || 0) + amt; msg = '+' + amt + ' coins'; }
      this.updateHud(); this.sfx('chest');
      this.log('\u23f1 ' + (c.name || 'Timer') + ' \u2192 ' + msg, '#8be0ff');
      if (this.player) this.bsLootPop(Math.floor((this.player.px + 16) / 32), Math.floor((this.player.py + 16) / 32), msg, '#8be0ff');
    }
    const G = c.gates || {};
    Object.keys(G).forEach(k => {
      const ch = Number(k) || 0, op = G[k];
      if (!op) return;
      const open = op === 'toggle' ? !((this._gatesOpen || {})[ch]) : op === 'open';
      this.execAction({ do: open ? 'open_gate' : 'close_gate', val: ch }, c.name || 'Timer');
    });
    this.forceUpdate();
  }
  bsTimerEndEl(i, t) {
    // The WHEN IT ENDS box on a timer card.
    const h = React.createElement, kind = t.giveKind || '', gates = t.gates || {};
    const lab = { fontSize: '8px', letterSpacing: '2px', color: '#8be0ff', margin: '0 0 6px' };
    const field = { background: '#151a30', border: '1px solid #2b3150', borderRadius: '4px', color: '#e7e2f5', padding: '6px', fontFamily: 'inherit', fontSize: '10px' };
    const noAmt = ['potion', 'weapon', 'gear', 'power', 'card'].indexOf(kind) > -1;
    const pick = kind && (this.LOOT_PICK[kind] || kind === 'var');
    const opts = pick ? this.bsLootOpts(kind) : [];
    const curVal = pick ? (opts.some(o => o.value === t.giveVal) ? t.giveVal : ((opts[0] || {}).value || '')) : '';
    const opLabel = { '': '\u2014', open: 'OPEN \u25b2', close: 'CLOSE \u25bc', toggle: 'TOGGLE \u21c5' };
    const stop = e => e.stopPropagation();
    return h('div', { style: { marginTop: '10px', padding: '9px', border: '1px dashed #1e4a5a', borderRadius: '5px' } },
      h('div', { style: Object.assign({}, lab, { fontSize: '9px' }) }, 'WHEN IT ENDS'),
      h('div', { style: lab }, 'GIVE'),
      h('div', { style: { display: 'flex', gap: '6px', flexWrap: 'wrap', marginBottom: '8px' } },
        h('select', { value: kind, onChange: e => { const v = e.target.value; this.mutateTimer(i, c => { c.giveKind = v || null; c.giveVal = null; }); }, style: Object.assign({ flex: '1 1 120px' }, field) },
          [['', 'Nothing']].concat(this.CHEST_REWARDS.map(r => [r[0], r[1]])).map(o => h('option', { key: o[0] || 'none', value: o[0] }, o[1]))),
        kind && !noAmt ? h('input', { type: 'number', min: 1, value: t.giveAmt == null ? 1 : t.giveAmt, onKeyDown: stop, onKeyUp: stop,
          onChange: e => { const v = Math.max(1, Math.round(Number(e.target.value) || 1)); this.setTimerField(i, 'giveAmt', v); }, style: Object.assign({ width: '58px', textAlign: 'center' }, field) }) : null,
        pick ? h('select', { value: curVal, onChange: e => this.setTimerField(i, 'giveVal', e.target.value), style: Object.assign({ flex: '1 1 120px' }, field) },
          opts.map(o => h('option', { key: o.value || 'none', value: o.value }, o.label))) : null),
      h('div', { style: lab }, 'GATES IN THIS ROOM'),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: '5px' } }, this.GATE_CHANNELS.map((gc, ch) => {
        const op = gates[ch] || '', on = !!op;
        return h('button', { key: ch, title: 'Click to cycle: leave alone \u2192 open \u2192 close \u2192 toggle',
          onClick: () => this.mutateTimer(i, c => { const g = Object.assign({}, c.gates || {}); const ops = this.BS_TIMER_GATE_OPS; const nx = ops[(ops.indexOf(g[ch] || '') + 1) % ops.length]; if (nx) g[ch] = nx; else delete g[ch]; c.gates = g; }),
          style: { padding: '6px 2px', borderRadius: '4px', border: '1px solid ' + (on ? gc[0] : '#2b3150'), background: on ? 'rgba(255,255,255,0.06)' : '#20243b', color: gc[0], fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit', lineHeight: 1.4 } },
          gc[1].toUpperCase(), h('br'), h('span', { style: { color: on ? '#f7f3ff' : '#5b6079' } }, opLabel[op]));
      })),
      h('div', { style: { fontSize: '8px', color: '#5b6079', marginTop: '7px', lineHeight: 1.5 } },
        'Gates change in the room the player is in when time runs out. A LOOP timer does this every time round.'));
  }
  onTimerDone(t) {"""

SELF_TEST = r"""      // Build 194: a timer's WHEN IT ENDS gives its prize and sets its gates.
      {
        const keep = { tm: this.state.timers, k: this.keyCount, g: this._gatesOpen, ea: this.execAction };
        let r = [];
        try {
          this.state.timers = [{ id: 'tt194', name: 'Test', giveKind: 'key', giveAmt: 2, gates: { 1: 'open', 2: 'close' } }];
          this.keyCount = 0; this._gatesOpen = { 2: true };
          const done = []; this.execAction = (a) => { done.push(a.do + ':' + a.val); this._gatesOpen[a.val] = a.do === 'open_gate'; };
          this.bsTimerEnd({ id: 'tt194' });
          r = [this.keyCount === 2, this._gatesOpen[1] === true, this._gatesOpen[2] === false, !!this.bsTimerEndEl(0, this.state.timers[0])];
        } finally { this.state.timers = keep.tm; this.keyCount = keep.k; this._gatesOpen = keep.g; this.execAction = keep.ea; }
        ok('timers: WHEN IT ENDS gives the prize and opens / closes gates', JSON.stringify(r) === '[true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.86', color: '#8be0ff', rows: [
          ['Timers do things', 'Logic \u203a TIMERS: each timer has WHEN IT ENDS \u2014 GIVE any prize a chest can hold (with amount and WHICH ONE), and GATES IN THIS ROOM: open, close or toggle each colour channel. A LOOP timer does it every time round.']
        ] },
"""

PATCHES = [
    ("  onTimerDone(t) {", CODE),
    ("    this.fireEvent('timer_done');\n  }", "    this.bsTimerEnd(t);\n    this.fireEvent('timer_done');\n  }"),
    ("      onDelete: () => this.deleteTimer(i)\n    }));",
     "      onDelete: () => this.deleteTimer(i),\n      endEl: this.bsMenuSafe('timer end', () => this.bsTimerEndEl(i, t))\n    }));"),
    ("                            <button onclick=\"{{ t.onHud }}\" style=\"{{ t.hudStyle }}\">SHOW ON HUD</button>\n                          </div>\n",
     "                            <button onclick=\"{{ t.onHud }}\" style=\"{{ t.hudStyle }}\">SHOW ON HUD</button>\n                          </div>\n                          {{ t.endEl }}\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 194 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.85'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.85'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 193 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 194 bundle")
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
