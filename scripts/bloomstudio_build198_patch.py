"""Patch the spiralside.com BloomStudio bundle from build 197 to build 198: cloud autosave uploads far less.

  Supabase warned the project is burning its Disk IO budget. Cause: the cloud autosave (slot 0)
  uploaded the WHOLE project (~1.5 MB for a real game) at most every 5 seconds while editing -
  up to ~700 full rewrites of the row an hour, per person.

  Now:
  * At most one upload every 60 seconds (the first one 5 s after a change, as before).
  * Skipped when nothing changed since the last successful upload (a quick fingerprint of the data).
  * Switching tabs / closing the page sends any pending change straight away, so nothing waits.
  * Local autosave and SAVE on a FILE are unchanged (FILE SAVE still uploads at once).
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build198_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.89", "2.10.90"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "197", "198"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The whole old queueCloudSave method (5 s debounce, uploads every time).
OLD_QCS = "  queueCloudSave() {\n    if (!Component.cloudHook('bloomstudioCloudSave')) return;\n    if (this._cloudT) return;\n    this._cloudT = setTimeout(() => {\n      this._cloudT = null;\n      try {\n        const cloudSave = Component.cloudHook('bloomstudioCloudSave');\n        if (!cloudSave) return;\n        Promise.resolve(cloudSave(this.projectData(), 0, Component.ENGINE)).then((ok) => {\n          // Contract: true = saved; false = generic failure; 'bloom_slot_cap' = cap hit\n          // (truthy string \u2014 never treat as success). Slot 0 is never capped, but be strict.\n          if (ok === true && !this._cloudLogged) { this._cloudLogged = true; this.log('\\u2601 Cloud sync on \\u00b7 project saved to your Spiralside account.', '#78a9ff'); }\n        }).catch(() => {});\n      } catch (e) {}\n    }, 5000);\n  }\n"

NEW_QCS = r"""  // Cloud autosave (build 198): at most once a minute, only when something changed, and flushed
  // right away when the page is hidden or closed. ~1.5 MB per upload is why this matters.
  static CLOUD_EVERY = 60000;
  bsCloudSig(data) {
    // Cheap fingerprint of the project (length + FNV-1a of the JSON), to skip identical uploads.
    let str = '';
    try { str = JSON.stringify(data); } catch (e) { return String(Math.random()); }
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); }
    return str.length + ':' + (h >>> 0);
  }
  bsCloudUpload() {
    // Send the project to cloud slot 0 now, unless it is identical to the last successful upload.
    this._cloudT = null;
    try {
      const cloudSave = Component.cloudHook('bloomstudioCloudSave');
      if (!cloudSave) return;
      const data = this.projectData(), sig = this.bsCloudSig(data);
      if (sig === this._cloudSig) return;
      this._cloudAt = Date.now();
      Promise.resolve(cloudSave(data, 0, Component.ENGINE)).then((ok) => {
        // Contract: true = saved; false = generic failure; 'bloom_slot_cap' = cap hit
        // (truthy string - never treat as success). Slot 0 is never capped, but be strict.
        if (ok === true) {
          this._cloudSig = sig;
          if (!this._cloudLogged) { this._cloudLogged = true; this.log('\u2601 Cloud sync on \u00b7 project saved to your Spiralside account.', '#78a9ff'); }
        }
      }).catch(() => {});
    } catch (e) {}
  }
  queueCloudSave() {
    if (!Component.cloudHook('bloomstudioCloudSave')) return;
    if (!this._cloudVis) {
      // Leaving the page (tab switch, close): send a pending change now instead of waiting.
      this._cloudVis = () => { if (document.visibilityState === 'hidden' && this._cloudT) { clearTimeout(this._cloudT); this.bsCloudUpload(); } };
      try { document.addEventListener('visibilitychange', this._cloudVis); window.addEventListener('pagehide', () => { if (this._cloudT) { clearTimeout(this._cloudT); this.bsCloudUpload(); } }); } catch (e) {}
    }
    if (this._cloudT) return;
    const wait = Math.max(5000, Component.CLOUD_EVERY - (Date.now() - (this._cloudAt || 0)));
    this._cloudT = setTimeout(() => this.bsCloudUpload(), wait);
  }
"""

SELF_TEST = r"""      // Build 198: cloud autosave skips identical uploads and waits a minute between them.
      {
        const a = { rooms: [{ name: 'A' }], n: 1 }, b = { rooms: [{ name: 'A' }], n: 2 };
        const keep = { at: this._cloudAt, t: this._cloudT };
        let wait = 0;
        try { this._cloudAt = Date.now() - 1000; wait = Math.max(5000, Component.CLOUD_EVERY - (Date.now() - this._cloudAt)); }
        finally { this._cloudAt = keep.at; }
        ok('cloud autosave: same data = same fingerprint, changed data differs, next upload waits ~1 min', this.bsCloudSig(a) === this.bsCloudSig({ rooms: [{ name: 'A' }], n: 1 }) && this.bsCloudSig(a) !== this.bsCloudSig(b) && wait > 55000, wait);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.90', color: '#78a9ff', rows: [
          ['Lighter cloud autosave', 'The cloud copy of your open project now uploads at most once a minute, only when something changed, and right away when you switch tabs or close the page. Saving on this computer is still instant; SAVE on a FILE still uploads at once.']
        ] },
"""

PATCHES = [
    (OLD_QCS, NEW_QCS),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 198 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.89'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.89'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 197 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 198 bundle")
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
