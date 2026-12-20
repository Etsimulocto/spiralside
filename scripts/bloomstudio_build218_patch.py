"""Patch the spiralside.com BloomStudio bundle from build 217 to build 218: END CREDITS images + game stats.

  Pictures:
  * "[img:Name]" on its own line in the credits text rolls a picture there (an image-library picture
    by name, or a project sprite by name - crisp pixels). + INSERT IMAGE adds the line for you.
  * BACKGROUND IMAGE behind the whole roll (library picker) with DIM.
  Game stats:
  * Every save file now keeps a play-through record: play time, enemies defeated, bosses beaten,
    coins found, rooms explored, cards found, times fallen (saved / loaded with the file).
  * The credits show it as a "THE ADVENTURE" block - where "[stats]" sits in the text, else just
    before the final heading. SHOW STATS on / off, heading text and a toggle per stat. Stats that
    do not apply to the game (no bosses, no coins...) are skipped.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build218_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.11.9", "2.12.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "217", "218"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Play-through stats + credits pictures (build 218) ----
  bsStats() {
    // The play-through record lives in the collected record, so it saves / loads / resets with the file.
    this._collected = this._collected || {};
    if (!this._collected.__stats || typeof this._collected.__stats !== 'object') this._collected.__stats = {};
    return this._collected.__stats;
  }
  bsStatAdd(k, n) { const S = this.bsStats(); S[k] = (Number(S[k]) || 0) + (n == null ? 1 : n); }
  static CRED_STATS = [['time', 'PLAY TIME'], ['kills', 'ENEMIES DEFEATED'], ['bosses', 'BOSSES BEATEN'], ['coins', 'COINS FOUND'], ['rooms', 'ROOMS EXPLORED'], ['cards', 'CARDS FOUND'], ['deaths', 'TIMES FALLEN']];
  bsCredStatRows() {
    // [label, value] rows for the credits; skips what this game does not have.
    const s = this.state, S = (this._collected || {}).__stats || {}, C = this.bsCredD(), hide = C.statsHide || {};
    const rooms = (s.rooms || []).map((r, i) => i === s.roomIndex ? Object.assign({}, r, { entities: s.entities }) : r);
    const count = (ty) => rooms.reduce((a, r) => a + ((r && r.entities) || []).filter(e => e.type === ty).length, 0);
    const coinsT = count('coin'), cardsT = count('card'), bossT = rooms.reduce((a, r) => a + ((r && r.entities) || []).filter(e => e.type === 'boss' || e.boss).length, 0);
    const coll = this._collected || {}, cardsGot = Object.keys(coll).filter(k => /:card$/.test(k)).length;
    const seen = Object.keys(coll.__seen || {}).length || (s.running ? 1 : 0);
    const t = Math.round(Number(S.time) || 0), hh = Math.floor(t / 3600), mm = Math.floor(t / 60) % 60, ss = t % 60;
    const time = (hh ? hh + ':' + String(mm).padStart(2, '0') : String(mm)) + ':' + String(ss).padStart(2, '0');
    const all = { time: time, kills: String(Number(S.kills) || 0), bosses: bossT ? (Number(S.bosses) || 0) + ' / ' + bossT : null, coins: coinsT ? (Number(S.coins) || 0) + ' / ' + coinsT : null,
      rooms: (s.rooms || []).length > 1 ? Math.min(seen, (s.rooms || []).length) + ' / ' + (s.rooms || []).length : null, cards: cardsT ? cardsGot + ' / ' + cardsT : null, deaths: String(Number(S.deaths) || 0) };
    return Component.CRED_STATS.filter(([k]) => !hide[k] && all[k] != null).map(([k, l]) => [l, all[k]]);
  }
  bsCredImg(name) {
    // [img:Name] -> an image-library picture (name or id), else a project sprite by name.
    const n = String(name || '').trim().toLowerCase(); if (!n) return null;
    const lib = this.state.imageLib || [], x = lib.find(e => e && ((e.name || '').toLowerCase() === n || e.id === name.trim()));
    if (x) return { url: x.url, pixel: false };
    const si = (this.state.sprites || []).findIndex(sp => sp && (sp.name || '').toLowerCase() === n);
    if (si >= 0 && this.spriteHasArt(si)) return { url: this.spriteDataURL(si, 0), pixel: true };
    return null;
  }
  bsCredInsert(line) {
    // Add a line to the credits text, before a final "# ..." heading when there is one.
    const L = this.bsCredText().split('\n');
    let at = L.length; for (let i = L.length - 1; i >= 0; i--) { const t = L[i].trim(); if (!t) continue; if (t.indexOf('# ') === 0) at = i; break; }
    L.splice(at, 0, line, '');
    this.bsCredSet({ text: L.join('\n') });
    this.log('Credits \u2190 ' + line, '#f8d66d');
  }
"""

SELF_TEST = r"""      // Build 218: credits [img:] / [stats] lines and the play-through record.
      {
        const keep = this._collected; let r = [];
        try {
          this._collected = {};
          this.bsStatAdd('kills'); this.bsStatAdd('kills'); this.bsStatAdd('time', 75);
          const L = this.bsCredLines('# A\n[img:Hero]\n[stats]\nx'), rows = this.bsCredStatRows();
          r = [L[1].k === 'img' && L[1].a === 'Hero', L[2].k === 'stats', rows.some(x => x[0] === 'ENEMIES DEFEATED' && x[1] === '2'), rows.some(x => x[0] === 'PLAY TIME' && x[1] === '1:15')];
        } finally { this._collected = keep; }
        ok('credits: picture + stats lines, play-through record', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.12.0', color: '#d85cff', rows: [
          ['Credits pictures', 'END CREDITS: put [img:Name] on its own line to roll a picture (image library or a sprite) \u2014 \uff0b INSERT IMAGE adds it for you. A BACKGROUND IMAGE can sit behind the whole roll.'],
          ['Game stats', 'Every save file keeps a play-through record (time, enemies, bosses, coins, rooms, cards, falls). The credits show it as THE ADVENTURE \u2014 where [stats] is in the text, or just before the last heading.']
        ] },
"""

EDIT_ROWS = r"""        h('div', { key: 'img', style: { display: 'flex', gap: '4px', margin: '6px 0' } }, this.bsLibPickEl('', ref => { const x = (this.state.imageLib || []).find(e => 'lib:' + e.id === ref); if (x) this.bsCredInsert('[img:' + (x.name || x.id) + ']'); }, 1024, '#f8d66d', '\uff0b INSERT IMAGE\u2026')),
        lab('BACKGROUND IMAGE'),
        h('div', { key: 'bgi', style: { display: 'flex', gap: '4px' } }, this.bsLibPickEl(C.bgImg, ref => this.bsCredSet({ bgImg: ref }), 1280, '#f8d66d', 'none'), C.bgImg ? btn('\u2715', () => this.bsCredSet({ bgImg: null }), '#ff6f91') : null),
        C.bgImg ? slider('cdim', 'DIM', 0, 0.9, 0.05, v => Math.round(v * 100) + '%', C.bgDim == null ? 0.45 : Number(C.bgDim), x => this.bsCredSet({ bgDim: x })) : null,
        lab('GAME STATS'),
        chips([chip(C.stats !== false ? 'SHOW STATS' : 'NO STATS', C.stats !== false, () => this.bsCredSet({ stats: C.stats === false })), chip('\uff0b [stats] HERE', false, () => this.bsCredInsert('[stats]'))]),
        C.stats !== false ? h('input', { key: 'sh', value: C.statsHead == null ? 'THE ADVENTURE' : C.statsHead, placeholder: 'heading', onKeyDown: stop, onChange: e => this.bsCredSet({ statsHead: e.target.value }), style: Object.assign({}, inSt, { marginTop: '5px' }) }) : null,
        C.stats !== false ? h('div', { key: 'sk', style: { display: 'flex', flexWrap: 'wrap', gap: '3px', marginTop: '5px' } }, Component.CRED_STATS.map(([k, l]) => { const on = !(C.statsHide || {})[k]; return h('button', { key: k, onClick: () => this.bsCredSet({ statsHide: Object.assign({}, C.statsHide || {}, { [k]: on }) }), title: on ? 'Shown in the credits' : 'Hidden',
          style: { padding: '3px 6px', border: '1px solid ' + (on ? '#f8d66d' : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(248,214,109,0.1)' : '#20243b', color: on ? '#f8d66d' : '#6c7090', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, l); })) : null,
"""

STATS_BLOCK = r"""      : l.k === 'img' ? (() => { const im = this.bsCredImg(l.a); return im ? h('img', { key: i, src: im.url, alt: '', style: { display: 'block', margin: '0.8em auto', maxWidth: 'min(60vw, 440px)', maxHeight: '42vh', width: im.pixel ? 'min(30vw, 192px)' : 'auto', imageRendering: im.pixel ? 'pixelated' : 'auto' } }) : h('div', { key: i, style: { height: '0.5em' } }); })()
      : l.k === 'stats' ? h('div', { key: i, style: { margin: '1em auto', maxWidth: '520px' } },
          (C.statsHead == null ? 'THE ADVENTURE' : C.statsHead) ? h('div', { style: { fontSize: '1.4em', color: C.head, letterSpacing: '0.12em', margin: '0.4em 0 0.6em', textShadow: '0 0 12px ' + C.head } }, C.statsHead == null ? 'THE ADVENTURE' : C.statsHead) : null,
          this.bsCredStatRows().map(([lb, v], j) => h('div', { key: j, style: { display: 'flex', justifyContent: 'space-between', gap: '1em', padding: '0.25em 0', borderBottom: '1px dashed rgba(255,255,255,0.12)' } },
            h('span', { style: { fontSize: '0.75em', opacity: 0.7, letterSpacing: '0.15em' } }, lb), h('span', { style: { fontSize: '1em', color: C.head } }, v))))
      : h('div', { key: i, style: { fontSize: '1em', margin: '0.3em 0' } }, l.a));"""

PATCHES = [
    ("  bsCreditsOn() {", CODE + "  bsCreditsOn() {"),
    ("BS_CRED_DEF = { on: true, text: null, speed: 30, bg: '#05070d', color: '#e7e2f5', head: '#f8d66d', font: '' };",
     "BS_CRED_DEF = { on: true, text: null, speed: 30, bg: '#05070d', color: '#e7e2f5', head: '#f8d66d', font: '', stats: true, bgImg: null, bgDim: 0.45 };"),
    # Lines: [img:Name] and [stats].
    ("      if (t.indexOf('# ') === 0) return { k: 'head', a: t.slice(2) };",
     "      const im = /^\\[img:(.+)\\]$/i.exec(t); if (im) return { k: 'img', a: im[1] };\n      if (/^\\[stats\\]$/i.test(t)) return { k: 'stats' };\n      if (t.indexOf('# ') === 0) return { k: 'head', a: t.slice(2) };"),
    # Render: pictures, stats, background image; stats auto-placed when there is no [stats] line.
    ("      : h('div', { key: i, style: { fontSize: '1em', margin: '0.3em 0' } }, l.a));", STATS_BLOCK),
    ("    const h = React.createElement, C = this.bsCredD(), lines = this.bsCredLines(this.bsCredText());",
     "    const h = React.createElement, C = this.bsCredD(), lines = this.bsCredLines(this.bsCredText());\n"
     "    if (C.stats !== false && !lines.some(l => l.k === 'stats')) { let at = lines.length; for (let j = lines.length - 1; j >= 0; j--) { if (lines[j].k === 'gap') continue; if (lines[j].k === 'head') at = j; break; } lines.splice(at, 0, { k: 'stats' }, { k: 'gap' }); }\n"
     "    const bgU = this.bsImgSrc(C.bgImg);"),
    ("      h('style', null, '@keyframes bsCredRoll{from{transform:translateY(0)}to{transform:translateY(calc(-100% - 100vh))}}'),",
     "      h('style', null, '@keyframes bsCredRoll{from{transform:translateY(0)}to{transform:translateY(calc(-100% - 100vh))}}'),\n"
     "      bgU ? h('div', { style: { position: 'absolute', inset: 0, backgroundImage: 'url(' + bgU + ')', backgroundSize: 'cover', backgroundPosition: 'center', pointerEvents: 'none' } }) : null,\n"
     "      bgU ? h('div', { style: { position: 'absolute', inset: 0, background: 'rgba(0,0,0,' + (C.bgDim == null ? 0.45 : Number(C.bgDim)) + ')', pointerEvents: 'none' } }) : null,"),
    # Editor rows.
    ("        h('div', { key: 'h', style: { fontSize: '9px', color: '#7a7f9c', margin: '5px 0' } }, '# HEADING \\u00b7 Role | Name \\u00b7 plain \\u00b7 blank = space'),",
     "        h('div', { key: 'h', style: { fontSize: '9px', color: '#7a7f9c', margin: '5px 0', lineHeight: 1.5 } }, '# HEADING \\u00b7 Role | Name \\u00b7 plain \\u00b7 blank = space \\u00b7 [img:Name] picture \\u00b7 [stats] game stats'),"),
    ("        slider('cspeed', 'ROLL', 8, 180, 1, v => v + 's', Number(C.speed) || 30, x => this.bsCredSet({ speed: x })),",
     EDIT_ROWS + "        slider('cspeed', 'ROLL', 8, 180, 1, v => v + 's', Number(C.speed) || 30, x => this.bsCredSet({ speed: x })),"),
    # Stat hooks.
    ("    this._last = t;\n    this._assignPads();", "    this._last = t;\n    if (!this.state.paused && !this.state.dialogue) this.bsStatAdd('time', dt / (this.roomSpeedAt(this.state.roomIndex) || 1));\n    this._assignPads();"),
    ("c.got = true; this.score += 1; this.sfx('coin');", "c.got = true; this.score += 1; this.sfx('coin'); this.bsStatAdd('coins');"),
    ("this.handleDeathDrop(en, t); this._kills = (this._kills || 0) + 1;", "this.handleDeathDrop(en, t); this._kills = (this._kills || 0) + 1; this.bsStatAdd('kills');"),
    ("this.fireEvent('defeat_boss', { bossId: en.bossId || 'boss_1', last: lastOne });", "this.bsStatAdd('bosses'); this.fireEvent('defeat_boss', { bossId: en.bossId || 'boss_1', last: lastOne });"),
    ("  respawnOrGameOver() {\n", "  respawnOrGameOver() {\n    this.bsStatAdd('deaths');\n"),
    # Library uses: credits background + [img:Name] lines.
    ("    const T = this.state.titleDesign || {}; ref(T.logo); ref(T.bgImg); ref(T.ovImg);",
     "    const T = this.state.titleDesign || {}; ref(T.logo); ref(T.bgImg); ref(T.ovImg);\n"
     "    const CR = this.state.credits || {}; ref(CR.bgImg);\n"
     "    String(CR.text || '').split('\\n').forEach(l => { const m = /^\\s*\\[img:(.+)\\]\\s*$/i.exec(l); if (m) { const nm = m[1].trim().toLowerCase(); const x = (lib || []).find(e => e && ((e.name || '').toLowerCase() === nm || e.id === m[1].trim())); if (x) add(x.id); } });"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 218 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.9'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.11.9'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 217 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 218 bundle")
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
