"""Patch the spiralside.com BloomStudio bundle from build 184 to build 185: published DEMO games in FILES.

  The Architect's FILE 3 (BloomTest) is now a public demo. Anyone opening BloomStudio sees a gold
  DEMO row at the top of Project > FILES. LOAD pulls the newest cloud copy of that file, so every
  SAVE the maker presses on FILE 3 is what testers get next time they load. Nobody's own FILES are
  touched.

  Supabase side (already applied as migration bloom_published_demo_slots):
    bloom_published table (admin-managed list of public (owner, slot) games) + two read-only
    functions, bloom_published_list() and bloom_published_get(id), callable signed in or out.

  Engine side:
  * bsPubRpc: calls those functions through the Spiralside shell's Supabase client when present,
    otherwise straight over REST with the public key (same path feedback uses).
  * bsPubList: cached list, refreshed at most once a minute while FILES is open.
  * bsPubRows: the DEMO rows (gold, LOAD only). For the maker the row says it is their FILE N.
  * bsPubLoad + bsApplyProject: confirm, fetch, load (same load steps as a FILE; saveUid kept, so
    a tester's game progress survives demo updates).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build185_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.76", "2.10.77"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "184", "185"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Published DEMO games (build 185) ----
  bsPubSb() {
    // The Spiralside shell's signed-in Supabase client, in this frame or the parent (null when standalone).
    let sb = null;
    try { sb = Component.shellSb(window); } catch (e) {}
    try { if (!sb && window.parent && window.parent !== window) sb = Component.shellSb(window.parent); } catch (e) {}
    return sb;
  }
  async bsPubRpc(fn, args) {
    // Call a public read-only database function. Shell client first (knows who you are), REST otherwise.
    const sb = this.bsPubSb();
    if (sb && typeof sb.rpc === 'function') { const r = await sb.rpc(fn, args || {}); if (r && r.error) throw r.error; return r ? r.data : null; }
    const resp = await fetch(Component.FB_URL + '/rest/v1/rpc/' + fn, { method: 'POST',
      headers: { 'Content-Type': 'application/json', 'apikey': Component.FB_KEY, 'Authorization': 'Bearer ' + Component.FB_KEY },
      body: JSON.stringify(args || {}) });
    if (!resp.ok) throw new Error('HTTP ' + resp.status);
    return resp.json();
  }
  bsPubList() {
    // Cached list of published games; refetched at most once a minute (re-renders when it lands).
    const now = Date.now();
    if (!this._pubBusy && now - (this._pubAt || 0) > 60000) {
      this._pubBusy = true; this._pubAt = now;
      this.bsPubRpc('bloom_published_list').then(rows => { this._pub = Array.isArray(rows) ? rows : []; this._pubBusy = false; this.forceUpdate(); })
        .catch(() => { this._pubBusy = false; });
    }
    return this._pub || [];
  }
  bsPubRows(btnBase) {
    // Gold DEMO rows for the FILES list. LOAD only: a demo can't be saved over or erased.
    return this.bsPubList().map(p => {
      const dt = new Date(p.updated_at || 0);
      const when = dt.toLocaleDateString() + ' ' + dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      return {
        n: '\u25c6', filled: true, label: 'DEMO \u00b7 ' + (p.label || 'Game'),
        meta: (p.mine ? 'public \u00b7 from your FILE ' + p.slot + ' \u00b7 ' : 'always the newest \u00b7 ') + when,
        onSave: () => {}, onErase: () => {}, onLoad: () => this.bsPubLoad(p),
        rowStyle: 'padding:7px 8px;border-radius:4px;border:1px solid #6b5520;background:rgba(248,214,109,0.07)',
        numStyle: 'flex:0 0 auto;width:17px;height:17px;border-radius:3px;display:flex;align-items:center;justify-content:center;font-size:9px;color:#f8d66d;border:1px solid #6b5520',
        nameStyle: 'font-size:9px;color:#f8d66d;white-space:nowrap;overflow:hidden;text-overflow:ellipsis',
        saveStyle: 'display:none', eraseStyle: 'display:none',
        loadStyle: btnBase + 'border:1px solid #6b5520;background:rgba(248,214,109,0.12);color:#f8d66d'
      };
    });
  }
  bsPubLoad(p) {
    // Fetch the newest copy of a published game and open it (your own FILES are not touched).
    if (!window.confirm('Load the ' + (p.label || 'demo') + ' demo? This replaces everything you have open now. Your own FILES stay as they are.')) return;
    this.log('Loading the ' + (p.label || 'demo') + ' demo\u2026', '#f8d66d');
    this.bsPubRpc('bloom_published_get', { p_id: p.id }).then(d => {
      if (!d || typeof d !== 'object' || !Array.isArray(d.rooms) || !d.rooms.length) { this.log('The ' + (p.label || '') + ' demo isn\u2019t available right now.', '#ff6f91'); return; }
      this._pubAt = 0;
      this.bsApplyProject(d, 'Loaded demo \u00b7 ' + (p.label || d.slotName || 'game'));
    }).catch(() => this.log('Couldn\u2019t reach the demo \u2014 check your connection and try again.', '#ff6f91'));
  }
  bsApplyProject(saved, msg) {
    // Open a saved project: the same steps a FILE load uses.
    if (this.state.running) this.stopPlay();
    const base = Component.defaults();
    Component.PROJECT_KEYS.forEach(k => { if (saved[k] !== undefined) base[k] = saved[k]; });
    base.saveUid = saved.saveUid || this.bsNewSaveUid();
    if (saved.settings) base.settings = Object.assign({}, base.settings, saved.settings);
    if (saved.boss) base.boss = Component.bossFromSaved(saved.boss, base.boss);
    base.running = false; base.paused = false;
    base.projectMessage = msg;
    this.setState(base);
    setTimeout(() => { this.ensureBossDialogues(); this.saveState(); }, 0);
    this.log(msg, '#f8d66d');
  }
  loadProjSlot(n) {"""

SELF_TEST = r"""      // Build 185: a published game becomes a gold, load-only DEMO row.
      {
        const keep = { p: this._pub, a: this._pubAt, b: this._pubBusy };
        let rows = [];
        try { this._pub = [{ id: 'demo', label: 'Test', slot: 3, updated_at: '2026-12-18T16:00:00Z', mine: false }]; this._pubAt = Date.now(); this._pubBusy = false; rows = this.bsPubRows(''); }
        finally { this._pub = keep.p; this._pubAt = keep.a; this._pubBusy = keep.b; }
        ok('published demo shows as a load-only DEMO row', rows.length === 1 && rows[0].label === 'DEMO \u00b7 Test' && rows[0].saveStyle === 'display:none' && typeof rows[0].onLoad === 'function', rows.map(r => r.label));
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.77', color: '#f8d66d', rows: [
          ['Demo games', 'Project \u203a FILES now starts with a gold DEMO row. LOAD always opens the newest version the maker saved \u2014 no downloads. Your own FILES aren\u2019t touched.']
        ] },
"""

PATCHES = [
    ("  loadProjSlot(n) {", CODE),
    ("    }) : [];\n    const templates = this.getTemplates().map(",
     "    }) : [];\n    if (s.projectOpen && !s.running) projSlots.unshift(...this.bsPubRows(btnBase));\n    const templates = this.getTemplates().map("),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 185 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.76'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.76'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 184 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 185 bundle")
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
