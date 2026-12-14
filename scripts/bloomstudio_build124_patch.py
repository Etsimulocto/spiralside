"""Patch the spiralside.com BloomStudio bundle from build 123 to build 124: the sprite library.

Phase 2 of the Sprite Builder spec (claude.ai doc "BloomStudio Sprite Builder spec"):

  * The SPRITES list in the Sprite tool becomes a library with a search box and four shelves:
    ALL (grouped by folder), ACTORS (each actor's poses), PARTS (grouped by slot) and LOOSE
    (sprites nothing uses yet). Hovering a sprite shows what uses it.
  * New per-sprite fields, saved everywhere: a stable id (minted automatically), folder
    ("Monsters/Undead"), tags, and slot (marks the sprite as a part: Body, Hair, Headwear,
    Clothing, Cape, Wings, Weapon, or your own).
  * FOLDER, PART and TAGS controls under RENAME / DUPLICATE / DELETE, plus a "Used by" line.
  * Fixes: DUPLICATE used to insert the copy mid-list without updating anything that points at
    the sprites after it (player, tiles, enemies, poses could all shift); it now adds the copy
    at the end. Loading a project used to cut every sprite to 4 frames, which threw away
    longer clips from IMPORT ANIMATION ROWS; loading now keeps every frame.
  * Four new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build124_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.15", "2.10.16"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "123", "124"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# Component methods: ids, "used by", the library view and the per-sprite controls
# ---------------------------------------------------------------------------------------------
LIBRARY_METHODS = r"""
  // ---- Sprite library (build 124) ----
  // Starter part slots; any slot name already used in the project is offered too.
  BS_SLOTS = ['Body', 'Hair', 'Headwear', 'Clothing', 'Cape', 'Wings', 'Weapon'];
  bsFixIds(list) {
    // Pure: give every sprite a unique stable id (new ones get one, duplicated copies get a fresh one).
    const seen = new Set();
    let changed = false;
    const out = list.map(sp => {
      if (sp && sp.id && !seen.has(sp.id)) { seen.add(sp.id); return sp; }
      let id;
      do { id = 'sp_' + Math.random().toString(36).slice(2, 9); } while (seen.has(id));
      seen.add(id); changed = true;
      return Object.assign({}, sp, { id });
    });
    return changed ? out : list;
  }
  bsEnsureIdsSoon() {
    // Mint missing ids after the current render (never during it).
    if (this._bsIdsPending || !(this.state.sprites || []).some(sp => !sp.id) && new Set(this.state.sprites.map(sp => sp.id)).size === this.state.sprites.length) return;
    this._bsIdsPending = true;
    setTimeout(() => {
      this._bsIdsPending = false;
      const fixed = this.bsFixIds(this.state.sprites || []);
      if (fixed !== this.state.sprites) { this.setState({ sprites: fixed }); setTimeout(() => this.saveState(), 0); }
    }, 0);
  }
  bsUsedBy() {
    // Map sprite index -> list of what uses it: actor poses, enemy bullets, tiles, looks, props, portraits.
    const s = this.state, map = {};
    const add = (i, label) => { i = Number(i); if (!(i >= 0)) return; const l = (map[i] = map[i] || []); if (!l.includes(label)) l.push(label); };
    this.bsPoseActors().forEach(a => this.BS_POSE_SLOTS[a.kind].forEach(k => add(this.bsPoseGet(a, k), a.label + ' ' + k)));
    (s.enemies || []).forEach(e => add(e.spriteShot, (e.name || 'Enemy') + ' bullet'));
    (s.tileSprites || []).forEach((v, tv) => { if (v != null) add(v, (this.TILE_NAMES[tv] || 'Tile') + ' tile'); });
    Object.entries(s.entitySkins || {}).forEach(([k, v]) => add(v, k.replace(':', ' ') + ' look'));
    const props = ents => (ents || []).forEach(e => { if (e && e.type === 'prop') add(e.sprite, 'prop'); });
    props(s.entities); (s.rooms || []).forEach(r => props(r && r.entities));
    (s.dialogues || []).forEach(d => (d.media || []).forEach(m => { if (m) { if (m.ps != null) add(m.ps, 'portrait'); if (m.bs != null) add(m.bs, 'backdrop'); } }));
    return map;
  }
  bsLibMatch(sp, q) {
    // Search: name, folder, part slot and tags.
    if (!q) return true;
    return [sp.name, sp.folder, sp.slot].concat(sp.tags || []).join(' ').toLowerCase().includes(q);
  }
  bsLibrary() {
    // The whole SPRITES area: search, shelf tabs, then grouped thumbnails.
    const s = this.state, shelf = s.bsShelf || 'all', q = String(s.bsLibQ || '').trim().toLowerCase();
    this.bsEnsureIdsSoon();
    const used = this.bsUsedBy();
    const keep = i => !!s.sprites[i] && this.bsLibMatch(s.sprites[i], q);
    const all = s.sprites.map((_, i) => i).filter(keep);
    const byKey = (idxs, keyFn, emptyTitle) => {
      const m = new Map();
      idxs.forEach(i => { const k = keyFn(i) || ''; if (!m.has(k)) m.set(k, []); m.get(k).push(i); });
      return [...m.keys()].sort((a, b) => a === '' ? 1 : b === '' ? -1 : a.localeCompare(b)).map(k => ({ title: k || emptyTitle, items: m.get(k) }));
    };
    let groups = [];
    if (shelf === 'actors') {
      this.bsPoseActors().forEach(a => {
        const list = [];
        this.BS_POSE_SLOTS[a.kind].forEach(k => { const v = this.bsPoseGet(a, k); if (this.bsOkSpr(v) && !list.includes(v) && keep(v)) list.push(v); });
        if (list.length) groups.push({ title: a.label, items: list });
      });
    } else if (shelf === 'parts') {
      groups = byKey(all.filter(i => s.sprites[i].slot), i => s.sprites[i].slot, 'Other');
    } else if (shelf === 'loose') {
      groups = byKey(all.filter(i => !used[i] && !s.sprites[i].slot), i => s.sprites[i].folder, 'Unfiled');
    } else {
      groups = byKey(all, i => s.sprites[i].folder, 'Unfiled');
      if (groups.length === 1 && groups[0].title === 'Unfiled') groups[0].title = '';
    }
    const counts = {
      all: s.sprites.length,
      actors: new Set(Object.entries(used).filter(([, l]) => l.some(x => !/ (tile|look|prop|portrait|backdrop|bullet)$/.test(x))).map(([i]) => i)).size,
      parts: s.sprites.filter(sp => sp.slot).length,
      loose: s.sprites.filter((sp, i) => !used[i] && !sp.slot).length
    };
    const h = React.createElement;
    const tab = (id, label) => h('button', {
      key: 'tab-' + id, onClick: () => this.setState({ bsShelf: id }),
      title: { all: 'Every sprite, grouped by folder', actors: 'Sprites used as actor poses, grouped by actor', parts: 'Sprites marked as parts, grouped by slot', loose: 'Sprites nothing uses yet' }[id],
      style: { flex: 1, padding: '5px 2px', borderRadius: '3px', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit',
        border: '1px solid ' + (shelf === id ? '#d85cff' : '#2b3150'), background: shelf === id ? 'rgba(216,92,255,0.14)' : '#20243b', color: shelf === id ? '#f7f3ff' : '#8f93af' }
    }, label + ' ' + counts[id]);
    const thumb = i => {
      const sp = s.sprites[i], sel = i === s.spriteIndex, isPlayer = i === s.playerSprite, u = used[i];
      return h('button', {
        key: 'sp-' + (sp.id || i), onClick: () => this.selectSprite(i),
        title: sp.name + (u ? ' \u00b7 ' + u.join(', ') : ' \u00b7 not used yet') + (sp.slot ? ' \u00b7 part: ' + sp.slot : ''),
        style: { aspectRatio: '1', padding: '2px', borderRadius: '4px', cursor: 'pointer', boxSizing: 'border-box',
          border: '2px solid ' + (sel ? '#d85cff' : (isPlayer ? '#59e391' : (sp.slot ? '#78a9ff' : '#2b3150'))),
          background: 'repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/8px 8px', boxShadow: sel ? '0 0 10px rgba(216,92,255,0.5)' : 'none' }
      }, h('div', { style: { width: '100%', aspectRatio: '1', display: 'flex', alignItems: 'center', justifyContent: 'center' } }, this.buildSpritePreview(2, sp.pixels)));
    };
    const addBtn = h('button', {
      key: 'add', onClick: () => this.addSprite(), title: 'New sprite',
      style: { aspectRatio: '1', border: '1px dashed #59e391', borderRadius: '4px', background: 'rgba(89,227,145,0.06)', color: '#59e391', fontSize: '16px', cursor: 'pointer', fontFamily: 'inherit' }
    }, '+');
    const empty = {
      all: q ? 'No sprites match \u201c' + q + '\u201d.' : 'No sprites yet.',
      actors: q ? 'No actor sprites match.' : 'No actor poses yet. Assign sprites in the POSES panel beside the canvas.',
      parts: q ? 'No parts match.' : 'No parts yet. Pick a sprite and choose a slot under PART below.',
      loose: q ? 'No loose sprites match.' : 'Every sprite is in use.'
    }[shelf];
    const grid = items => h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: '6px' } }, items);
    const body = [];
    groups.forEach((g, gi) => {
      if (g.title) body.push(h('div', { key: 'g-' + gi, style: { fontSize: '8px', letterSpacing: '1px', color: '#78a9ff', margin: (gi ? '10px' : '2px') + ' 0 5px', textTransform: 'uppercase', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } }, g.title + ' \u00b7 ' + g.items.length));
      const items = g.items.map(thumb);
      if (gi === groups.length - 1 && (shelf === 'all' || shelf === 'loose')) items.push(addBtn);
      body.push(h('div', { key: 'gg-' + gi }, grid(items)));
    });
    if (!groups.length) {
      body.push(h('div', { key: 'empty', style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, padding: '6px 0' } }, empty));
      if (shelf === 'all' || shelf === 'loose') body.push(h('div', { key: 'ge' }, grid([addBtn])));
    }
    return h('div', { style: { marginBottom: '8px' } },
      h('input', {
        key: 'q', value: s.bsLibQ || '', placeholder: 'Search name, folder, tag\u2026',
        onChange: e => this.setState({ bsLibQ: e.target.value }),
        onKeyDown: e => e.stopPropagation(),
        style: { width: '100%', boxSizing: 'border-box', padding: '6px 8px', marginBottom: '6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '10px', fontFamily: 'inherit' }
      }),
      h('div', { key: 'tabs', style: { display: 'flex', gap: '4px', marginBottom: '8px' } }, tab('all', 'ALL'), tab('actors', 'ACTORS'), tab('parts', 'PARTS'), tab('loose', 'LOOSE')),
      h('div', { key: 'body', style: { maxHeight: '340px', overflowY: 'auto', paddingRight: '2px' } }, body));
  }
  bsEditSprite(patch) {
    // Merge fields into the sprite being edited; empty values remove the field.
    const i = this.state.spriteIndex;
    this.setState(s => {
      const l = s.sprites.slice();
      if (!l[i]) return {};
      const sp = Object.assign({}, l[i], patch);
      Object.keys(patch).forEach(k => { const v = patch[k]; if (v == null || v === '' || (Array.isArray(v) && !v.length)) delete sp[k]; });
      l[i] = sp;
      return { sprites: l };
    });
    setTimeout(() => this.saveState(), 0);
  }
  bsAskFolder() {
    // Folder is plain text; "/" makes subfolders ("Monsters/Undead").
    const sp = this.state.sprites[this.state.spriteIndex] || {};
    this.askText('Folder for "' + (sp.name || 'sprite') + '" (/ = subfolder, blank = none)', sp.folder || '', v => {
      const f = String(v || '').trim().replace(/\s*\/\s*/g, '/').replace(/^\/+|\/+$/g, '').slice(0, 60);
      this.bsEditSprite({ folder: f });
      this.log((sp.name || 'sprite') + (f ? ' \u2192 folder ' + f : ' \u2192 no folder'), '#78a9ff');
    });
  }
  bsAskTags() {
    // Tags are comma separated, up to 12.
    const sp = this.state.sprites[this.state.spriteIndex] || {};
    this.askText('Tags for "' + (sp.name || 'sprite') + '" (comma separated)', (sp.tags || []).join(', '), v => {
      const tags = String(v || '').split(',').map(x => x.trim()).filter(Boolean).slice(0, 12);
      this.bsEditSprite({ tags });
      this.log((sp.name || 'sprite') + (tags.length ? ' tags: ' + tags.join(', ') : ' has no tags'), '#78a9ff');
    });
  }
  bsPartSelect() {
    // Slot dropdown: not a part, the starter slots, any slot already in the project, or a new one.
    const s = this.state, sp = s.sprites[s.spriteIndex] || {};
    const slots = this.BS_SLOTS.slice();
    s.sprites.forEach(x => { if (x.slot && !slots.includes(x.slot)) slots.push(x.slot); });
    return React.createElement('select', {
      value: sp.slot || '', title: 'Mark this sprite as a part (a helmet, cape, hair\u2026) for the Parts shelf',
      onChange: e => {
        const v = e.target.value;
        if (v === '__new') {
          this.askText('New part slot name', '', n => { const slot = String(n || '').trim().slice(0, 24); if (slot) { this.bsEditSprite({ slot }); this.log((sp.name || 'sprite') + ' \u2192 part: ' + slot, '#78a9ff'); } });
          return;
        }
        this.bsEditSprite({ slot: v || null });
        this.log((sp.name || 'sprite') + (v ? ' \u2192 part: ' + v : ' is no longer a part'), '#78a9ff');
      },
      style: { flex: 1, minWidth: 0, padding: '5px 4px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: sp.slot ? '#78a9ff' : '#b6b0ca', fontSize: '9px', fontFamily: 'inherit', cursor: 'pointer' }
    }, [React.createElement('option', { key: 'none', value: '', style: { background: '#151a30' } }, 'PART: NONE')]
      .concat(slots.map(x => React.createElement('option', { key: x, value: x, style: { background: '#151a30' } }, 'PART: ' + x.toUpperCase())))
      .concat([React.createElement('option', { key: '__new', value: '__new', style: { background: '#151a30' } }, '+ NEW SLOT\u2026')]));
  }
  bsSpriteInfo() {
    // One line about the sprite being edited: folder, part, tags, and what uses it.
    const s = this.state, sp = s.sprites[s.spriteIndex] || {}, u = this.bsUsedBy()[s.spriteIndex];
    const bits = [];
    if (sp.folder) bits.push('Folder: ' + sp.folder);
    if (sp.slot) bits.push('Part: ' + sp.slot);
    if (sp.tags && sp.tags.length) bits.push('Tags: ' + sp.tags.join(', '));
    bits.push(u ? 'Used by: ' + u.join(', ') : 'Not used by any actor, tile or look yet.');
    return bits.join(' \u00b7 ');
  }
"""

# Controls under RENAME / DUPLICATE / DELETE.
LIB_CONTROLS = """
            <div style="display:flex;gap:6px;margin:-10px 0 6px">
              <button onclick="{{ bsAskFolder }}" title="Put this sprite in a folder (use / for subfolders)" style="flex:1;padding:6px;border:1px solid #2b3150;border-radius:3px;background:#20243b;color:#b6b0ca;font-size:9px;cursor:pointer;font-family:inherit" style-hover="border-color:#78a9ff;color:#78a9ff">FOLDER</button>
              <button onclick="{{ bsAskTags }}" title="Add search tags, comma separated" style="flex:1;padding:6px;border:1px solid #2b3150;border-radius:3px;background:#20243b;color:#b6b0ca;font-size:9px;cursor:pointer;font-family:inherit" style-hover="border-color:#78a9ff;color:#78a9ff">TAGS</button>
            </div>
            <div style="display:flex;margin:0 0 6px">{{ bsPartSelect }}</div>
            <div style="font-size:8px;color:#5b6079;line-height:1.5;margin-bottom:16px">{{ bsSpriteInfo }}</div>
"""

# Four checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Sprite library (2.10.16): stable ids, used-by, search.
      {
        const fixed = this.bsFixIds([{ name: 'a' }, { name: 'b', id: 'x' }, { name: 'c', id: 'x' }]);
        ok('library: every sprite gets an id', fixed.every(sp => !!sp.id), fixed.map(sp => sp.id));
        ok('library: duplicated ids are replaced', new Set(fixed.map(sp => sp.id)).size === 3 && fixed[1].id === 'x', fixed.map(sp => sp.id));
        ok('library: the player sprite is used by the hero', (this.bsUsedBy()[this.state.playerSprite] || []).some(l => l.indexOf('Hero') === 0), this.bsUsedBy()[this.state.playerSprite]);
        ok('library: search matches folder and tags', this.bsLibMatch({ name: 'helm', folder: 'Gear/Heads', tags: ['undead'] }, 'undead') && this.bsLibMatch({ name: 'x', folder: 'Gear/Heads' }, 'gear/') && !this.bsLibMatch({ name: 'x' }, 'zzz'), null);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.16', color: '#59e391', rows: [
          ['Sprite library', 'The SPRITES list has a search box and four shelves: ALL (by folder), ACTORS (each actor\u2019s poses), PARTS (by slot) and LOOSE (sprites nothing uses yet). Hover a sprite to see what uses it.'],
          ['Folders, parts & tags', 'Under RENAME / DUPLICATE / DELETE: FOLDER files a sprite (use / for subfolders), PART marks it as a Body, Hair, Headwear, Cape\u2026 piece, TAGS adds search words.'],
          ['Duplicate fixed', 'DUPLICATE now adds the copy at the end of the list, so the hero, tiles, enemies and poses keep pointing at the right sprites.'],
          ['Long clips survive', 'Loading a project keeps every animation frame, so clips longer than 4 frames from IMPORT ANIMATION ROWS stay whole.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 124 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- New methods, inserted before an existing one. ---
    patch("  openTitle() {", LIBRARY_METHODS + "  openTitle() {")

    # --- Replace the flat sprite grid (thumbnails + "+") with the library view. ---
    start = app.index('            <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-bottom:8px">\n              <sc-for list="{{ spriteThumbs }}"')
    end = app.index('</button>\n            </div>\n', app.index('onclick="{{ addSprite }}"', start)) + len('</button>\n            </div>\n')
    app = app[:start] + '            <div>{{ bsLibrary }}</div>\n' + app[end:]
    # FOLDER / PART / TAGS and the info line, right under the RENAME / DUPLICATE / DELETE row.
    del_at = app.index('onclick="{{ deleteSprite }}"')
    row_end = app.index('</div>\n', del_at) + len('</div>\n')
    app = app[:row_end] + LIB_CONTROLS + app[row_end:]
    # Render-context values; the library is only built while the Sprite tool is open.
    patch("      spriteThumbs, assignTargets,",
          "      spriteThumbs, assignTargets,\n"
          "      bsLibrary: this.state.activeTool === 'Sprite' ? this.bsLibrary() : null,\n"
          "      bsPartSelect: this.state.activeTool === 'Sprite' ? this.bsPartSelect() : null,\n"
          "      bsSpriteInfo: this.state.activeTool === 'Sprite' ? this.bsSpriteInfo() : '',\n"
          "      bsAskFolder: () => this.bsAskFolder(),\n"
          "      bsAskTags: () => this.bsAskTags(),")

    # --- Saving: export carries the new fields; loading keeps them and every animation frame. ---
    patch("anchor: sp.anchor || 'mc', mask: sp.mask || 'auto', solid: sp.solid || 'auto' }))",
          "anchor: sp.anchor || 'mc', mask: sp.mask || 'auto', solid: sp.solid || 'auto', id: sp.id, folder: sp.folder, tags: sp.tags, slot: sp.slot }))")
    patch("if (Array.isArray(sp.frames) && sp.frames.length) out.frames = sp.frames.filter(fp => Array.isArray(fp)).slice(0, 3);",
          "if (Array.isArray(sp.frames) && sp.frames.length) out.frames = sp.frames.filter(fp => Array.isArray(fp));")
    patch("if (sp.solid) out.solid = sp.solid; return out; });",
          "if (sp.solid) out.solid = sp.solid; if (sp.id) out.id = String(sp.id); if (sp.folder) out.folder = String(sp.folder); "
          "if (Array.isArray(sp.tags) && sp.tags.length) out.tags = sp.tags.map(String); if (sp.slot) out.slot = String(sp.slot); return out; });")

    # --- DUPLICATE: append the copy (with a fresh id) instead of shifting every later sprite. ---
    patch("this.setState(s => ({ sprites: s.sprites.slice(0, s.spriteIndex + 1).concat([copy], s.sprites.slice(s.spriteIndex + 1)), spriteIndex: s.spriteIndex + 1, spriteFrame: 0 }));",
          "delete copy.id;\n    this.setState(s => ({ sprites: s.sprites.concat([copy]), spriteIndex: s.sprites.length, spriteFrame: 0 }));")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.15'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.15'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 123 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 124 bundle")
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
