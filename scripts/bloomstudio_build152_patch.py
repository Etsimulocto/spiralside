"""Patch the spiralside.com BloomStudio bundle from build 151 to build 152: the pause menu MAP panel
grows up - a WORLD map of every room, things drawn on the maps, and player marks.

  * ROOM / WORLD tabs in the MAP panel.
      ROOM  - the room as a big map: tiles, the player, and the things in it (doors, save
              stations, teleports, people (! = quest to take, ? = quest on), signs, bosses, chests,
              keys, hearts, potions, power-ups, weapons, cards, quest items, gates; coins optional).
              Collected things drop off the map. A legend lists what's on it.
      WORLD - every room at its place on the world grid (Map tool > WORLD MAP), joined by its
              doors; your room is outlined with you on it. Click a room to look at its map.
  * Player marks: pick a mark (star, !, ?, X, heart, dot) and click the room map to drop it;
    click a mark to take it off; CLEAR removes this room's marks. Marks and visited rooms are
    saved with the game save file.
  * Rooms you haven't been to yet: SHOW, DIM (outline only, default) or HIDE.
  * Menu editor (Tool 13) > PANELS: a MAP PANEL row - WORLD MAP, THINGS, COINS, PLAYER MARKS
    on / off, and UNVISITED ROOMS show / dim / hide.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build152_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.43", "2.10.44"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "151", "152"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The map panel code. {LAYOUT} is replaced with the world-grid layout code copied out of
# buildWorldMap, so the pause map places rooms exactly where the Map tool's WORLD MAP does.
HELPERS = r"""  // ---- Pause-menu MAP panel (build 152): room map, world map, things, player marks ----
  BS_MAP_OPTS = { world: true, things: true, coins: false, marks: true, unvisited: 'dim' };
  BS_MAP_MARKS = [['star', '\u2605', '#f8d66d'], ['bang', '!', '#ff6f91'], ['ask', '?', '#78a9ff'], ['x', '\u2715', '#f7f3ff'], ['heart', '\u2665', '#ff75bd'], ['dot', '\u25cf', '#59e391']];
  // type: [glyph, colour, legend name, collected-record type (null = never collected)]
  BS_MAP_THINGS = {
    door: ['\u25af', '#b88cff', 'door', null], save: ['\u271a', '#59e391', 'save', null], tele: ['\u25ce', '#37d0ff', 'teleport', null],
    npc: ['\u263a', '#78a9ff', 'person', null], sign: ['\u00b6', '#d8b26a', 'sign', null], boss: ['\u2620', '#ff6f91', 'boss', null],
    chest: ['\u25a3', '#f8d66d', 'chest', 'chest'], key: ['\u26b7', '#ffe07a', 'key', 'key'], heart: ['\u2665', '#ff6f91', 'heart', 'heart'],
    potion: ['\u2666', '#ff75bd', 'potion', 'potion'], powerup: ['\u2726', '#d85cff', 'power-up', 'powerup'], weapon: ['\u2694', '#cfe3ff', 'weapon', 'pickup'],
    card: ['\u2756', '#e7c6ff', 'card', 'card'], questitem: ['\u273f', '#9fe3c0', 'quest item', 'questitem'], gate: ['\u2551', '#78a9ff', 'gate', null],
    ammo: ['\u2022', '#cfe3ff', 'ammo', 'ammo'], bomb: ['\u2022', '#ff9d5c', 'bombs', 'bomb'], missilepack: ['\u2022', '#ff9d5c', 'missiles', 'missilepack'],
    coin: ['\u00b7', '#f8d66d', 'coin', 'coin']
  };
  bsMapOpts(d) { return Object.assign({}, this.BS_MAP_OPTS, ((d || this.bsMenuDesign()).map) || {}); }
  bsWorldLayout() {
    // Where every room sits on the world grid, and which rooms connect (same rules as the Map tool).
    const s = this.state, rooms = s.rooms || [], n = rooms.length;
    if (!n) return { gp: [], edges: [] };
    const GRID = Component.WM_GRID;
{LAYOUT}    return { gp: gp, edges: edges };
  }
  bsMapRoomData(ri) {
    // Tiles + entities for one room (the room you're in reads the live copy).
    const s = this.state;
    if (ri === s.roomIndex) return { cols: s.cols, rows: s.rows, tiles: s.mapTiles || [], ents: s.entities || [], name: ((s.rooms || [])[ri] || {}).name || '' };
    const r = (s.rooms || [])[ri];
    return r ? { cols: r.cols, rows: r.rows, tiles: r.tiles || [], ents: r.entities || [], name: r.name || '' } : null;
  }
  bsMapNoteSeen(ri) { const C = this._collected = this._collected || {}; C.__seen = Object.assign({}, C.__seen || {}, { [ri]: 1 }); }
  bsMapSeen(ri, preview) { if (preview) return ri === this.state.roomIndex; return ri === this.state.roomIndex || !!(((this._collected || {}).__seen) || {})[ri]; }
  bsMapMarks(ri) { return ((((this._collected || {}).__marks) || {})[ri]) || []; }
  bsMapMarkAt(ri, x, y, k) {
    // Click on the room map: take off a mark that's there, else drop the chosen mark.
    const C = this._collected = this._collected || {};
    const all = Object.assign({}, C.__marks || {}), list = (all[ri] || []).slice();
    const hit = list.findIndex(m => Math.abs(m.x - x) <= 1 && Math.abs(m.y - y) <= 1);
    if (hit >= 0) list.splice(hit, 1); else list.push({ x: x, y: y, k: k || 'star' });
    all[ri] = list; C.__marks = all;
    this.sfx && this.sfx('key');
    this.forceUpdate();
    return hit < 0;
  }
  bsMapThings(ri, o) {
    // The things to draw on a room's map: [{x, y, g, c, n}] (collected ones are left off).
    const R = this.bsMapRoomData(ri); if (!R) return [];
    const C = this._collected || {}, out = [], T = this.BS_MAP_THINGS, got = this.bsCardsGotIds();
    R.ents.forEach(e => {
      if (!e || e.cx == null) return;
      const t = T[e.type]; if (!t) return;
      if (e.type === 'coin' && !o.coins) return;
      if (t[3] && C[ri + ':' + e.cx + ',' + e.cy + ':' + t[3]]) return;
      if (e.type === 'card' && e.cardId && got.has(e.cardId)) return;
      let g = t[0], c = t[1], n = t[2];
      if (e.type === 'npc') {
        const q = this.questOf(this.npcById(e.npcId));
        if (q) { const ph = this.questPhase(q); if (ph === 0 && this.questVisible(q)) { g = '!'; c = '#f8d66d'; n = 'quest to take'; } else if (ph === 1) { g = '?'; c = '#f8d66d'; n = 'quest on'; } }
      }
      out.push({ x: e.cx + (Math.max(1, e.w || 1) - 1) / 2, y: e.cy + (Math.max(1, e.h || 1) - 1) / 2, g: g, c: c, n: n });
    });
    return out;
  }
  bsMapDrawRoom(cv, ri, o, preview) {
    // Paint one room: tiles, things, marks, the player.
    const R = this.bsMapRoomData(ri); if (!cv || !R || !R.cols) return;
    const S = cv.width / R.cols, ctx = cv.getContext('2d'); if (!ctx) return;
    const cols = this.TILE_COLORS;
    ctx.fillStyle = '#05070d'; ctx.fillRect(0, 0, cv.width, cv.height);
    for (let i = 0; i < R.cols * R.rows; i++) {
      const v = R.tiles[i] || 0; if (!v) continue;
      ctx.fillStyle = cols[v] || cols[1]; ctx.globalAlpha = 0.85;
      ctx.fillRect((i % R.cols) * S, Math.floor(i / R.cols) * S, S, S);
    }
    ctx.globalAlpha = 1;
    const glyph = (x, y, g, c, big) => {
      const px = (x + 0.5) * S, py = (y + 0.5) * S;
      if (S < 7) { ctx.fillStyle = c; ctx.fillRect(px - S * 0.45, py - S * 0.45, S * 0.9, S * 0.9); return; }
      ctx.font = 'bold ' + Math.round(S * (big ? 1.35 : 1.1)) + 'px sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.lineWidth = Math.max(2, S * 0.25); ctx.strokeStyle = '#05070d'; ctx.strokeText(g, px, py);
      ctx.fillStyle = c; ctx.fillText(g, px, py);
    };
    if (o.things) this.bsMapThings(ri, o).forEach(t => glyph(t.x, t.y, t.g, t.c));
    if (o.marks) this.bsMapMarks(ri).forEach(m => { const mk = this.BS_MAP_MARKS.find(z => z[0] === m.k) || this.BS_MAP_MARKS[0]; glyph(m.x, m.y, mk[1], mk[2], true); });
    if (ri === this.state.roomIndex) {
      const p = (this._bsDog && this.pet) ? this.pet : this.player;
      const hx = p ? (p.px + 16) / 32 : null, hy = p ? (p.py + 16) / 32 : null;
      if (hx != null) {
        ctx.beginPath(); ctx.arc(hx * S, hy * S, Math.max(3, S * 0.55), 0, Math.PI * 2);
        ctx.fillStyle = '#eb94ff'; ctx.fill(); ctx.lineWidth = Math.max(1.5, S * 0.18); ctx.strokeStyle = '#ffffff'; ctx.stroke();
      }
    }
  }
  bsMapDrawWorld(cv, L, o, preview) {
    // Paint the world grid: each room as a thumbnail in its cell, door links, your room outlined.
    const ctx = cv && cv.getContext('2d'); if (!ctx) return;
    const C = L.cell, rooms = this.state.rooms || [];
    ctx.fillStyle = '#05070d'; ctx.fillRect(0, 0, cv.width, cv.height);
    const ctr = i => ({ x: (L.gp[i].c - L.c0 + 0.5) * C, y: (L.gp[i].r - L.r0 + 0.5) * C });
    ctx.strokeStyle = 'rgba(184,140,255,0.55)'; ctx.lineWidth = Math.max(2, C * 0.05);
    L.edges.forEach(e => { if (!L.vis[e.from] || !L.vis[e.to]) return; const a = ctr(e.from), b = ctr(e.to); ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke(); });
    const tc = this.TILE_COLORS;
    rooms.forEach((r, i) => {
      if (!L.vis[i]) return;
      const R = this.bsMapRoomData(i); if (!R || !R.cols) return;
      const pad = Math.max(2, C * 0.08), box = C - pad * 2, k = box / Math.max(R.cols, R.rows);
      const ox = (L.gp[i].c - L.c0) * C + pad + (box - R.cols * k) / 2, oy = (L.gp[i].r - L.r0) * C + pad + (box - R.rows * k) / 2;
      const seen = this.bsMapSeen(i, preview), dim = !seen && o.unvisited === 'dim';
      ctx.fillStyle = '#0b0e1a'; ctx.fillRect(ox, oy, R.cols * k, R.rows * k);
      if (!dim) {
        for (let t = 0; t < R.cols * R.rows; t++) { const v = R.tiles[t] || 0; if (!v) continue; ctx.fillStyle = tc[v] || tc[1]; ctx.fillRect(ox + (t % R.cols) * k, oy + Math.floor(t / R.cols) * k, Math.ceil(k), Math.ceil(k)); }
      }
      const here = i === this.state.roomIndex;
      ctx.lineWidth = here ? Math.max(2, C * 0.06) : 1; ctx.strokeStyle = here ? '#eb94ff' : (dim ? '#2b3150' : '#5b6079');
      ctx.strokeRect(ox, oy, R.cols * k, R.rows * k);
      if (dim) { ctx.fillStyle = '#5b6079'; ctx.font = 'bold ' + Math.round(C * 0.3) + 'px sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('?', ox + R.cols * k / 2, oy + R.rows * k / 2); }
      if (o.marks && this.bsMapMarks(i).length && seen) { ctx.fillStyle = '#f8d66d'; ctx.font = 'bold ' + Math.round(C * 0.22) + 'px sans-serif'; ctx.textAlign = 'right'; ctx.textBaseline = 'top'; ctx.fillText('\u2605' + this.bsMapMarks(i).length, ox + R.cols * k - 1, oy + 1); }
      if (here && this.player) { const p = (this._bsDog && this.pet) ? this.pet : this.player; ctx.beginPath(); ctx.arc(ox + (p.px + 16) / 32 * k, oy + (p.py + 16) / 32 * k, Math.max(2.5, C * 0.06), 0, Math.PI * 2); ctx.fillStyle = '#eb94ff'; ctx.fill(); }
    });
  }
  bsMapWorldLayout(o, preview) {
    // Which rooms show on the world map, the grid window around them, and the cell size.
    const W = this.bsWorldLayout(), rooms = this.state.rooms || [], vis = rooms.map((r, i) => o.unvisited !== 'hide' || this.bsMapSeen(i, preview));
    let c0 = 99, r0 = 99, c1 = -1, r1 = -1;
    W.gp.forEach((p, i) => { if (!p || !vis[i]) return; c0 = Math.min(c0, p.c); r0 = Math.min(r0, p.r); c1 = Math.max(c1, p.c); r1 = Math.max(r1, p.r); });
    if (c1 < 0) { c0 = r0 = 0; c1 = r1 = 0; }
    const cw = c1 - c0 + 1, ch = r1 - r0 + 1, cell = Math.max(40, Math.min(110, Math.floor(Math.min(520 / cw, 420 / ch))));
    return { gp: W.gp, edges: W.edges, vis: vis, c0: c0, r0: r0, cw: cw, ch: ch, cell: cell };
  }
  bsMapPanel(d, preview, textSt) {
    // The MAP panel body: tabs, the map canvas, mark picker, legend.
    const h = React.createElement, s = this.state, o = this.bsMapOpts(d);
    const tab = o.world ? (s.bsMapTab || 'room') : 'room';
    let ri = (s.bsMapRoom != null && (s.rooms || [])[s.bsMapRoom]) ? s.bsMapRoom : s.roomIndex;
    if (!this.bsMapSeen(ri, preview) && o.unvisited !== 'show') ri = s.roomIndex;
    const small = Object.assign({}, textSt, { margin: '6px 0 0', fontSize: '0.75em', opacity: 0.85 });
    const chip = (label, on, fn, tip, extra) => h('button', { key: label + (tip || ''), title: tip || '', onClick: e => { e.stopPropagation(); fn(); },
      style: Object.assign({ padding: '3px 7px', border: '1px solid currentColor', borderRadius: '3px', background: on ? 'rgba(255,255,255,0.16)' : 'transparent', color: 'inherit', opacity: on ? 1 : 0.6, cursor: 'pointer', fontFamily: 'inherit', fontSize: '0.75em', letterSpacing: '1px', lineHeight: 1.2 }, extra || {}) }, label);
    const tabs = o.world ? h('div', { style: { display: 'flex', gap: '4px', marginBottom: '6px' } },
      chip('ROOM', tab === 'room', () => this.setState({ bsMapTab: 'room' }), 'This room up close'),
      chip('WORLD', tab === 'world', () => this.setState({ bsMapTab: 'world' }), 'Every room'),
      tab === 'room' && ri !== s.roomIndex ? chip('\u25c2 HERE', false, () => this.setState({ bsMapRoom: null }), 'Back to the room you\u2019re in', { marginLeft: 'auto' }) : null) : null;
    const cvStyle = { display: 'block', maxWidth: '100%', maxHeight: '300px', width: 'auto', height: 'auto', margin: '0 auto', imageRendering: 'auto', borderRadius: '3px', border: '1px solid rgba(255,255,255,0.15)' };
    if (tab === 'world') {
      const L = this.bsMapWorldLayout(o, preview);
      const cv = h('canvas', { key: 'wm', width: L.cw * L.cell, height: L.ch * L.cell, role: 'img', 'aria-label': 'World map', style: Object.assign({}, cvStyle, { cursor: 'pointer' }),
        ref: el => { if (el) this.bsMapDrawWorld(el, L, o, preview); },
        onClick: e => {
          const b = e.currentTarget.getBoundingClientRect(), c = L.c0 + Math.floor((e.clientX - b.left) / b.width * L.cw), r = L.r0 + Math.floor((e.clientY - b.top) / b.height * L.ch);
          const i = L.gp.findIndex((p, k) => p && L.vis[k] && p.c === c && p.r === r);
          if (i < 0) return;
          if (!this.bsMapSeen(i, preview) && o.unvisited !== 'show') return;
          this.setState({ bsMapTab: 'room', bsMapRoom: i === s.roomIndex ? null : i });
        } });
      const seenN = (s.rooms || []).filter((r, i) => this.bsMapSeen(i, preview)).length;
      return h('div', null, tabs, cv, h('p', { style: small }, 'Rooms visited ' + seenN + ' / ' + (s.rooms || []).length + ' \u00b7 click a room to look'));
    }
    const R = this.bsMapRoomData(ri);
    if (!R || !R.cols) return h('p', { style: small }, 'No map here.');
    const S = Math.max(3, Math.min(18, Math.floor(Math.min(560 / R.cols, 420 / R.rows))));
    const markK = s.bsMapMark || 'star', canMark = o.marks && !preview;
    const cv = h('canvas', { key: 'rm' + ri, width: R.cols * S, height: R.rows * S, role: 'img', 'aria-label': 'Map of ' + R.name, style: Object.assign({}, cvStyle, { cursor: canMark ? 'crosshair' : 'default' }),
      ref: el => { if (el) this.bsMapDrawRoom(el, ri, o, preview); },
      onClick: canMark ? (e => { const b = e.currentTarget.getBoundingClientRect(); this.bsMapMarkAt(ri, Math.floor((e.clientX - b.left) / b.width * R.cols), Math.floor((e.clientY - b.top) / b.height * R.rows), markK); }) : undefined });
    const marksRow = o.marks ? h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '3px', marginTop: '6px', alignItems: 'center' } },
      this.BS_MAP_MARKS.map(m => chip(m[1], markK === m[0], () => this.setState({ bsMapMark: m[0] }), 'Mark with ' + m[1], { color: m[2], borderColor: m[2], minWidth: '24px' })),
      this.bsMapMarks(ri).length && !preview ? chip('CLEAR', false, () => { if (!window.confirm('Take every mark off this room\u2019s map?')) return; const C = this._collected || {}; const all = Object.assign({}, C.__marks || {}); delete all[ri]; C.__marks = all; this.forceUpdate(); }, 'Take every mark off this room', { marginLeft: 'auto' }) : null) : null;
    const seenTypes = {}, legend = [];
    if (o.things) this.bsMapThings(ri, o).forEach(t => { if (!seenTypes[t.n]) { seenTypes[t.n] = 1; legend.push(h('span', { key: t.n, style: { whiteSpace: 'nowrap' } }, h('b', { style: { color: t.c } }, t.g), ' ' + t.n)); } });
    const where = R.name + (ri === s.roomIndex ? ' \u00b7 you are here' : '');
    return h('div', null, tabs, cv, marksRow,
      h('p', { style: Object.assign({}, small, { fontSize: '0.85em', opacity: 1 }) }, where),
      legend.length ? h('p', { style: Object.assign({}, small, { display: 'flex', flexWrap: 'wrap', gap: '2px 9px' }) }, legend) : null,
      canMark ? h('p', { style: small }, 'Click the map to drop a mark \u00b7 click a mark to take it off') : null);
  }
  bsMapMenuOpts(d, btn) {
    // Menu editor: the MAP PANEL options row (only while the MAP panel is shown).
    if (!d.panels.some(x => x.id === 'map' && x.on !== false)) return null;
    const h = React.createElement, o = this.bsMapOpts(d);
    const set = (k, v) => this.bsMenuEdit(dd => { dd.map = Object.assign({}, dd.map || {}, { [k]: v }); });
    const tg = (k, label, tip) => btn(label, () => set(k, !o[k]), tip, Object.assign({ flex: 1, padding: '5px 2px' }, o[k] ? { borderColor: '#78a9ff', color: '#f7f3ff', background: 'rgba(120,169,255,0.14)' } : { color: '#5b6079' }));
    const uv = (v, label) => btn(label, () => set('unvisited', v), 'Rooms the player hasn\u2019t been to yet', Object.assign({ flex: 1, padding: '5px 2px' }, o.unvisited === v ? { borderColor: '#78a9ff', color: '#f7f3ff', background: 'rgba(120,169,255,0.14)' } : {}));
    return h('div', { style: { marginTop: '8px', padding: '8px', border: '1px solid #23283f', borderRadius: '4px', background: 'rgba(120,169,255,0.04)' } },
      h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: '#78a9ff', marginBottom: '6px' } }, 'MAP PANEL'),
      h('div', { style: { display: 'flex', gap: '4px' } },
        tg('world', 'WORLD MAP', 'A WORLD tab with every room'), tg('things', 'THINGS', 'Doors, saves, people, chests, items\u2026 on the map'),
        tg('coins', 'COINS', 'Coins on the map too'), tg('marks', 'MARKS', 'Players can drop their own marks')),
      h('div', { style: { display: 'flex', gap: '4px', marginTop: '4px', alignItems: 'center' } },
        h('span', { style: { fontSize: '9px', color: '#8f93af', whiteSpace: 'nowrap', marginRight: '2px' } }, 'UNVISITED'), uv('show', 'SHOW'), uv('dim', 'DIM'), uv('hide', 'HIDE')));
  }
  bsMap() {"""

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Pause map (2.10.44): world layout covers every room, things + marks, unvisited options.
      {
        const keep = { col: this._collected, md: this.state.menuDesign };
        this._collected = {};
        const L = this.bsWorldLayout(), n = (this.state.rooms || []).length;
        const okLayout = L.gp.length === n && L.gp.every(p => p && p.c >= 0 && p.r >= 0) && new Set(L.gp.map(p => p.c + ',' + p.r)).size === n;
        const added = this.bsMapMarkAt(0, 4, 4, 'bang'), one = this.bsMapMarks(0).length === 1 && this.bsMapMarks(0)[0].k === 'bang';
        const removed = !this.bsMapMarkAt(0, 4, 5, 'star') && this.bsMapMarks(0).length === 0;
        this.bsMapNoteSeen(1);
        const seen = this.bsMapSeen(1, false) && (n < 3 || !this.bsMapSeen(2, false));
        const hide = this.bsMapWorldLayout(Object.assign({}, this.BS_MAP_OPTS, { unvisited: 'hide' }), false).vis.filter(Boolean).length;
        const things = this.bsMapThings(this.state.roomIndex, this.BS_MAP_OPTS).every(t => t.g && t.c && t.n);
        ok('pause map: world layout places every room once, marks drop + lift, visited rooms remembered, HIDE hides the rest',
          okLayout && added && one && removed && seen && hide <= Math.min(n, 2) && things && this.bsMapOpts({ map: { coins: true } }).coins === true && this.bsMapOpts({}).unvisited === 'dim',
          [okLayout, added, one, removed, seen, hide, things]);
        this._collected = keep.col; this.state.menuDesign = keep.md;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.44', color: '#78a9ff', rows: [
          ['Pause map: WORLD', 'The MAP panel has ROOM and WORLD tabs. WORLD shows every room where it sits on the world grid, joined by its doors, with you on it. Click a room to look at its map.'],
          ['Pause map: things', 'Room maps show doors, saves, teleports, people (! = a quest to take, ? = a quest you\u2019re on), signs, bosses, chests, keys, hearts, potions, power-ups, weapons, cards, quest items and gates, with a legend. Collected things drop off.'],
          ['Pause map: marks', 'Pick a mark (\u2605 ! ? \u2715 \u2665 \u25cf) and click the map to drop it; click it again to lift it. Marks and visited rooms save with the game.'],
          ['Menu editor: MAP PANEL', 'Turn WORLD MAP, THINGS, COINS and MARKS on or off, and choose whether rooms not visited yet SHOW, DIM or HIDE.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    # The MAP panel body.
    ("      map: () => h('section', { key: 'map', style: panelStyle }, h2('MAP'), this.bsMap(), p((s.rooms[s.roomIndex] || {}).name || '')),",
     "      map: () => h('section', { key: 'map', style: panelStyle }, h2('MAP'), this.bsMenuSafe('map', () => this.bsMapPanel(d, preview, textSt))),"),
    # Menu editor options under PANELS.
    ("      panelRows,\n      h('div', { style: { display: 'flex', gap: '4px', marginTop: '6px' } }, layoutBtn('row'",
     "      panelRows,\n      this.bsMapMenuOpts(d, btn),\n      h('div', { style: { display: 'flex', gap: '4px', marginTop: '6px' } }, layoutBtn('row'"),
    # Visited rooms: the start room and every room entered.
    ("    this._fogSeen = {}; this._fogInitRoom = [r, playIdx];",
     "    this._fogSeen = {}; this._fogInitRoom = [r, playIdx];\n    this.bsMapNoteSeen(playIdx);"),
    ("    if (idx < 0 || idx >= rooms.length || idx === this.state.roomIndex) return;\n    this.clearArrows();",
     "    if (idx < 0 || idx >= rooms.length || idx === this.state.roomIndex) return;\n    this.bsMapNoteSeen(idx);\n    this.clearArrows();"),
    # Each pause opens the map on the room you're in.
    ("    this.setState({ paused: p, menuIndex: 0 });", "    this.setState({ paused: p, menuIndex: 0, bsMapRoom: null });"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def layout_code(app):
    """Copy the room-placement code out of buildWorldMap (resolve ... BFS) for bsWorldLayout."""
    a = app.index("  buildWorldMap() {")
    b = app.index("    const resolve = (src, to) => {", a)
    c = app.index("    this._wmPos = gp;\n", b)
    code = app[b:c]
    if "CE(" in code or "CELL" in code:
        raise ValueError("world layout code now draws - re-check the slice")
    return code


def patch_app(app):
    """All build 152 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    patch("  bsMap() {", HELPERS.replace("{LAYOUT}", layout_code(app)))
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.43'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.43'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 151 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 152 bundle")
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
