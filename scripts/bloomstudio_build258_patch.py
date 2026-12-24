"""Patch the spiralside.com BloomStudio bundle from build 257 to build 258: CLEAN UP (garbage removal).

  Project panel > CLEAN UP: finds leftovers that are saved but never used, shows what it found and how
  much space it frees, and removes them after a confirm (it stashes an auto-backup first, so RESTORE AUTO-BACKUP undoes it):
    - a room's old background picture (bgImage / bgLib) when the room's background is not set to IMAGE,
    - a pasted picture left inside a background layer or overlay that now uses the library or a sprite,
    - painted first-person floor / ceiling looks that no cell uses any more (paint renumbered),
    - floor-height and lift grids that are all zero,
    - image-library pictures nothing points at (searched across the whole project, credits [img:] too),
    - wall faces and item looks pointing at sprites that no longer exist,
  plus the in-memory caches and resize backups. Pure, self-tested pieces: bsCleanRooms, bsCleanLib.

Usage (Git Bash):
  python scripts/bloomstudio_build258_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.29.2", "2.29.3"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "257", "258"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Self-test: each leftover kind is removed, anything in use is kept.
SELF_TEST = r"""      // Build 258: CLEAN UP removes leftovers and keeps what is used.
      {
        const big = 'data:image/png;base64,' + 'A'.repeat(400);
        const rooms = [
          { name: 'a', bg: 'random', bgImage: big, bgLib: 'img_x', cols: 2, rows: 1, tiles: [0, 0], entities: [], rayPaint: { looks: ['mat:LAVA', 'mat:ICE'], floor: [2, 0], ceil: [0, 0] }, rayFloorH: [0, 0], rayLift: [0, 0] },
          { name: 'b', bg: 'image', bgImage: big, cols: 1, rows: 1, tiles: [0], entities: [], bgLayer: { src: 'lib', lib: 'img_keep', img: big } }
        ];
        const c = this.bsCleanRooms(rooms), A = c.rooms[0], B = c.rooms[1];
        const r = [A.bgImage == null && A.bgLib == null, B.bgImage === big, B.bgLayer.img == null && B.bgLayer.lib === 'img_keep',
          A.rayPaint.looks.length === 1 && A.rayPaint.looks[0] === 'mat:ICE' && A.rayPaint.floor[0] === 1 && !A.rayPaint.ceil,
          A.rayFloorH === undefined && A.rayLift === undefined, c.report.length >= 4];
        const L = this.bsCleanLib([{ id: 'img_keep', name: 'k', url: big }, { id: 'img_gone', name: 'g', url: big }, { id: 'img_cred', name: 'Logo Pic', url: big }], '{"lib":"img_keep"}', 'hello\n[img:logo pic]\n');
        r.push(L.lib.map(x => x.id).join(',') === 'img_keep,img_cred', L.report.length === 1);
        ok('CLEAN UP removes leftovers, keeps what is used', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.29.3', color: '#d85cff', rows: [
          ['CLEAN UP', 'Project panel \u203a CLEAN UP finds saved leftovers nothing uses \u2014 old background pictures, pictures left in layers, unused painted floor looks, empty height grids, library pictures nothing points at, looks pointing at deleted sprites \u2014 shows the list and how much space it frees, and removes them when you say so.']
        ] },
"""

NEW_METHODS = r"""  // ---- Build 258: CLEAN UP (garbage removal) ----
  bsCleanRooms(rooms) {
    // Pure: rooms with saved-but-unused leftovers removed, plus a report [{ what, bytes }].
    const rep = [], B = (v) => (typeof v === 'string' ? v.length : JSON.stringify(v || '').length);
    const out = (rooms || []).map(r0 => {
      if (!r0) return r0;
      let r = r0; const nm = r0.name || 'room';
      const edit = () => { if (r === r0) r = Object.assign({}, r0); return r; };
      if (r0.bg !== 'image' && typeof r0.bgImage === 'string' && r0.bgImage) { rep.push({ what: nm + ': old background picture (background is not IMAGE)', bytes: B(r0.bgImage) }); edit().bgImage = null; }
      if (r0.bg !== 'image' && r0.bgLib) { edit(); delete r.bgLib; }
      [['bgLayer', 'background layer'], ['overlay', 'overlay']].forEach(([k, lab]) => {
        const L = r0[k];
        if (L && L.src !== 'upload' && typeof L.img === 'string' && L.img) { rep.push({ what: nm + ': picture left in the ' + lab + ' (it uses ' + (L.src === 'sprite' ? 'a sprite' : 'the library') + ' now)', bytes: B(L.img) }); edit()[k] = Object.assign({}, L, { img: null }); }
      });
      const P = r0.rayPaint;
      if (P && Array.isArray(P.looks) && P.looks.length) {
        const used = new Set(); ['floor', 'ceil'].forEach(k => (P[k] || []).forEach(v => { if (v) used.add(v); }));
        if (used.size < P.looks.length) {
          const map = {}, looks = [];
          P.looks.forEach((q, i) => { if (used.has(i + 1)) { looks.push(q); map[i + 1] = looks.length; } });
          const np = { looks: looks };
          ['floor', 'ceil'].forEach(k => { if (Array.isArray(P[k]) && P[k].some(v => v)) np[k] = P[k].map(v => (v ? map[v] || 0 : 0)); });
          rep.push({ what: nm + ': ' + (P.looks.length - looks.length) + ' painted floor/ceiling look(s) no cell uses', bytes: B(P) - B(np) });
          edit().rayPaint = looks.length ? np : null;
          if (!looks.length) delete r.rayPaint;
        }
      }
      ['rayFloorH', 'rayLift'].forEach(k => { const a = r0[k]; if (Array.isArray(a) && !a.some(v => v)) { rep.push({ what: nm + ': empty ' + (k === 'rayLift' ? 'lift' : 'floor-height') + ' grid', bytes: B(a) }); edit(); delete r[k]; } });
      return r;
    });
    return { rooms: out, report: rep };
  }
  bsCleanLib(lib, refText, creditsText) {
    // Pure: library pictures nothing points at (id not found in the project text, no [img:name] in the credits).
    const rep = [], names = new Set();
    String(creditsText || '').split('\n').forEach(l => { const m = /^\s*\[img:(.+)\]\s*$/i.exec(l); if (m) names.add(m[1].trim().toLowerCase()); });
    const keep = (lib || []).filter(x => {
      if (!x || !x.id) return false;
      if (String(refText).indexOf(x.id) >= 0 || names.has(String(x.name || '').toLowerCase()) || names.has(String(x.id).toLowerCase())) return true;
      rep.push({ what: 'library picture \u201c' + (x.name || x.id) + '\u201d (nothing uses it)', bytes: String(x.url || '').length });
      return false;
    });
    return { lib: keep, report: rep };
  }
  bsCleanUp() {
    // CLEAN UP: find leftovers, show them, remove after a confirm, save.
    if (this.state.running) { this.log('Stop the game first.', '#ff9d5c'); return; }
    const s = this.state, rooms0 = this.syncCurrentRoom();
    const R = this.bsCleanRooms(rooms0);
    const bd = this.bloomData(); bd.rooms = R.rooms; delete bd.imageLib;
    const Lb = this.bsCleanLib(s.imageLib || [], JSON.stringify(bd) + JSON.stringify(s.hud || {}), (s.credits || {}).text);
    const rep = R.report.concat(Lb.report);
    const ids = new Set((s.sprites || []).map(x => x && x.id).filter(Boolean)), n = (s.sprites || []).length;
    const wf = Object.assign({}, s.tileWallFace || {}); Object.keys(wf).forEach(k => { if (!ids.has(wf[k])) { rep.push({ what: 'wall face for tile ' + k + ' points at a deleted sprite', bytes: 20 }); delete wf[k]; } });
    const sk = Object.assign({}, s.entitySkins || {}); Object.keys(sk).forEach(k => { const v = sk[k]; if (typeof v === 'number' && (v < 0 || v >= n)) { rep.push({ what: 'look \u201c' + k + '\u201d points at a deleted sprite', bytes: 20 }); delete sk[k]; } });
    // in-memory only: caches and resize backups
    this._durlCache = {}; this._pxUrl = null; this._texPx = null; this._rayFHc = null; this._rayLifts = null; this._hudFrameSig = null;
    if (!rep.length) { this.setState({ tileBackups: {} }); this.log('CLEAN UP: nothing to remove \u2014 the project is already clean. (Caches cleared.)', '#59e391'); return; }
    const tot = rep.reduce((a, x) => a + (x.bytes || 0), 0), kb = (b) => (b >= 1024 ? Math.round(b / 1024) + ' KB' : b + ' B');
    const lines = rep.slice(0, 14).map(x => '\u2022 ' + x.what + ' \u2014 ' + kb(x.bytes)).join('\n') + (rep.length > 14 ? '\n\u2026 and ' + (rep.length - 14) + ' more' : '');
    if (!window.confirm('CLEAN UP found ' + rep.length + ' leftover(s), about ' + kb(tot) + ':\n\n' + lines + '\n\nRemove them? (Changed your mind later? RESTORE AUTO-BACKUP brings the project back as it is now.)')) return;
    this.stashBackup();   // undo = RESTORE AUTO-BACKUP
    this.loadRoomData(R.rooms, s.roomIndex);
    this.setState({ imageLib: Lb.lib, tileWallFace: wf, entitySkins: sk, tileBackups: {} }, () => this.saveState());
    this.log('CLEAN UP: removed ' + rep.length + ' leftover(s) \u00b7 freed about ' + kb(tot), '#59e391');
  }
"""

PATCHES = [
    # 1. The button, under IMPORT in the Project panel.
    ('            <sc-if value="{{ hasProjBackup }}" hint-placeholder-val="{{ false }}">\n',
     '            <button onclick="{{ cleanUpProject }}" title="Find saved leftovers nothing uses (old background pictures, unused library pictures, empty grids...), see the list, then remove them." style="width:100%;padding:8px;margin-top:6px;border:1px solid #59e391;border-radius:3px;background:rgba(89,227,145,0.08);color:#59e391;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit" style-hover="border-color:#9af0bd">\u2672 CLEAN UP \u00b7 REMOVE LEFTOVERS</button>\n'
     '            <sc-if value="{{ hasProjBackup }}" hint-placeholder-val="{{ false }}">\n'),
    ("      restoreBackup: () => this.restoreBackup(),\n",
     "      restoreBackup: () => this.restoreBackup(),\n      cleanUpProject: () => this.bsCleanUp(),   // build 258\n"),
    ("  bsRaySetRoom(k, v) {", NEW_METHODS + "  bsRaySetRoom(k, v) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 258 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.2'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.29.2'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 246 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 247 bundle")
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
