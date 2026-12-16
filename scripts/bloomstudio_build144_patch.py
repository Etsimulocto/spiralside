"""Patch the spiralside.com BloomStudio bundle from build 143 to build 144: a QUESTS panel in the
pause menu, and a title + objective for every quest.

  * Actor -> NPC -> QUEST gets two new lines at the top: TITLE and OBJECTIVE (both shown in the
    pause menu). Blank title = the quest id; blank objective = "<what it counts>  have / need".
  * Pause menu: a QUESTS panel (under MENU by default, side by side) with
      CURRENT   - quests you've accepted: title, who gave it, the objective with live progress,
                  and "Return to <giver>" once it's ready to hand in.
      COMPLETED - finished quests (x N for repeatable ones).
    Quests appear once accepted (talking to the NPC offers and accepts them). The Menu tool's
    preview shows your quests as samples so the panel can be designed before playing.
  * Show / hide / move it in Menu -> PANELS like the others; older menus get it automatically.
  * Three new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build144_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.35", "2.10.36"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "143", "144"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

PATCHES = [
    # ---------------- quest editor: TITLE and OBJECTIVE ----------------
    ("    const questTextRows = curQuest ? [\n      qtxt('Offer line', qLines.offer, 'offer', 'lines'),",
     "    const questTextRows = curQuest ? [\n"
     "      qtxt('Title (pause menu)', curQuest.title, 'title'),\n"
     "      qtxt('Objective (pause menu)', curQuest.goal, 'goal'),\n"
     "      qtxt('Offer line', qLines.offer, 'offer', 'lines'),"),
    # ---------------- pause menu: QUESTS panel ----------------
    ("      panels: [{ id: 'map', on: true }, { id: 'cards', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }],",
     "      panels: [{ id: 'map', on: true }, { id: 'cards', on: true }, { id: 'menu', on: true }, { id: 'quests', on: true }, { id: 'equip', on: true }, { id: 'stats', on: true }],"),
    ("    if (!ps.some(x => x.id === 'cards')) { const mi = ps.findIndex(x => x.id === 'map'); ps.splice(mi >= 0 ? mi + 1 : 0, 0, { id: 'cards', on: true }); }",
     "    if (!ps.some(x => x.id === 'cards')) { const mi = ps.findIndex(x => x.id === 'map'); ps.splice(mi >= 0 ? mi + 1 : 0, 0, { id: 'cards', on: true }); }\n"
     "    if (!ps.some(x => x.id === 'quests')) { const ni = ps.findIndex(x => x.id === 'menu'); ps.splice(ni >= 0 ? ni + 1 : ps.length, 0, { id: 'quests', on: true }); }"),
    ("      cards: () => this.bsMenuCardsPanel(d, preview, panelStyle, h2, textSt)\n    };",
     "      cards: () => this.bsMenuCardsPanel(d, preview, panelStyle, h2, textSt),\n"
     "      quests: () => this.bsMenuQuestsPanel(d, preview, panelStyle, h2, textSt)\n    };"),
    ("    shown.forEach(x => { if (d.layout !== 'stack' && (x.id === 'stats' || x.id === 'cards') && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });",
     "    shown.forEach(x => { if (d.layout !== 'stack' && this.BS_MENU_JOIN.indexOf(x.id) >= 0 && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });"),
    ("    shown.forEach(x => { if ((x.id === 'stats' || x.id === 'cards') && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });",
     "    shown.forEach(x => { if (this.BS_MENU_JOIN.indexOf(x.id) >= 0 && groups.length) groups[groups.length - 1].push(x); else groups.push([x]); });"),
    ("cards: 'CARDS (under the panel above)' };",
     "cards: 'CARDS (under the panel above)', quests: 'QUESTS (under the panel above)' };"),
]

HELPERS = r"""  // ---- Pause menu QUESTS panel (build 144) ----
  BS_MENU_JOIN = ['stats', 'cards', 'quests'];  // side by side: these sit under the panel before them
  bsQuestList() {
    // Every quest in the game (one per NPC): [{ q, giver, color }].
    return (this.state.npcs || []).filter(np => np && this.questOf(np)).map(np => ({ q: np.quest, giver: np.name || 'NPC', color: np.color || '#78a9ff' }));
  }
  bsQuestTitle(q) {
    const t = String(q.title || '').trim();
    if (t) return t;
    return String(q.id || 'Quest').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
  }
  bsQuestGoal(q, prog) {
    // The objective line: the author's text (with {n} = left), else what it counts + have / need.
    const g = String(q.goal || '').trim();
    if (g) return g.split('{n}').join(String(prog.left));
    const bind = (q.need || {}).bind;
    const v = this.countableVars().find(x => x[0] === bind);
    return (v ? v[1] : (bind || 'Goal')).replace(/^\w/, c => c.toUpperCase());
  }
  bsQuestRows(preview) {
    // { current: [...], done: [...] } from the quest variables (the same ones the HUD and Logic read).
    const cur = [], done = [];
    this.bsQuestList().forEach(it => {
      const q = it.q, phase = this.questPhase(q), n = this.questDone(q);
      const prog = this.questProgress(q);
      if (phase === 1) cur.push({ it, prog });
      if (n > 0 && phase !== 1) done.push({ it, n });
    });
    // Editor preview with nothing taken yet: show every quest as a sample.
    if (preview && !cur.length && !done.length) this.bsQuestList().forEach(it => cur.push({ it, prog: this.questProgress(it.q), sample: true }));
    return { current: cur, done };
  }
  bsMenuQuestsPanel(d, preview, panelStyle, h2, textSt) {
    // QUESTS: CURRENT (accepted, with progress) and COMPLETED.
    const h = React.createElement, rows = this.bsQuestRows(preview);
    const accent = this.bsMenuVal('title', 'color', d);
    const sub = txt => this.bsMenuSub(txt, textSt);
    const items = [sub('CURRENT')];
    rows.current.forEach(r => {
      const q = r.it.q, p = r.prog, need = !!(q.need || {}).bind;
      items.push(h('div', { key: 'qc-' + q.id, style: Object.assign({}, textSt, { margin: '6px 0 0', padding: '6px 8px', borderLeft: '3px solid ' + (p.ready ? '#59e391' : accent), background: 'rgba(0,0,0,0.18)', borderRadius: '3px' }) },
        h('div', { style: { display: 'flex', justifyContent: 'space-between', gap: '8px', opacity: 1 } },
          h('span', { style: { color: this.bsMenuVal('button', 'color', d) } }, this.bsQuestTitle(q)),
          need ? h('span', { style: { flex: '0 0 auto', color: p.ready ? '#59e391' : undefined } }, Math.min(p.have, p.count) + ' / ' + p.count) : null),
        h('div', { style: { fontSize: '0.85em', opacity: 0.75, marginTop: '3px' } }, this.bsQuestGoal(q, p)),
        h('div', { style: { fontSize: '0.75em', marginTop: '3px', color: p.ready ? '#59e391' : r.it.color, opacity: p.ready ? 1 : 0.8 } },
          p.ready ? '\u2713 Return to ' + r.it.giver : 'From ' + r.it.giver)));
    });
    if (!rows.current.length) items.push(this.bsMenuLine('qc-none', null, 'No quests yet \u2014 talk to people!', null, textSt, { opacity: 0.5 }));
    items.push(sub('COMPLETED'));
    rows.done.forEach(r => items.push(this.bsMenuLine('qd-' + r.it.q.id, h('span', { style: { color: '#59e391' } }, '\u2713'), this.bsQuestTitle(r.it.q), r.n > 1 ? '\u00d7' + r.n : null, textSt, { opacity: 0.7 })));
    if (!rows.done.length) items.push(this.bsMenuLine('qd-none', null, 'None yet', null, textSt, { opacity: 0.5 }));
    return h('section', { key: 'quests', style: panelStyle }, h2('QUESTS'), items);
  }
  bsMenuPanelsFix(list) {"""

# Three checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // QUESTS panel (2.10.36): accepted -> CURRENT with progress; done -> COMPLETED; older menus gain it.
      {
        const keep = { npcs: this.state.npcs, md: this.state.menuDesign, v: this._vars };
        this.state.npcs = [{ id: 'qa', name: 'Wise Woman', color: '#59e391', quest: { id: 'qt1', title: 'Mushroom Hunt', goal: 'Find {n} more mushrooms', need: { bind: 'coins', count: 3 }, take: true } },
          { id: 'qb', name: 'Smith', quest: { id: 'qt2', need: { bind: 'coins', count: 1 }, take: true } }];
        this._vars = Object.assign({}, keep.v || {}, { quest_qt1: 1, quest_qt2: 2, quest_qt2_done: 1 });
        const r = this.bsQuestRows(false);
        ok('quests: an accepted quest is CURRENT with its giver', r.current.length === 1 && r.current[0].it.giver === 'Wise Woman' && this.bsQuestTitle(r.current[0].it.q) === 'Mushroom Hunt', r.current.map(x => x.it.q.id));
        ok('quests: a finished quest is COMPLETED (title falls back to the id)', r.done.length === 1 && this.bsQuestTitle(r.done[0].it.q) === 'Qt2', r.done.map(x => x.it.q.id));
        this.state.menuDesign = { panels: [{ id: 'map', on: true }, { id: 'menu', on: true }, { id: 'equip', on: true }] };
        const ids = this.bsMenuDesign().panels.map(p => p.id);
        ok('quests: older menus gain QUESTS under MENU', ids.indexOf('quests') === ids.indexOf('menu') + 1, ids);
        this.state.npcs = keep.npcs; this.state.menuDesign = keep.md; this._vars = keep.v;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.36', color: '#f8d66d', rows: [
          ['QUESTS in the pause menu', 'A QUESTS panel lists CURRENT quests (who gave it, the objective, live progress, \u201cReturn to \u2026\u201d when ready) and COMPLETED ones. Quests appear once you accept them.'],
          ['Quest title & objective', 'Actor \u2192 NPC \u2192 QUEST has TITLE and OBJECTIVE lines for the pause menu ({n} = how many are left).']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 144 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    patch("  bsMenuPanelsFix(list) {", HELPERS)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.35'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.35'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 143 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 144 bundle")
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
