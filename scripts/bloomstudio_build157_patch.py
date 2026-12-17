"""Patch the spiralside.com BloomStudio bundle from build 156 to build 157: playtests stop changing
your starting loadout, and the Export viewport shows a full GAME REPORT of the project.

  * Loadout fix: gear and the equipped weapon picked up / switched during a RUN used to be written
    into the project's starting setup and kept after STOP. RUN now remembers the starting gear +
    weapon and STOP puts them back.
  * Export viewport > GAME REPORT (read straight from the project, live):
      - project file size against the browser's ~5 MB, and what takes the space
      - every room: size, mode, things, enemies, doors -> where, keys, chests, background / overlay
      - counts: sprites (referenced / unreferenced / blank), tiles, decor, NPCs, dialogues,
        enemies, bosses, rules on / off, variables, quests, cards, timers, endings, songs
      - CHECKS: broken links (sprites, dialogues, doors, NPCs, enemies, cards), rooms you can't
        reach, dead-end rooms, not enough keys for doors + chests, empty dialogues, starter text
        left in, no way to win, starting gear that's also placed as a pickup, pause-menu buttons
        players shouldn't get (EDIT HUD, BACK TO EDITOR)
      - COPY REPORT puts it all on the clipboard as text.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build157_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.48", "2.10.49"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "156", "157"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Report builder + view (inserted before startPlay).
REPORT = r"""  // ---- GAME REPORT on the Export viewport (build 157) ----
  bsSpriteRefs(d) {
    // Every place a project points at a sprite by index -> { index: ['where', ...] }.
    const refs = {}, add = (i, where) => { if (Number.isInteger(i) && i >= 0) (refs[i] = refs[i] || []).push(where); };
    const KEYS = { sprite: 1, spriteAtk: 1, spriteHurt: 1, spriteShot: 1, spriteDeath: 1, ps: 1, bs: 1, imgS: 1, playerSprite: 1, petSprite: 1 };
    const walk = (o, path, parentKey) => {
      if (!o || typeof o !== 'object') return;
      if (Array.isArray(o)) { o.forEach((v, i) => walk(v, path, parentKey)); return; }
      Object.keys(o).forEach(k => {
        const v = o[k];
        if (typeof v === 'number' && (KEYS[k] || /poses$/i.test(parentKey || '') || (k === 'tile' && parentKey === 'box'))) add(v, path + (KEYS[k] ? '' : ' ' + k));
        else if (v && typeof v === 'object') walk(v, path, k);
      });
    };
    ['playerSprite', 'petSprite'].forEach(k => add(d[k], k === 'playerSprite' ? 'hero' : 'pet'));
    walk(d.heroPoses, 'hero pose', 'heroPoses'); walk(d.petPoses, 'pet pose', 'petPoses');
    (d.npcs || []).forEach(n => walk(n, 'NPC ' + (n.name || n.id)));
    (d.enemies || []).forEach(n => walk(n, 'enemy ' + (n.name || n.id)));
    (d.bosses && d.bosses.length ? d.bosses : (d.boss ? [d.boss] : [])).forEach(b => walk(b, 'boss ' + (b.name || 'boss')));
    (d.dialogues || []).forEach(x => walk(x, 'dialogue ' + (x.speaker || x.id)));
    walk(d.menuDesign, 'pause menu');
    Object.keys(d.entitySkins || {}).forEach(k => add(d.entitySkins[k], 'look: ' + k));
    (d.tileSprites || []).forEach((v, t) => add(v, 'tile ' + t));
    (d.rooms || []).forEach(r => {
      (r.entities || []).forEach(e => { if (e && e.type === 'prop') add(e.sprite, 'prop in ' + r.name); });
      if (r.overlay && r.overlay.src === 'sprite') add(r.overlay.sprite, 'overlay in ' + r.name);
    });
    return refs;
  }
  bsGameReport() {
    // Read the project (as it would be saved) and describe it: sizes, rooms, counts, checks.
    const d = this.projectData(), json = JSON.stringify(d), rooms = d.rooms || [], n = rooms.length;
    const R = { mb: json.length / 1048576, parts: [], rooms: [], counts: [], checks: [], info: d.project || {} };
    const LIVE = { entities: 1, mapTiles: 1, decorMap: 1, decorTopMap: 1, fogMap: 1, varMap: 1 };  // live copies of the open room (already inside rooms)
    Object.keys(d).forEach(k => { if (LIVE[k]) return; const len = JSON.stringify(d[k] === undefined ? null : d[k]).length; if (len > 2000) R.parts.push([k, len]); });
    R.parts.sort((a, b) => b[1] - a[1]); R.parts = R.parts.slice(0, 8);
    const warn = (lvl, txt) => R.checks.push([lvl, txt]);
    const sprites = d.sprites || [], refs = this.bsSpriteRefs(d);
    const blank = sprites.map((s, i) => (s && (s.pixels || []).some(p => p > 0)) ? -1 : i).filter(i => i >= 0);
    const ids = {}; sprites.forEach((s, i) => { if (s && s.id) ids[s.id] = i; });
    JSON.stringify(d.bsRecipes || {}).replace(/"(sp_[\w-]+)"/g, (m, id) => { if (ids[id] != null) (refs[ids[id]] = refs[ids[id]] || []).push('sprite builder'); return m; });
    const unref = sprites.map((s, i) => i).filter(i => !refs[i] && blank.indexOf(i) < 0);
    Object.keys(refs).forEach(i => { if (+i >= sprites.length) warn('bad', 'Sprite #' + i + ' is used by ' + refs[i].slice(0, 2).join(', ') + ' but doesn\u2019t exist.'); });
    // Rooms + doors.
    const resolve = (src, to) => to === 'prev' ? (src - 1 + n) % n : (typeof to === 'number' && to >= 0 && to < n) ? to : (to != null && to !== '' && !isNaN(+to) && +to >= 0 && +to < n) ? +to : (src + 1) % n;
    const adj = rooms.map(() => []), dlgIds = {}, npcIds = {}, enIds = {}, cardIds = {};
    (d.dialogues || []).forEach(x => { dlgIds[x.id] = x; });
    (d.npcs || []).forEach(x => { npcIds[x.id] = x; });
    (d.enemies || []).forEach(x => { enIds[x.id] = x; });
    (d.gameCards || []).forEach(x => { cardIds[x.id] = x; });
    const usedDlg = {}, usedNpc = {}, usedEn = {}, gearPlaced = {}, weapPlaced = {};
    let keysPlaced = 0, doors = 0, chests = 0, keyFromChests = 0;
    rooms.forEach((r, i) => {
      const ents = r.entities || [], c = {};
      ents.forEach(e => { if (e) c[e.type] = (c[e.type] || 0) + 1; });
      const doorTo = [];
      ents.forEach(e => {
        if (!e) return;
        if (e.type === 'door') { doors++; const j = resolve(i, e.to); doorTo.push(j); if (j !== i) adj[i].push(j); }
        if (e.type === 'key') keysPlaced++;
        if (e.type === 'chest') { chests++; if (e.reward === 'key') keyFromChests += Number(e.amount) || 1; }
        if (e.dialogue) { usedDlg[e.dialogue] = 1; if (!dlgIds[e.dialogue]) warn('bad', r.name + ': a sign points at a dialogue that doesn\u2019t exist (' + e.dialogue + ').'); }
        if (e.type === 'npc') { usedNpc[e.npcId] = 1; if (!npcIds[e.npcId]) warn('bad', r.name + ': an NPC on the map has no NPC entry (' + e.npcId + ').'); }
        if (e.type === 'slime') { usedEn[e.enemyId] = 1; if (e.enemyId && !enIds[e.enemyId]) warn('bad', r.name + ': an enemy points at a missing enemy type (' + e.enemyId + ').'); }
        if (e.type === 'card' && e.cardId && !cardIds[e.cardId]) warn('bad', r.name + ': a card pickup points at a card that was deleted.');
        if (e.type === 'gear' && e.gear) gearPlaced[e.gear] = r.name;
        if (e.type === 'weapon' && e.weapon) weapPlaced[e.weapon] = r.name;
      });
      const enemies = (c.slime || 0) + (c.boss || 0);
      R.rooms.push({ i: i, name: r.name || ('room ' + (i + 1)), size: r.cols + '\u00d7' + r.rows, cells: r.cols * r.rows, mode: r.mode || 'topdown', things: ents.length, enemies: enemies,
        doors: doorTo.map(j => (rooms[j] || {}).name || '?'), keys: c.key || 0, chests: c.chest || 0, bg: r.bg || 'none', overlay: !!r.overlay, moving: this.bsBgMoving(r) });
      if (r.cols * r.rows > 2400) warn('info', r.name + ' is ' + r.cols + '\u00d7' + r.rows + ' \u2014 big rooms run slower on weak phones.');
    });
    (d.rules || []).forEach(rule => (rule.then || []).forEach(a => { if (a.do === 'goto_room') { const j = Number(a.val) || 0; rooms.forEach((r, i) => { if (rule.enabled && j !== i && j < n) adj[i].push(j); }); } if (a.do === 'dialogue') usedDlg[a.val] = 1; }));
    (d.npcs || []).forEach(x => { if (x.dialogue) { if (!dlgIds[x.dialogue]) warn('bad', 'NPC ' + x.name + ' points at a missing dialogue.'); } });
    // Reachability from the start room.
    const sr = d.settings && typeof d.settings.startRoom === 'number' && rooms[d.settings.startRoom] ? d.settings.startRoom : 0;
    const seen = {}, q = [sr]; seen[sr] = 1;
    while (q.length) { const u = q.shift(); adj[u].forEach(v => { if (!seen[v]) { seen[v] = 1; q.push(v); } }); }
    rooms.forEach((r, i) => {
      if (!seen[i]) warn('warn', (r.name || 'room ' + (i + 1)) + ' can\u2019t be reached from the start room (' + (rooms[sr] || {}).name + ') by doors.');
      else if (!adj[i].length && n > 1) warn('info', (r.name || 'room ' + (i + 1)) + ' is a dead end \u2014 no door out.');
    });
    // Keys vs locks.
    const bossKey = (d.bosses && d.bosses.length ? d.bosses : (d.boss ? [d.boss] : [])).filter(b => b.drop === 'key').length;
    const haveKeys = keysPlaced + bossKey + keyFromChests, needKeys = doors + chests;
    R.keys = { placed: keysPlaced, boss: bossKey, chests: keyFromChests, doors: doors, chestsN: chests };
    if (needKeys > haveKeys) warn('warn', 'Keys: ' + doors + ' doors + ' + chests + ' chest' + (chests === 1 ? '' : 's') + ' each take a key, but the game has ' + haveKeys + ' (' + keysPlaced + ' placed' + (bossKey ? ' + ' + bossKey + ' from bosses' : '') + (keyFromChests ? ' + ' + keyFromChests + ' in chests' : '') + '). Players may get stuck.');
    // Dialogues / NPCs / enemies use.
    (d.dialogues || []).forEach(x => {
      if (!(x.lines || []).some(l => String(l || '').trim())) warn('info', 'Dialogue "' + (x.speaker || x.id) + (x.bossSlot ? ' \u00b7 ' + x.bossSlot : '') + '" has no lines.');
      if (!usedDlg[x.id] && !x.bossSlot && !(d.npcs || []).some(np => np.dialogue === x.id)) warn('info', 'Dialogue "' + (x.speaker || x.id) + '" isn\u2019t used anywhere.');
      if ((x.lines || []).join(' ').indexOf('Bloomlands') >= 0) warn('info', 'Dialogue "' + (x.speaker || x.id) + '" still has the starter text (\u201cBloomlands\u201d).');
    });
    (d.npcs || []).forEach(x => { if (!usedNpc[x.id]) warn('info', 'NPC "' + x.name + '" isn\u2019t placed in any room.'); });
    (d.enemies || []).forEach(x => { if (!usedEn[x.id]) warn('info', 'Enemy "' + x.name + '" isn\u2019t placed in any room.'); });
    // Rules / winning.
    const rulesOn = (d.rules || []).filter(r => r.enabled), canWin = rulesOn.some(r => (r.then || []).some(a => a.do === 'win'));
    if (!canWin) warn('warn', 'No rule that is ON wins the game \u2014 there\u2019s no ending yet.');
    (d.rules || []).forEach(r => { if (r.enabled && r.name === 'New rule' && (r.then || []).some(a => a.do === 'message' && a.text === 'Hello!')) warn('info', 'Rule "New rule" still just says "Hello!".'); });
    // Loadout.
    Object.keys(d.gear || {}).forEach(g => { if (d.gear[g] && gearPlaced[g]) warn('warn', 'The hero STARTS with ' + this.gearName(g) + ', but it\u2019s also a pickup in ' + gearPlaced[g] + ' \u2014 the pickup does nothing.'); });
    if (d.weaponId && weapPlaced[d.weaponId]) warn('info', 'The starting weapon (' + ((this.WEAPONS[d.weaponId] || {}).name || d.weaponId) + ') is also placed as a pickup in ' + weapPlaced[d.weaponId] + '.');
    // Shipping.
    ((d.menuDesign || {}).items || []).forEach(it => { if (it && it.on !== false && (it.action === 'hud-edit' || it.action === 'quit')) warn('info', 'Pause menu button "' + it.label + '" is for you, not players \u2014 hide it before release.'); });
    const info = d.project || {};
    if (!String(info.description || '').trim()) warn('info', 'Project has no description.');
    if (/horde|barricad/i.test(info.description || '') && !rooms.some(r => /zombie|horde/i.test(JSON.stringify(r.entities || []).slice(0, 4000)))) warn('info', 'Project description still reads like the survival template.');
    if (R.mb > 3.5) warn('warn', 'Project is ' + R.mb.toFixed(1) + ' MB \u2014 near the browser\u2019s ~5 MB. Keep a BACKUP.');
    // Counts.
    const quests = (d.npcs || []).filter(x => x.quest && x.quest.id).length;
    R.counts = [
      ['Rooms', n], ['Sprites', sprites.length + ' \u00b7 ' + (sprites.length - unref.length - blank.length) + ' used \u00b7 ' + unref.length + ' unused' + (blank.length ? ' \u00b7 ' + blank.length + ' blank' : '')],
      ['Tile art', (d.tileArt || []).filter(Boolean).length], ['Decor tiles', (d.decorTiles || []).length], ['NPCs', (d.npcs || []).length], ['Quests', quests],
      ['Dialogues', (d.dialogues || []).length], ['Enemy types', (d.enemies || []).length], ['Bosses', (d.bosses && d.bosses.length) || (d.boss ? 1 : 0)],
      ['Rules', (d.rules || []).length + ' \u00b7 ' + rulesOn.length + ' on'], ['Variables', Object.keys(d.vars || {}).length], ['Timers', (d.timers || []).length],
      ['Cards', (d.gameCards || []).length], ['Endings', (d.endings || []).length], ['Songs', (d.songBank || []).filter(Boolean).length],
      ['Things placed', rooms.reduce((a, r) => a + (r.entities || []).length, 0)], ['Doors / keys', doors + ' / ' + haveKeys]];
    R.unref = unref.map(i => '#' + i + ' ' + ((sprites[i] || {}).name || ''));
    R.blank = blank;
    if (!R.checks.length) R.checks.push(['ok', 'Nothing to fix \u2014 looks ready.']);
    const order = { bad: 0, warn: 1, info: 2, ok: 3 };
    R.checks.sort((a, b) => order[a[0]] - order[b[0]]);
    return R;
  }
  bsReportText(R) {
    // The report as plain text (COPY REPORT).
    const L = [];
    L.push('BLOOMSTUDIO GAME REPORT \u00b7 ' + (R.info.game_name || 'game') + ' v' + (R.info.version || '?') + ' \u00b7 engine ' + Component.ENGINE);
    L.push('Size: ' + R.mb.toFixed(2) + ' MB  (' + R.parts.map(p => p[0] + ' ' + Math.round(p[1] / 1024) + 'KB').join(', ') + ')');
    L.push(''); L.push('ROOMS');
    R.rooms.forEach(r => L.push('  ' + (r.i + 1) + '. ' + r.name + ' ' + r.size + ' ' + r.mode + ' \u00b7 ' + r.things + ' things \u00b7 ' + r.enemies + ' enemies \u00b7 keys ' + r.keys + ' \u00b7 chests ' + r.chests + ' \u00b7 doors \u2192 ' + (r.doors.join(', ') || 'none') + ' \u00b7 bg ' + r.bg + (r.moving ? ' (moving)' : '') + (r.overlay ? ' \u00b7 overlay' : '')));
    L.push(''); L.push('COUNTS'); R.counts.forEach(c => L.push('  ' + c[0] + ': ' + c[1]));
    if (R.unref.length) { L.push(''); L.push('UNUSED SPRITES: ' + R.unref.join(', ')); }
    L.push(''); L.push('CHECKS'); R.checks.forEach(c => L.push('  [' + c[0].toUpperCase() + '] ' + c[1]));
    return L.join('\n');
  }
  bsReportView() {
    // The Export viewport: the GAME REPORT.
    const h = React.createElement, R = this.bsGameReport();
    const mono = "'JetBrains Mono','DM Mono',monospace";
    const card = (title, col, kids, wide) => h('div', { key: title, style: { gridColumn: wide ? '1 / -1' : 'auto', padding: '12px 14px', border: '1px solid #2b3150', borderRadius: '6px', background: '#121628', minWidth: 0 } },
      h('div', { style: { fontFamily: "'Silkscreen',monospace", fontSize: '11px', letterSpacing: '1px', color: col, marginBottom: '9px' } }, title), kids);
    const row = (k, v, col) => h('div', { key: k, style: { display: 'flex', justifyContent: 'space-between', gap: '10px', padding: '4px 0', borderBottom: '1px solid #1b2036', fontSize: '12px' } },
      h('span', { style: { color: '#8f93af' } }, k), h('span', { style: { color: col || '#e7e2f5', textAlign: 'right' } }, String(v)));
    const pct = Math.min(100, R.mb / 5 * 100), barCol = R.mb > 3.5 ? '#ff9d5c' : '#59e391';
    const size = card('FILE SIZE', '#59e391', [
      h('div', { key: 'big', style: { fontSize: '26px', color: '#f7f3ff', fontFamily: mono } }, R.mb.toFixed(2) + ' MB', h('span', { style: { fontSize: '11px', color: '#8f93af', marginLeft: '8px' } }, 'of ~5 MB the browser keeps')),
      h('div', { key: 'bar', style: { height: '8px', borderRadius: '4px', background: '#23283f', margin: '8px 0 10px', overflow: 'hidden' } }, h('div', { style: { width: pct + '%', height: '100%', background: barCol } })),
      ...R.parts.map(p => row(p[0], Math.round(p[1] / 1024) + ' KB'))]);
    const lvlCol = { bad: '#ff6f91', warn: '#ff9d5c', info: '#78a9ff', ok: '#59e391' }, lvlTag = { bad: 'BROKEN', warn: 'CHECK', info: 'NOTE', ok: 'OK' };
    const checks = card('CHECKS \u00b7 ' + R.checks.filter(c => c[0] !== 'ok').length, '#ff9d5c', R.checks.map((c, i) => h('div', { key: 'c' + i, style: { display: 'flex', gap: '9px', padding: '5px 0', borderBottom: '1px solid #1b2036', fontSize: '12px', lineHeight: 1.45 } },
      h('span', { style: { flex: '0 0 54px', fontSize: '9px', letterSpacing: '1px', color: lvlCol[c[0]], paddingTop: '2px' } }, lvlTag[c[0]]), h('span', { style: { color: '#e7e2f5' } }, c[1]))));
    const counts = card('COUNTS', '#78a9ff', R.counts.map(c => row(c[0], c[1])));
    const th = { textAlign: 'left', padding: '5px 8px', fontSize: '9px', letterSpacing: '1px', color: '#7a7f9c', borderBottom: '1px solid #2b3150', fontWeight: 'normal' };
    const td = { padding: '5px 8px', fontSize: '12px', color: '#e7e2f5', borderBottom: '1px solid #1b2036', verticalAlign: 'top' };
    const roomsT = card('ROOMS \u00b7 ' + R.rooms.length, '#d85cff', h('div', { style: { overflowX: 'auto' } }, h('table', { style: { width: '100%', borderCollapse: 'collapse' } },
      h('thead', null, h('tr', null, ['#', 'ROOM', 'SIZE', 'MODE', 'THINGS', 'ENEMIES', 'KEYS', 'CHESTS', 'DOORS \u2192', 'BACKGROUND'].map(x => h('th', { key: x, style: th }, x)))),
      h('tbody', null, R.rooms.map(r => h('tr', { key: r.i, onClick: () => { this.setState({ activeTool: 'Map' }); this.switchRoom && this.switchRoom(r.i); }, style: { cursor: 'pointer' }, title: 'Open in the Map tool' },
        [r.i + 1, r.name, r.size, r.mode, r.things, r.enemies, r.keys, r.chests, r.doors.join(', ') || '\u2014', r.bg + (r.moving ? ' \u00b7 moving' : '') + (r.overlay ? ' \u00b7 overlay' : '')].map((v, k) => h('td', { key: k, style: Object.assign({}, td, k === 1 ? { color: '#f7f3ff' } : {}) }, String(v)))))))), true);
    const unused = R.unref.length ? card('UNUSED SPRITES \u00b7 ' + R.unref.length, '#8f93af', [
      h('div', { key: 't', style: { fontSize: '11px', color: '#8f93af', marginBottom: '6px', lineHeight: 1.5 } }, 'Nothing in the project points at these (not the hero, poses, NPCs, enemies, bosses, looks, tiles, props, dialogues, menu or overlays). Look before deleting \u2014 they may be spares you want.'),
      h('div', { key: 'l', style: { fontSize: '12px', color: '#e7e2f5', lineHeight: 1.7 } }, R.unref.join(' \u00b7 '))], true) : null;
    const info = R.info;
    const head = h('div', { style: { display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap', marginBottom: '14px' } },
      h('div', { style: { fontFamily: "'Silkscreen',monospace", fontSize: '14px', color: '#f8d66d' } }, 'GAME REPORT'),
      h('div', { style: { fontSize: '13px', color: '#f7f3ff' } }, (info.game_name || 'Untitled') + ' \u00b7 v' + (info.version || '?') + (info.genre ? ' \u00b7 ' + info.genre : '')),
      h('div', { style: { fontSize: '11px', color: '#7a7f9c' } }, 'engine ' + Component.ENGINE + ' \u00b7 live \u2014 updates as you edit'),
      h('button', { onClick: () => { const t = this.bsReportText(this.bsGameReport()); try { navigator.clipboard.writeText(t).then(() => this.log('Game report copied to the clipboard.', '#59e391'), () => this.log('Could not reach the clipboard.', '#ff6f91')); } catch (e) { this.log('Could not reach the clipboard.', '#ff6f91'); } },
        style: { marginLeft: 'auto', padding: '7px 12px', border: '1px solid #59e391', borderRadius: '4px', background: 'rgba(89,227,145,0.12)', color: '#59e391', fontSize: '10px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u29c9 COPY REPORT'));
    return h('div', { 'data-nosec': '1', style: { width: '100%', height: '100%', overflow: 'auto', padding: '18px 20px', boxSizing: 'border-box', fontFamily: mono } }, head,
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '12px' } }, checks, size, counts, roomsT, unused));
  }
  startPlay() {"""

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Build 157: GAME REPORT reads the project; sprite refs found; loadout snapshot/restore.
      {
        const R = this.bsGameReport(), refs = this.bsSpriteRefs({ playerSprite: 2, heroPoses: { up: 3 }, entitySkins: { door: 4 }, npcs: [{ sprite: 5, poses: { side: 6 } }], dialogues: [{ style: { box: { tile: 7 } }, media: [{ bs: 8 }] }], rooms: [{ name: 'A', entities: [{ type: 'prop', sprite: 9 }] }] });
        const allRefs = [2, 3, 4, 5, 6, 7, 8, 9].every(i => refs[i]);
        const keep = { g: this.state.gear, w: this.state.weaponId, lo: this._bsLoadout };
        this._bsLoadout = null; this.bsLoadoutSnap();
        this.state.gear = Object.assign({}, keep.g, { boots: true }); this.state.weaponId = 'zz';
        const snap = this._bsLoadout && this._bsLoadout.weaponId === keep.w;
        this.bsLoadoutRestore();
        ok('game report: sizes, rooms + checks; sprite refs across hero / poses / looks / NPCs / dialogue / props; playtest loadout restored',
          R.mb > 0 && R.rooms.length === (this.state.rooms || []).length && R.checks.length > 0 && allRefs && snap && !this._bsLoadout, [R.mb, allRefs, snap]);
        this.state.gear = keep.g; this.state.weaponId = keep.w; this._bsLoadout = keep.lo;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.49', color: '#f8d66d', rows: [
          ['GAME REPORT', 'Tool 12 Export now shows your whole game: file size (and what takes it), every room with its doors, keys and things, counts, unused sprites, and CHECKS \u2014 broken links, rooms you can\u2019t reach, dead ends, not enough keys, no ending, starter text, menu buttons to hide before release. COPY REPORT copies it as text.'],
          ['Playtests keep your loadout', 'Gear and the weapon you pick up or switch to during RUN no longer stick to the project \u2014 STOP puts the starting loadout back.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    ("  startPlay() {", REPORT),
    # Loadout snapshot at RUN, restore at STOP.
    ("  startPlay() {\n    this._bsDog = false;",
     "  bsLoadoutSnap() { if (!this._bsLoadout) this._bsLoadout = { gear: Object.assign({}, this.state.gear || {}), weaponId: this.state.weaponId }; }\n"
     "  bsLoadoutRestore() {\n"
     "    // STOP: whatever was picked up or switched to in play goes; the starting loadout comes back.\n"
     "    const L = this._bsLoadout; if (!L) return;\n"
     "    this._bsLoadout = null;\n"
     "    this.state.gear = L.gear; this.state.weaponId = L.weaponId;\n"
     "    this.setState({ gear: L.gear, weaponId: L.weaponId });\n"
     "    setTimeout(() => this.saveState(), 0);\n"
     "  }\n"
     "  startPlay() {\n    this.bsLoadoutSnap();\n    this._bsDog = false;"),
    ("  stopPlay() {\n    this._bsDog = false;", "  stopPlay() {\n    this.bsLoadoutRestore();\n    this._bsDog = false;"),
    # Export viewport shows the report instead of the generic visor.
    ("showProps: mode === 'props' && t !== 'Settings' && t !== 'Music' && !(t === 'Run' && s.title),",
     "showProps: mode === 'props' && t !== 'Settings' && t !== 'Music' && t !== 'Export' && !(t === 'Run' && s.title), showExportReport: mode === 'props' && t === 'Export', exportReportEl: (mode === 'props' && t === 'Export') ? this.bsMenuSafe('report', () => this.bsReportView()) : null,"),
    ('        <sc-if value="{{ showProps }}" hint-placeholder-val="{{ true }}">\n          <div style="width:440px',
     '        <sc-if value="{{ showExportReport }}" hint-placeholder-val="{{ false }}">\n'
     '          <div style="width:calc(100% + 52px);height:calc(100% + 52px);margin:-26px;display:flex;flex-direction:column;background:#0b0e1a;border-top:1px solid #5b2a7d">{{ exportReportEl }}</div>\n'
     '        </sc-if>\n'
     '        <sc-if value="{{ showProps }}" hint-placeholder-val="{{ true }}">\n          <div style="width:440px'),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 157 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.48'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.48'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 156 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 157 bundle")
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
