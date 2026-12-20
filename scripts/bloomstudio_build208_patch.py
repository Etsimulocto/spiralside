"""Patch the spiralside.com BloomStudio bundle from build 207 to build 208: Assets page rebuild + inspector.

  Assets page (viewport):
  * One card size for everything (Tiles and Decor were 6 / 8 giant columns).
  * New sections: IMAGES (every imported room background / image layer / overlay, with its size),
    PET, WEAPONS & WANDS, GEAR, CARDS, ENDINGS, TIMERS, RULES, SONGS - next to SPRITES, TILES,
    DECOR, ROOMS, CAST, DIALOGUE and SOUND FX.
  * Click selects an asset (details in the inspector); double-click jumps to its editor.
  Assets inspector (was empty):
  * PROJECT SIZE meter (images are the heavy part of every save), clickable counts.
  * FIND box, SHOW section toggles, CARD SIZE S / M / L.
  * SELECTED: big preview, details, OPEN IN EDITOR, PNG x8 download, DUPLICATE (sprites).
  * SPRITE SHEET export.
  Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build208_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.99", "2.11.0"   # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "207", "208"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- ASSETS page + inspector (build 208) ----
  bsAssetSections() {
    // Every asset the project holds, grouped. Item: { id, name, sub, url, color, el, badge, open, png, dup }.
    const s = this.state, go = (patch) => this.setState(patch);
    const tool = (t, patch) => () => { go(Object.assign({ activeTool: t }, patch || {})); };
    const sprUrl = (i) => (i != null && i >= 0 && this.spriteHasArt(i)) ? this.spriteDataURL(i) : null;
    const kb = (u) => u ? Math.round(u.length * 0.75 / 1024) : 0;
    const out = [];
    const sec = (id, title, color, items, wide) => { out.push({ id: id, title: title, color: color, items: items, wide: !!wide }); };
    sec('sprites', 'SPRITES', '#d85cff', (s.sprites || []).map((sp, i) => { const u = sprUrl(i); return { id: 's' + i, name: sp.name || ('sprite ' + (i + 1)), sub: this.pxN(sp.pixels) + '\u00d7' + this.pxN(sp.pixels) + ' \u00b7 ' + this.spFrames(sp).length + ' frame' + (this.spFrames(sp).length > 1 ? 's' : ''),
      url: u, badge: i === s.playerSprite ? 'PLAYER' : (i === s.petSprite ? 'PET' : ''), png: u, dup: i, open: tool('Sprite', { spriteIndex: i }) }; }));
    sec('tiles', 'TILES', '#59e391', [1, 2, 3, 4, 5, 6, 7].map(v => { const u = this.tileHasArt(v) ? this.tileArtDataURL(v) : null; return { id: 't' + v, name: this.TILE_NAMES[v], sub: u ? 'painted tile' : 'plain colour', url: u, color: this.TILE_COLORS[v], fill: !u, png: u,
      open: () => { go({ activeTool: 'Tiles' }); this.setTileEdit(v); } }; }));
    sec('decor', 'DECOR', '#59e391', (s.decorTiles || []).map((dt, i) => { const u = this.decorHasArt(i) ? this.decorDataURL(i) : null; return { id: 'd' + i, name: dt.name || ('decor ' + (i + 1)), sub: 'decor tile', url: u, png: u,
      open: () => { go({ activeTool: 'Tiles' }); this.selectDecorEdit(i); } }; }));
    sec('rooms', 'ROOMS', '#78a9ff', (s.rooms || []).map((r, i) => { const ents = (i === s.roomIndex ? s.entities : r.entities) || []; return { id: 'r' + i, name: r.name || ('room ' + (i + 1)), sub: (r.cols || s.cols) + '\u00d7' + (r.rows || s.rows) + ' \u00b7 ' + ents.length + ' things \u00b7 ' + (r.mode || 'topdown'),
      url: this.bsAssetRoomMini(r, i), url2: this.roomBgURL(r), color: '#0e1120', badge: i === s.roomIndex ? 'HERE' : '', open: () => { go({ activeTool: 'Map' }); this.switchRoom(i); } }; }), true);
    const imgs = [];
    (s.rooms || []).forEach((r, i) => {
      const nm = r.name || ('room ' + (i + 1)), at = () => { go({ activeTool: 'Map' }); this.switchRoom(i); };
      if (r.bgImage && r.bg === 'image') imgs.push({ id: 'ib' + i, name: nm + ' \u00b7 background', url: r.bgImage, kb: kb(r.bgImage), open: at });
      if (r.bgLayer && r.bgLayer.img && r.bgLayer.src !== 'sprite') imgs.push({ id: 'il' + i, name: nm + ' \u00b7 image layer', url: r.bgLayer.img, kb: kb(r.bgLayer.img), open: at });
      if (r.overlay && r.overlay.img && r.overlay.src !== 'sprite') imgs.push({ id: 'io' + i, name: nm + ' \u00b7 overlay', url: r.overlay.img, kb: kb(r.overlay.img), open: at });
    });
    imgs.sort((a, b) => b.kb - a.kb).forEach(x => { x.sub = x.kb + ' KB'; x.png = x.url; x.badge = x.kb >= 300 ? 'BIG' : ''; });
    sec('images', 'IMAGES \u00b7 biggest first', '#ff75bd', imgs, true);
    const enemies = s.enemies || [], npcs = s.npcs || [];
    const cast = [{ id: 'cp', name: 'Player', sub: 'hero', url: sprUrl(s.playerSprite), color: '#ff75bd', badge: 'HERO', open: tool('Actor', { actorIndex: 0 }) }];
    enemies.forEach((en, i) => cast.push({ id: 'ce' + i, name: en.name || 'Enemy', sub: 'enemy', url: sprUrl(en.sprite), color: en.color, open: tool('Actor', { actorIndex: i + 1 }) }));
    npcs.forEach((np, i) => cast.push({ id: 'cn' + i, name: np.name || 'NPC', sub: 'npc', url: sprUrl(np.sprite), color: np.color, open: tool('Actor', { actorIndex: 1 + enemies.length + i, activeNpc: np.id }) }));
    this.bossList().forEach((b, bi) => cast.push({ id: 'cb' + bi, name: b.name || 'Boss', sub: 'boss', url: sprUrl(b.sprite), color: b.color || '#d85cff', badge: 'BOSS', open: tool('Actor', { bossIndex: bi }) }));
    if (s.petSprite != null && s.petSprite >= 0) cast.push({ id: 'cpet', name: s.petName || 'Pet', sub: 'pet', url: sprUrl(s.petSprite), color: '#f8d66d', badge: 'PET', open: tool('Actor') });
    sec('cast', 'CAST', '#ff9d5c', cast);
    const W = this.WEAPONS || {}, wl = Object.keys(W).map(k => ({ id: 'w' + k, name: W[k].name || k, sub: (W[k].tag || 'weapon') + ' \u00b7 ' + (W[k].dmg || 1) + ' dmg', color: W[k].color || '#cfe3ff', open: tool('Actor') }));
    this.bsWandList().forEach(w => { if (w && w.id) wl.push({ id: 'wa' + w.id, name: w.name || 'Wand', sub: 'wand', color: w.c1 || '#d85cff', badge: 'WAND', open: tool('Actor', { wandSel: w.id }) }); });
    sec('weapons', 'WEAPONS & WANDS', '#cfe3ff', wl.filter(x => !/^wwand_/.test(x.id)));
    sec('gear', 'GEAR', '#8f93af', (this.BS_GEAR_LIST || []).map(([k, l]) => ({ id: 'g' + k, name: ((s.gearNames || {})[k]) || l, sub: 'gear', color: '#8f93af', open: tool('Actor') })));
    sec('cards', 'CARDS', '#f8d66d', this.bsCards().map(c => ({ id: 'k' + c.id, name: c.name || 'card', sub: c.kind || 'card', card: c, open: () => go({ activeTool: 'Map', brushKind: 'card' }) })));
    sec('dialogue', 'DIALOGUE', '#78a9ff', (s.dialogues || []).map((dg, i) => ({ id: 'q' + i, name: dg.speaker || 'Speaker', sub: (dg.lines || []).length + ' lines', color: dg.color || '#78a9ff', open: tool('Dialogue', { dialogueIndex: i }) })));
    sec('endings', 'ENDINGS', '#f8d66d', (s.endings || []).map((en, i) => ({ id: 'e' + i, name: en.name || ('ending ' + (i + 1)), sub: (en.pages || []).length + ' pages', color: '#f8d66d', open: tool('Dialogue') })));
    sec('timers', 'TIMERS', '#59e391', (s.timers || []).map((tm, i) => ({ id: 'tm' + i, name: tm.name || ('timer ' + (i + 1)), sub: 'timer', color: '#59e391', open: tool('Logic', { timerIndex: i }) })));
    sec('rules', 'RULES', '#59e391', (s.rules || []).map((ru, i) => ({ id: 'ru' + i, name: ru.name || ('rule ' + (i + 1)), sub: 'WHEN \u2192 THEN', color: '#2a7d43', open: tool('Logic', { logicIndex: i }) })));
    sec('songs', 'SONGS', '#d85cff', this.songBank8().map((sg, i) => sg ? { id: 'sg' + i, name: (sg && sg.name) || ('song ' + (i + 1)), sub: 'song slot ' + (i + 1), color: '#d85cff', open: tool('Music') } : null).filter(Boolean));
    return out;
  }
  bsAssetRoomMini(r, i) {
    // Tiny map of a room: one pixel per tile in its tile colour (void stays see-through), cached.
    const s = this.state, tiles = i === s.roomIndex ? s.mapTiles : r.tiles, cols = (i === s.roomIndex ? s.cols : r.cols) || s.cols, rows = (i === s.roomIndex ? s.rows : r.rows) || s.rows;
    if (!Array.isArray(tiles) || !tiles.length) return null;
    this._asMini = this._asMini || new WeakMap();
    const c = this._asMini.get(tiles); if (c) return c;
    const cv = document.createElement('canvas'); cv.width = cols; cv.height = rows;
    const g = cv.getContext('2d');
    for (let k = 0; k < cols * rows; k++) { const v = tiles[k]; if (!v) continue; g.fillStyle = this.TILE_COLORS[v] || '#888'; g.fillRect(k % cols, Math.floor(k / cols), 1, 1); }
    const u = cv.toDataURL(); this._asMini.set(tiles, u); return u;
  }
  bsAssetSize() {
    // Project size (what every save uploads), cached until the big arrays change.
    const s = this.state, refs = [s.rooms, s.sprites, s.tileArt, s.decorTiles, s.gameCards, s.menuDesign, s.titleDesign, s.endings, s.music];
    if (this._asSzRefs && refs.every((r, i) => r === this._asSzRefs[i])) return this._asSz;
    let n = 0; try { n = JSON.stringify(this.projectData()).length; } catch (e) {}
    this._asSzRefs = refs; this._asSz = n;
    return n;
  }
  bsAssetPng(url, name) {
    // Download a picture enlarged x8 with hard pixels (max 2048px).
    const im = new Image();
    im.onload = () => {
      const k = Math.max(1, Math.min(8, Math.floor(2048 / Math.max(im.naturalWidth, im.naturalHeight))));
      const cv = document.createElement('canvas'); cv.width = im.naturalWidth * k; cv.height = im.naturalHeight * k;
      const g = cv.getContext('2d'); g.imageSmoothingEnabled = false; g.drawImage(im, 0, 0, cv.width, cv.height);
      const a = document.createElement('a'); a.href = cv.toDataURL('image/png'); a.download = String(name || 'asset').replace(/[^a-z0-9_-]+/gi, '_') + '.png'; a.click();
      this.log('Downloaded ' + a.download, '#59e391');
    };
    im.src = url;
  }
  bsAssetDupSprite(i) {
    // Copy a sprite (all frames) to a new slot at the end and select it.
    this.setState(st => { const sp = (st.sprites || [])[i]; if (!sp) return null; const cp = JSON.parse(JSON.stringify(sp)); cp.name = (sp.name || 'sprite') + ' copy'; const sprites = st.sprites.concat([cp]); return { sprites: sprites, assetSel: 'sprites:s' + (sprites.length - 1) }; });
    setTimeout(() => this.saveState(), 0);
    this.log('Sprite duplicated', '#d85cff');
  }
  bsAssetThumb(it, w, hgt) {
    // Square (or wide) preview: picture, card, or colour chip on a checkerboard.
    const h = React.createElement;
    const base = { width: w + 'px', height: hgt + 'px', flex: '0 0 auto', borderRadius: '4px', overflow: 'hidden', display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/10px 10px' };
    if (it.card) return h('div', { 'data-art': '1', style: base }, this.bsCardEl(it.card, Math.round(Math.min(w, hgt) * 0.7), { mini: true }));
    if (it.fill) return h('div', { style: Object.assign(base, { background: it.color || '#2b3150' }) });
    if (it.url && it.url2) return h('div', { 'data-art': '1', style: Object.assign(base, { backgroundImage: 'url(' + it.url + '),url(' + it.url2 + ')', backgroundSize: '100% 100%,100% 100%', backgroundRepeat: 'no-repeat', imageRendering: 'pixelated' }) });
    if (it.url) return h('div', { 'data-art': '1', style: Object.assign(base, { backgroundImage: 'url(' + it.url + '),repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%)', backgroundSize: 'contain,10px 10px', backgroundRepeat: 'no-repeat,repeat', backgroundPosition: 'center,0 0', imageRendering: 'pixelated' }) });
    return h('div', { style: base }, h('div', { style: { width: '46%', height: '46%', borderRadius: '3px', background: it.color || '#2b3150', boxShadow: '0 0 8px ' + (it.color || '#2b3150') } }));
  }
  bsAssetsPage() {
    // Viewport: every section as a grid of same-size cards.
    const h = React.createElement, s = this.state, q = String(s.assetQ || '').trim().toLowerCase(), hide = s.assetHide || {};
    const sz = ({ s: 44, m: 60, l: 84 })[s.assetSize || 'm'] || 60;
    const secs = this.bsAssetSections();
    const card = (sec, it) => {
      const key = sec.id + ':' + it.id, sel = s.assetSel === key, w = sec.wide ? Math.round(sz * 1.5) : sz;
      return h('div', { key: it.id, title: it.name + (it.sub ? ' \u00b7 ' + it.sub : '') + ' \u2014 double-click to open',
          onClick: () => this.setState({ assetSel: key }), onDoubleClick: () => it.open && it.open(),
          style: { display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '5px', padding: '6px', borderRadius: '5px', cursor: 'pointer', minWidth: 0,
            border: '1px solid ' + (sel ? '#d85cff' : '#2b3150'), background: sel ? 'rgba(216,92,255,0.12)' : '#141829', boxShadow: sel ? '0 0 10px rgba(216,92,255,0.35)' : 'none' } },
        this.bsAssetThumb(it, w, sz),
        h('div', { style: { width: '100%', fontSize: '8px', color: sel ? '#f7f3ff' : '#c7cbe0', textAlign: 'center', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } }, it.name),
        it.badge ? h('div', { style: { fontSize: '7px', letterSpacing: '1px', color: it.badge === 'BIG' ? '#ff6f91' : '#ff75bd' } }, '\u25c6 ' + it.badge) : null);
    };
    const shown = secs.map(sec => Object.assign({}, sec, { items: q ? sec.items.filter(it => (it.name + ' ' + (it.sub || '')).toLowerCase().indexOf(q) >= 0) : sec.items }))
      .filter(sec => !hide[sec.id] && sec.items.length);
    const mus = this.getMusic();
    return h('div', null,
      h('div', { style: { fontSize: '13px', color: '#d85cff', letterSpacing: '2px', marginBottom: '4px' } }, 'ASSET \u00b7 BROWSER'),
      h('div', { style: { fontSize: '10px', color: '#7a7f9c', marginBottom: '16px' } }, 'Click an asset to see it in the inspector \u00b7 double-click to jump to its editor.' + (q ? '  \u00b7  finding \u201c' + q + '\u201d' : '')),
      shown.length ? null : h('div', { style: { fontSize: '10px', color: '#5b6079', padding: '20px 0' } }, q ? 'Nothing matches \u201c' + q + '\u201d.' : 'Every section is hidden \u2014 turn some on in the inspector.'),
      shown.map(sec => h('div', { key: sec.id, id: 'bsas-' + sec.id, style: { marginBottom: '20px' } },
        h('div', { style: { display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '8px' } },
          h('span', { style: { fontSize: '11px', letterSpacing: '1px', color: sec.color } }, sec.title),
          h('span', { style: { fontSize: '9px', color: '#5b6079' } }, String(sec.items.length))),
        h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(' + ((sec.wide ? Math.round(sz * 1.5) : sz) + 14) + 'px,1fr))', gap: '7px' } }, sec.items.map(it => card(sec, it))))),
      hide.sound ? null : h('div', { id: 'bsas-sound', style: { marginBottom: '20px' } },
        h('div', { style: { display: 'flex', alignItems: 'baseline', gap: '8px', marginBottom: '8px' } },
          h('span', { style: { fontSize: '11px', letterSpacing: '1px', color: '#f8d66d' } }, 'SOUND FX \u00b7 TAP TO HEAR'),
          h('span', { style: { fontSize: '9px', color: '#5b6079' } }, 'music ' + (mus.bpm || 112) + ' BPM')),
        h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px' } }, this.SFX_ORDER.map(([id, label]) => h('button', { key: id, onClick: () => { this.resumeAudio(); this.sfx(id, true); },
          style: { padding: '6px 10px', borderRadius: '20px', border: '1px solid #4a3f1a', background: 'rgba(248,214,109,0.08)', color: '#f8d66d', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u266a ' + label)))));
  }
  bsAssetsInsp() {
    // Inspector for the Assets tool.
    const h = React.createElement, s = this.state, secs = this.bsAssetSections(), hide = s.assetHide || {};
    const head = (t, col) => h('div', { 'data-hd': '1', style: { fontSize: '10px', letterSpacing: '1px', color: col || '#8f93af', margin: '14px 0 7px' } }, t);
    const chip = (label, on, fn, tip, col) => h('button', { key: label, title: tip || '', onClick: fn, style: { padding: '4px 7px', border: '1px solid ' + (on ? (col || '#d85cff') : '#2b3150'), borderRadius: '3px', background: on ? 'rgba(216,92,255,0.14)' : '#20243b', color: on ? '#f7f3ff' : '#8f93af', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const jump = (id) => { const el = document.getElementById('bsas-' + id); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); };
    // Project size meter.
    const bytes = this.bsAssetSize(), mb = bytes / 1048576, pct = Math.min(100, Math.round(mb / 4 * 100));
    const col = mb < 1 ? '#59e391' : (mb < 2.5 ? '#f8d66d' : '#ff6f91');
    const imgSec = secs.find(x => x.id === 'images'), imgKb = imgSec ? imgSec.items.reduce((a, x) => a + (x.kb || 0), 0) : 0;
    // Selected asset.
    let sel = null, selSec = null;
    if (s.assetSel) { const p = s.assetSel.split(':'); selSec = secs.find(x => x.id === p[0]); sel = selSec ? selSec.items.find(it => it.id === p.slice(1).join(':')) : null; }
    const big = (it) => this.bsAssetThumb(it, selSec && selSec.wide ? 200 : 132, 132);
    return this.bsAsGroup(h, [
      head('PROJECT SIZE', '#d85cff'),
      h('div', { 'data-secskip': '1', title: 'Everything one save writes (this browser and the cloud). Imported images are usually the heaviest part.', style: { cursor: 'help' } },
        h('div', { style: { display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: '#e7e2f5', marginBottom: '4px' } }, h('span', null, '\u2248 ' + (mb >= 1 ? mb.toFixed(2) + ' MB' : Math.round(bytes / 1024) + ' KB')), h('span', { style: { color: col } }, mb < 1 ? 'light' : (mb < 2.5 ? 'getting heavy' : 'heavy'))),
        h('div', { style: { height: '6px', borderRadius: '3px', background: '#20243b', overflow: 'hidden' } }, h('div', { style: { width: pct + '%', height: '100%', background: col } })),
        h('div', { style: { fontSize: '8px', color: '#5b6079', marginTop: '4px', lineHeight: 1.5 } }, 'Imported images: ' + imgKb + ' KB' + (imgKb > 400 ? ' \u2014 the biggest are listed first under IMAGES.' : ''))),
      head('IN THIS GAME'),
      h('div', { 'data-secskip': '1', style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '4px' } }, secs.filter(x => x.items.length).map(x => h('button', { key: x.id, onClick: () => jump(x.id), title: 'Jump to ' + x.title,
        style: { display: 'flex', justifyContent: 'space-between', gap: '4px', padding: '4px 6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#c7cbe0', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit', textAlign: 'left' } },
        h('span', { style: { whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' } }, x.title.split(' \u00b7 ')[0]), h('span', { style: { color: x.color } }, String(x.items.length))))),
      head('FIND'),
      h('input', { 'data-secskip': '1', value: s.assetQ || '', placeholder: 'name\u2026', onChange: e => this.setState({ assetQ: e.target.value }), onKeyDown: e => e.stopPropagation(), onKeyUp: e => e.stopPropagation(),
        style: { width: '100%', boxSizing: 'border-box', padding: '5px 7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '10px', fontFamily: 'inherit' } }),
      head('SHOW'),
      h('div', { 'data-secskip': '1', style: { display: 'flex', flexWrap: 'wrap', gap: '3px' } },
        secs.map(x => x.id).concat(['sound']).map(id => chip((secs.find(x => x.id === id) || { title: 'SOUND FX' }).title.split(' \u00b7 ')[0].replace(' & WANDS', ''), !hide[id], () => this.setState({ assetHide: Object.assign({}, hide, { [id]: !hide[id] }) }), 'Show / hide this section')),
        chip('ALL', false, () => this.setState({ assetHide: {} }), 'Show every section', '#59e391')),
      head('CARD SIZE'),
      h('div', { 'data-secskip': '1', style: { display: 'flex', gap: '3px' } }, [['s', 'S'], ['m', 'M'], ['l', 'L']].map(([k, l]) => h('div', { key: k, style: { flex: 1, display: 'flex' } }, chip(l, (s.assetSize || 'm') === k, () => this.setState({ assetSize: k }), 'Card size')))),
      head('SELECTED', '#ff75bd'),
      sel ? h('div', { 'data-secskip': '1', style: { padding: '9px', border: '1px solid #2b3150', borderRadius: '4px', background: '#141829' } },
        h('div', { style: { display: 'flex', justifyContent: 'center', marginBottom: '8px' } }, big(sel)),
        h('div', { style: { fontSize: '11px', color: '#f7f3ff', wordBreak: 'break-word' } }, sel.name),
        h('div', { style: { fontSize: '8px', letterSpacing: '1px', color: '#7a7f9c', margin: '3px 0 8px' } }, selSec.title.split(' \u00b7 ')[0] + (sel.sub ? ' \u00b7 ' + sel.sub : '') + (sel.badge ? ' \u00b7 ' + sel.badge : '')),
        h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '4px' } },
          sel.open ? chip('\u2197 OPEN IN EDITOR', true, () => sel.open(), 'Jump to where this is edited') : null,
          sel.png ? chip('\u2b07 PNG \u00d78', false, () => this.bsAssetPng(sel.png, sel.name), 'Download this picture, enlarged with hard pixels', '#59e391') : null,
          sel.dup != null ? chip('\u2398 DUPLICATE', false, () => this.bsAssetDupSprite(sel.dup), 'Copy this sprite (all frames) to a new slot', '#78a9ff') : null))
        : h('div', { 'data-secskip': '1', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.6 } }, 'Click any asset in the browser to see it here.'),
      head('EXPORT'),
      h('div', { 'data-secskip': '1', style: { display: 'flex' } }, h('div', { style: { flex: 1, display: 'flex' } }, chip('\u2b07 ALL SPRITES AS ONE SHEET (PNG)', false, () => this.exportSpriteSheet(), 'Every painted sprite, one row each, frames across', '#59e391')))]);
  }
  bsAsGroup(h, kids) {
    // Wrap each heading + the blocks under it as ONE explicit inspector section (data-sec), so the
    // move / fold arrows sit on the heading only and never on the controls.
    const out = []; let cur = null;
    kids.forEach(k => { if (!k) return; if ((k.props && k.props['data-hd']) || !cur) { cur = []; out.push(cur); } cur.push(k); });
    return h('div', null, out.map((g, i) => h('div', { key: 'as' + i, 'data-sec': '1' }, ...g)));
  }
"""

SELF_TEST = r"""      // Build 208: the Assets browser lists every section and the inspector builds.
      {
        const secs = this.bsAssetSections(), ids = secs.map(x => x.id);
        const r = [['sprites', 'tiles', 'decor', 'rooms', 'images', 'cast', 'weapons', 'gear', 'cards', 'dialogue', 'timers', 'rules'].every(k => ids.indexOf(k) >= 0),
          secs.find(x => x.id === 'tiles').items.length === 7, !!this.bsAssetsPage(), !!this.bsAssetsInsp(), this.bsAssetSize() > 0];
        ok('Assets: all sections, page + inspector build, project size measured', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.11.0', color: '#d85cff', rows: [
          ['Assets page', 'Every asset is a same-size card \u2014 no more giant tiles. New sections: IMAGES (biggest first, with sizes), PET, WEAPONS & WANDS, GEAR, CARDS, ENDINGS, TIMERS, RULES, SONGS. Click selects, double-click opens the editor.'],
          ['Assets inspector', 'PROJECT SIZE meter, clickable counts, FIND, SHOW toggles, CARD SIZE, and the selected asset with OPEN IN EDITOR, PNG \u00d78 download and DUPLICATE for sprites, plus a sprite-sheet export.']
        ] },
"""

NEW_BLK = '<sc-if value="{{ showAssets }}" hint-placeholder-val="{{ true }}">\n          <div style="width:100%;max-height:100%;overflow-y:auto;overflow-x:hidden;padding:4px 16px 20px">{{ assetsPageEl }}</div>\n        </sc-if>'

PATCHES = [
    ("  buildAssetVals(t) {", CODE + "  buildAssetVals(t) {"),
    ('<sc-if value="{{ showAssets }}" hint-placeholder-val="{{ true }}">\n          <div style="width:100%;max-height:100%;overflow-y:auto;overflow-x:hidden;padding:4px 16px 20px">\n            <div style="font-family:\'Silkscreen\',monospace;font-size:13px;color:#d85cff;letter-spacing:2px;margin-bottom:4px">ASSET \xb7 BROWSER</div>\n            <div style="font-size:10px;color:#7a7f9c;margin-bottom:20px">Everything your game uses \u2014 click any asset to jump to its editor.</div>\n\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">SPRITES</div>\n            <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(80px,1fr));gap:9px;margin-bottom:24px">\n              <sc-for list="{{ assetSprites }}" as="sp" hint-placeholder-count="6">\n                <div onclick="{{ sp.onClick }}" style="{{ sp.cardStyle }}" style-hover="border-color:#d85cff">\n                  <div style="background:repeating-conic-gradient(#151a30 0 25%, #0e1120 0 50%) 0 0/12px 12px;line-height:0;border-radius:3px">{{ sp.preview }}</div>\n                  <div style="{{ sp.nameStyle }}">{{ sp.name }}</div>\n                  <sc-if value="{{ sp.isPlayer }}" hint-placeholder-val="{{ false }}">\n                    <div style="font-size:7px;letter-spacing:1px;color:#ff75bd">\u25c6 PLAYER</div>\n                  </sc-if>\n                </div>\n              </sc-for>\n            </div>\n\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">TILES</div>\n            <div style="display:grid;grid-template-columns:repeat(6,1fr);gap:8px;margin-bottom:24px">\n              <sc-for list="{{ assetTiles }}" as="tl" hint-placeholder-count="6">\n                <div onclick="{{ tl.onClick }}" style="cursor:pointer" style-hover="opacity:0.85">\n                  <div style="{{ tl.swatchStyle }}"></div>\n                  <div style="{{ tl.nameStyle }}">{{ tl.name }}</div>\n                </div>\n              </sc-for>\n            </div>\n\n            <sc-if value="{{ assetHasDecor }}" hint-placeholder-val="{{ false }}">\n              <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">DECOR</div>\n              <div style="display:grid;grid-template-columns:repeat(8,1fr);gap:8px;margin-bottom:24px">\n                <sc-for list="{{ assetDecor }}" as="dc" hint-placeholder-count="4">\n                  <div onclick="{{ dc.onClick }}" style="cursor:pointer" style-hover="opacity:0.85">\n                    <div style="{{ dc.swatchStyle }}"></div>\n                    <div style="{{ dc.nameStyle }}">{{ dc.name }}</div>\n                  </div>\n                </sc-for>\n              </div>\n            </sc-if>\n\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">ROOMS</div>\n            <div style="display:flex;flex-direction:column;gap:7px;margin-bottom:24px">\n              <sc-for list="{{ assetRooms }}" as="rm" hint-placeholder-count="2">\n                <div onclick="{{ rm.onClick }}" style="{{ rm.rowStyle }}" style-hover="border-color:#5b2a7d">\n                  <div style="{{ rm.thumbStyle }}"></div>\n                  <div style="min-width:0">\n                    <div style="{{ rm.nameStyle }}">{{ rm.name }}</div>\n                    <div style="font-size:8px;color:#5b6079;margin-top:3px">{{ rm.meta }}</div>\n                  </div>\n                </div>\n              </sc-for>\n            </div>\n\n            <div style="display:flex;gap:22px;flex-wrap:wrap">\n              <div style="flex:1;min-width:220px">\n                <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">CAST</div>\n                <div style="display:flex;flex-direction:column;gap:6px">\n                  <sc-for list="{{ assetCast }}" as="ca" hint-placeholder-count="3">\n                    <div onclick="{{ ca.onClick }}" style="{{ ca.rowStyle }}" style-hover="border-color:#5b2a7d">\n                      <span style="{{ ca.dotStyle }}"></span>\n                      <span style="font-size:11px;color:#e7e2f5">{{ ca.name }}</span>\n                      <span style="{{ ca.kindStyle }}">{{ ca.kind }}</span>\n                    </div>\n                  </sc-for>\n                </div>\n              </div>\n              <div style="flex:1;min-width:220px">\n                <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">DIALOGUE</div>\n                <div style="display:flex;flex-direction:column;gap:6px">\n                  <sc-for list="{{ assetDialogues }}" as="dg" hint-placeholder-count="3">\n                    <div onclick="{{ dg.onClick }}" style="{{ dg.rowStyle }}" style-hover="border-color:#2f4d7a">\n                      <span style="{{ dg.dotStyle }}"></span>\n                      <span style="font-size:11px;color:#e7e2f5">{{ dg.speaker }}</span>\n                      <span style="{{ dg.metaStyle }}">{{ dg.meta }}</span>\n                    </div>\n                  </sc-for>\n                </div>\n              </div>\n            </div>\n\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin:24px 0 10px">MUSIC \xb7 {{ assetBpm }}</div>\n            <div style="display:flex;flex-direction:column;gap:6px;margin-bottom:14px">\n              <sc-for list="{{ assetAudioTracks }}" as="tr" hint-placeholder-count="4">\n                <div onclick="{{ tr.onClick }}" style="{{ tr.rowStyle }}" style-hover="border-color:#5b2a7d">\n                  <span style="{{ tr.dotStyle }}"></span>\n                  <span style="font-size:11px;color:#e7e2f5">{{ tr.label }}</span>\n                  <span style="{{ tr.countStyle }}">{{ tr.count }}</span>\n                </div>\n              </sc-for>\n            </div>\n            <div style="font-size:11px;letter-spacing:1px;color:#8f93af;margin-bottom:10px">SOUND FX \xb7 TAP TO HEAR</div>\n            <div style="display:flex;flex-wrap:wrap;gap:8px">\n              <sc-for list="{{ assetSfx }}" as="fx" hint-placeholder-count="9">\n                <button onclick="{{ fx.onClick }}" style="{{ fx.style }}" style-hover="border-color:#f8d66d">\u266a {{ fx.label }}</button>\n              </sc-for>\n            </div>\n          </div>\n        </sc-if>', NEW_BLK),
    ("showAssets: mode === 'assets',",
     "showAssets: mode === 'assets', assetsPageEl: mode === 'assets' ? this.bsMenuSafe('assets', () => this.bsAssetsPage()) : null, assetsInspEl: mode === 'assets' ? this.bsMenuSafe('assets inspector', () => this.bsAssetsInsp()) : null,"),
    ('<sc-if value="{{ showMenuTool }}" hint-placeholder-val="{{ false }}">\n          <div>{{ bsMenuInspector }}</div>\n        </sc-if>',
     '<sc-if value="{{ showMenuTool }}" hint-placeholder-val="{{ false }}">\n          <div>{{ bsMenuInspector }}</div>\n        </sc-if>\n        <sc-if value="{{ showAssets }}" hint-placeholder-val="{{ false }}">\n          <div>{{ assetsInspEl }}</div>\n        </sc-if>'),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 208 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.99'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.99'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 207 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 208 bundle")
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
