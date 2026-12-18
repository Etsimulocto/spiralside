"""Patch the spiralside.com BloomStudio bundle from build 186 to build 187: FILES move to IndexedDB + cloud copy always made.

  Before: the 10 project FILES lived in localStorage, which a browser caps at about 5 MB for the
  whole spiralside.com site. Real games are 1.5 MB+ each, so a third file plus the autosave filled
  it and SAVE failed with "exceeded the quota". The failed save also returned BEFORE the cloud
  backup, so the public DEMO (which reads the cloud copy) never updated.

  Now:
  * FILES live in IndexedDB ('bloomstudio-files' / 'slots'; hundreds of MB available), read through
    an in-memory cache (_slotCache) so the FILES list never re-parses megabytes per render.
  * bsFilesBoot (at startup) loads the cache and moves any old localStorage FILES into IndexedDB
    (newer savedAt wins), then deletes the localStorage copies, freeing that space for the autosave.
  * No IndexedDB (rare private modes): the old localStorage path is used unchanged.
  * SAVE always sends the cloud copy, even if the local write fails, and says so.
  * Loading a FILE works on a copy, so later edits can't change the cached file.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build187_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.78", "2.10.79"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "186", "187"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- FILES live in IndexedDB (build 187): localStorage is only ~5 MB for the whole site ----
  bsFilesDb() {
    // One shared open of the 'bloomstudio-files' database (store 'slots', key = FILE number).
    if (this._fdb) return this._fdb;
    this._fdb = new Promise((res, rej) => {
      try {
        if (!window.indexedDB) { rej(new Error('no IndexedDB')); return; }
        const rq = window.indexedDB.open('bloomstudio-files', 1);
        rq.onupgradeneeded = () => { try { rq.result.createObjectStore('slots'); } catch (e) {} };
        rq.onsuccess = () => res(rq.result);
        rq.onerror = () => rej(rq.error || new Error('IndexedDB open failed'));
        rq.onblocked = () => rej(new Error('IndexedDB blocked'));
      } catch (e) { rej(e); }
    });
    this._fdb.catch(() => {});
    return this._fdb;
  }
  bsFilesTx(fn) {
    // Run fn(store) in a readwrite transaction; resolves when it has been committed.
    return this.bsFilesDb().then(db => new Promise((res, rej) => {
      const tx = db.transaction('slots', 'readwrite');
      fn(tx.objectStore('slots'));
      tx.oncomplete = () => res(true);
      tx.onerror = () => rej(tx.error || new Error('write failed'));
      tx.onabort = () => rej(tx.error || new Error('write aborted (storage full?)'));
    }));
  }
  bsFilesBoot() {
    // Load every FILE into memory; move old localStorage FILES over (newer save wins), then free them.
    if (this._filesBoot) return this._filesBoot;
    this._filesBoot = this.bsFilesDb().then(db => new Promise((res, rej) => {
      const got = {};
      const tx = db.transaction('slots', 'readonly');
      const cur = tx.objectStore('slots').openCursor();
      cur.onsuccess = () => { const c = cur.result; if (c) { got[c.key] = c.value; c.continue(); } };
      tx.oncomplete = () => res(got);
      tx.onerror = () => rej(tx.error);
    })).then(async (got) => {
      const cache = Object.assign({}, got);
      let moved = 0;
      for (let n = 1; n <= 10; n++) {
        let raw = null;
        try { raw = localStorage.getItem(this.projSlotKey(n)); } catch (e) {}
        if (!raw) continue;
        let v = null;
        try { v = JSON.parse(raw); } catch (e) {}
        if (v && (cache[n] == null || (v.savedAt || 0) > (cache[n].savedAt || 0))) {
          try { await this.bsFilesTx(st => st.put(v, n)); cache[n] = v; moved++; } catch (e) { continue; }
        }
        try { localStorage.removeItem(this.projSlotKey(n)); } catch (e) {}
      }
      this._slotCache = cache; this._filesIdb = true;
      if (moved) this.log('FILES moved to roomier browser storage (' + moved + ' file' + (moved > 1 ? 's' : '') + ') \u2014 saving won\u2019t run out of space now.', '#59e391');
      this.forceUpdate();
      return true;
    }).catch(() => { this._filesIdb = false; return false; });
    return this._filesBoot;
  }
  bsSlotPut(n, data) {
    // Store a FILE: memory cache now, IndexedDB in the background. Resolves to an error message or null.
    if (!this._filesIdb) {
      try {
        localStorage.setItem(this.projSlotKey(n), JSON.stringify(data));
        if (localStorage.getItem(this.projSlotKey(n)) == null) return Promise.resolve('write did not stick');
        return Promise.resolve(null);
      } catch (e) { return Promise.resolve((e && e.message) ? e.message : 'storage blocked'); }
    }
    let copy = data;
    try { copy = JSON.parse(JSON.stringify(data)); } catch (e) {}
    this._slotCache[n] = copy;
    return this.bsFilesTx(st => st.put(copy, n)).then(() => null)
      .catch(e => { delete this._slotCache[n]; this.forceUpdate(); return (e && e.message) ? e.message : 'storage blocked'; });
  }
  bsSlotDel(n) {
    // Remove a FILE everywhere it could live.
    try { localStorage.removeItem(this.projSlotKey(n)); } catch (e) {}
    if (this._slotCache) delete this._slotCache[n];
    if (this._filesIdb) this.bsFilesTx(st => st.delete(n)).catch(() => {});
  }
  projSlotKey(n) {"""

SELF_TEST = r"""      // Build 187: FILES read from the in-memory cache when IndexedDB is on, and loads get a copy.
      {
        const keep = { c: this._slotCache, i: this._filesIdb };
        let r = [];
        try {
          this._slotCache = { 7: { slotName: 'Cached', rooms: [{ name: 'A' }] } }; this._filesIdb = true;
          const a = this.readProjSlot(7), b = this.readProjSlot(7, true);
          r = [a && a.slotName === 'Cached', b !== a && b.rooms[0] !== a.rooms[0], this.readProjSlot(8) === null];
        } finally { this._slotCache = keep.c; this._filesIdb = keep.i; }
        ok('FILES come from IndexedDB cache; a load gets its own copy', JSON.stringify(r) === '[true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.79', color: '#59e391', rows: [
          ['Room for big games', 'FILES now live in the browser\u2019s large storage, so SAVE no longer fails with \u201cexceeded the quota\u201d. Old files move over by themselves.'],
          ['Cloud copy always', 'SAVE sends the cloud backup even if this computer can\u2019t store the file \u2014 so a published DEMO always gets your latest.']
        ] },
"""

PATCHES = [
    ("  projSlotKey(n) {", CODE),
    # Read from the cache when IndexedDB is on; fresh=true returns a private copy for loading.
    ("  readProjSlot(n) { try { return JSON.parse(localStorage.getItem(this.projSlotKey(n)) || 'null'); } catch (e) { return null; } }\n",
     "  readProjSlot(n, fresh) {\n"
     "    if (this._filesIdb && this._slotCache) {\n"
     "      const v = this._slotCache[n];\n"
     "      if (v == null) return null;\n"
     "      if (!fresh) return v;\n"
     "      try { return JSON.parse(JSON.stringify(v)); } catch (e) { return null; }\n"
     "    }\n"
     "    try { return JSON.parse(localStorage.getItem(this.projSlotKey(n)) || 'null'); } catch (e) { return null; }\n"
     "  }\n"),
    # SAVE: store through bsSlotPut, and send the cloud copy whatever happens locally.
    ("""    let failMsg = null;
    try {
      localStorage.setItem(this.projSlotKey(n), JSON.stringify(data));
      if (localStorage.getItem(this.projSlotKey(n)) == null) failMsg = 'write did not stick';
    } catch (e) { failMsg = (e && e.message) ? e.message : 'storage blocked'; }
    if (failMsg) {
      this.setState({ projectMessage: '\\u26a0 SAVE FAILED \\u2014 ' + failMsg });
      this.log('\\u26a0 FILE ' + n + ' SAVE FAILED \\u2014 ' + failMsg + '. Storage may be full or blocked; use EXPORT (.bloom.json) to keep your work!', '#ff6f91');
      return;
    }
    this.setState({ projectMessage: 'Saved \u2192 FILE ' + n });
    this.log('Project saved to FILE ' + n + ' \\u00b7 ' + data.slotName, '#59e391');
    this.cloudSaveSlot(data, n);
""",
     """    this.cloudSaveSlot(data, n);
    this.forceUpdate();
    this.bsSlotPut(n, data).then(failMsg => {
      if (failMsg) {
        this.setState({ projectMessage: '\\u26a0 SAVED TO CLOUD ONLY \\u2014 ' + failMsg });
        this.log('\\u26a0 FILE ' + n + ' couldn\\u2019t be stored on this computer (' + failMsg + '). The cloud copy was still sent; use BACKUP (.bloom.json) to be safe!', '#ff6f91');
        return;
      }
      this.setState({ projectMessage: 'Saved \\u2192 FILE ' + n });
      this.log('Project saved to FILE ' + n + ' \\u00b7 ' + data.slotName, '#59e391');
    });
"""),
    ("              try { localStorage.setItem(this.projSlotKey(n), JSON.stringify(d)); } catch (e) {}\n",
     "              this.bsSlotPut(n, d);\n"),
    ("  loadProjSlot(n) {\n    const saved = this.readProjSlot(n);\n",
     "  loadProjSlot(n) {\n    const saved = this.readProjSlot(n, true);\n"),
    ("    try { localStorage.removeItem(this.projSlotKey(n)); } catch (e) {}\n    this.forceUpdate();\n",
     "    this.bsSlotDel(n);\n    this.forceUpdate();\n"),
    ("    this.log('BloomDesktop v' + Component.ENGINE + ' online.', '#59e391');\n",
     "    this.log('BloomDesktop v' + Component.ENGINE + ' online.', '#59e391');\n    this.bsFilesBoot();\n"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 187 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.78'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.78'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 186 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 187 bundle")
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
