"""Patch the spiralside.com BloomStudio bundle from build 175 to build 176: game saves belong to one project.

  The bug: in-game saves (FILE 1-3 on the title screen, save points, Logic "Save game", CONTINUE) were
  stored under one browser key shared by EVERY project. A brand-new project saw the last game's save,
  and CONTINUE put the hero at that other game's spot. Erasing project FILE slots did not touch them.

  The fix: each project gets a save ID (saveUid, kept in the project file). Game saves are stored
  under that ID, so every project has its own FILE 1-3. A project without an ID gets a fresh one
  (old files, imports, new projects), so it starts with empty saves. Saves made before this build
  under the old shared key are no longer read.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build176_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.67", "2.10.68"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "175", "176"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

SELF_TEST = r"""      // Build 176: game save slots are keyed by the project's save ID.
      {
        const keep = this.state.saveUid;
        let r = [];
        try {
          this.state.saveUid = 'pA'; const ka = this.slotKey(1);
          this.state.saveUid = 'pB'; const kb = this.slotKey(1);
          r.push(ka !== kb, /pA/.test(ka), /pB/.test(kb), this.bloomData().saveUid === 'pB');
          this.state.saveUid = null; const kn = this.slotKey(2); r.push(!!this.state.saveUid && kn.indexOf(this.state.saveUid) >= 0);
        } finally { this.state.saveUid = keep; }
        ok('game saves: per-project keys, saved in the project file, missing ID made fresh', JSON.stringify(r) === '[true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.68', color: '#59e391', rows: [
          ['Fix: saves from other games', 'In-game saves (FILE 1\u20133, save points, CONTINUE) now belong to one project. A new project starts with empty saves instead of picking up the last game\u2019s save. Older saves made before this update are no longer read.']
        ] },
"""

PATCHES = [
    # Save slots keyed by the project's save ID (made on first use if missing).
    ("  slotKey(n) { return Component.KEY + ':gamesave:' + n; }",
     "  // Build 176: each project has its own game saves.\n"
     "  bsNewSaveUid() { return 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7); }\n"
     "  bsSaveUid() {\n"
     "    if (!this.state.saveUid) { const u = this.bsNewSaveUid(); this.state.saveUid = u; setTimeout(() => { this.setState({ saveUid: u }); this.saveState(); }, 0); }\n"
     "    return this.state.saveUid;\n"
     "  }\n"
     "  slotKey(n) { return Component.KEY + ':gamesave:' + this.bsSaveUid() + ':' + n; }"),
    # Kept in the project and its file; an imported file without one gets a fresh one.
    ("static PROJECT_KEYS = ['wands',", "static PROJECT_KEYS = ['saveUid','wands',"),
    ("      wands: this.bsWandList(),\n", "      saveUid: this.bsSaveUid(),\n      wands: this.bsWandList(),\n"),
    ("            if (Array.isArray(d.wands)) next.wands = d.wands;\n",
     "            if (Array.isArray(d.wands)) next.wands = d.wands;\n            next.saveUid = d.saveUid || this.bsNewSaveUid();\n"),
    # Cloud loads and project FILE loads: a file without its own ID gets a fresh one (never the last project's).
    ("    Component.PROJECT_KEYS.forEach(k => { if (saved[k] !== undefined) patch[k] = saved[k]; });\n    if (saved.boss) patch.boss",
     "    Component.PROJECT_KEYS.forEach(k => { if (saved[k] !== undefined) patch[k] = saved[k]; });\n    patch.saveUid = saved.saveUid || this.bsNewSaveUid();\n    if (saved.boss) patch.boss"),
    ("    Component.PROJECT_KEYS.forEach(k => { if (saved[k] !== undefined) base[k] = saved[k]; });\n    if (saved.settings) base.settings",
     "    Component.PROJECT_KEYS.forEach(k => { if (saved[k] !== undefined) base[k] = saved[k]; });\n    base.saveUid = saved.saveUid || this.bsNewSaveUid();\n    if (saved.settings) base.settings"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 176 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.67'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.67'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 175 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 176 bundle")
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
