"""Patch the spiralside.com BloomStudio bundle from build 158 to build 159: Tool 01 Project gets a real
home screen in the viewport (it showed a placeholder card).

  * GAME IDENTITY - name, subtitle, author, company, version, genre, platforms, description, edited
    in place, with a live game-card preview. COVER image (up to 630 x 500) and ICON (128 x 128)
    uploads, saved with the project (for the standalone player and itch.io later).
  * HOW THE GAME STARTS - everything that was spread over five tools: start room (+ whether it
    has a Spawn flag), difficulty, starting hearts, starting weapon, starting gear (Armor tiers),
    abilities, ammo and missiles, the sidekick, and every variable's start value.
  * RELEASE CHECKLIST - a ready-to-ship meter from the GAME REPORT: ending, every room reachable,
    no broken links, enough keys, no starter text, description, cover, dev-only menu buttons
    hidden, a recent BACKUP, size under 3.5 MB. Each open item has a button to the right tool.
  * SAVES & BACKUPS - project size against the browser's ~5 MB, when you last made a BACKUP
    (with a nudge after a day), BACKUP NOW, and the FILE slots that hold this project.
  * BACKUP / EXPORT now remembers when it ran.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build159_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.50", "2.10.51"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "158", "159"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# The Project home (inserted before bsGameReport).
HOME = r"""  // ---- Project home on the Project viewport (build 159) ----
  bsProjSet(key, v) {
    // One project-info field (name, genre, cover ...), saved shortly after typing stops.
    this.setState(s => ({ project: Object.assign({}, s.project, { [key]: v }) }));
    clearTimeout(this._projSaveT); this._projSaveT = setTimeout(() => this.saveState(), 500);
  }
  bsStartSet(patch) {
    // Starting-setup values that live at the top level of the project (playerHp, weaponId ...).
    this.setState(patch);
    clearTimeout(this._projSaveT); this._projSaveT = setTimeout(() => this.saveState(), 400);
  }
  bsLastBackup() { try { return Number(localStorage.getItem(Component.KEY + ':lastBackup')) || 0; } catch (e) { return 0; } }
  bsAgo(t) {
    if (!t) return 'never';
    const m = Math.round((Date.now() - t) / 60000);
    return m < 1 ? 'just now' : m < 60 ? m + ' min ago' : m < 1440 ? Math.round(m / 60) + ' h ago' : Math.round(m / 1440) + ' days ago';
  }
  bsPickProjImage(key, maxW, maxH, type) {
    // COVER / ICON upload: shrink to fit, keep it small (JPEG for the cover, PNG for the icon).
    const inp = document.createElement('input');
    inp.type = 'file'; inp.accept = 'image/*';
    inp.onchange = () => {
      const f = inp.files && inp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => {
        const img = new Image();
        img.onload = () => {
          const sc = Math.min(1, maxW / img.width, maxH / img.height);
          const cv = document.createElement('canvas');
          cv.width = Math.max(1, Math.round(img.width * sc)); cv.height = Math.max(1, Math.round(img.height * sc));
          const g = cv.getContext('2d'); g.imageSmoothingEnabled = sc < 1; g.drawImage(img, 0, 0, cv.width, cv.height);
          const url = type === 'png' ? cv.toDataURL('image/png') : cv.toDataURL('image/jpeg', 0.86);
          this.bsProjSet(key, url);
          this.bsSizeNote((key === 'cover' ? 'Cover' : 'Icon') + ' image set (' + cv.width + '\u00d7' + cv.height + ', ' + Math.round(url.length / 1024) + ' KB)');
        };
        img.onerror = () => this.log('Could not read that image file.', '#ff6f91');
        img.src = rd.result;
      };
      rd.readAsDataURL(f);
    };
    inp.click();
  }
  bsReleaseItems(R) {
    // The release checklist, read off the GAME REPORT: [done, label, fix-button label, tool].
    const has = re => R.checks.some(c => re.test(c[1]));
    const p = this.state.project || {}, mdItems = (this.bsMenuDesign().items || []);
    return [
      [!has(/no ending yet/), 'There\u2019s a way to win (a rule that is ON wins the game)', 'LOGIC', 'Logic'],
      [!has(/can\u2019t be reached/), 'Every room can be reached by doors', 'MAP', 'Map'],
      [!R.checks.some(c => c[0] === 'bad'), 'No broken links (sprites, dialogues, doors, NPCs, cards)', 'REPORT', 'Export'],
      [!has(/^Keys:/), 'Enough keys for every locked door and chest', 'MAP', 'Map'],
      [!has(/starter text|still just says|survival template/), 'No template / starter text left in', 'REPORT', 'Export'],
      [!!String(p.description || '').trim(), 'The game has a description', 'ABOVE', null],
      [!!p.cover, 'The game has a cover image', 'ABOVE', null],
      [!mdItems.some(it => it && it.on !== false && (it.action === 'hud-edit' || it.action === 'quit')), 'EDIT HUD / BACK TO EDITOR are hidden from players', 'MENU', 'Menu'],
      [Date.now() - this.bsLastBackup() < 86400000, 'A BACKUP .bloom.json in the last day', 'BACKUP', 'backup'],
      [R.mb <= 3.5, 'Project under 3.5 MB (browser keeps ~5 MB)', 'REPORT', 'Export']
    ];
  }
  bsProjectHome() {
    // Tool 01 Project's viewport: identity + preview, starting setup, release checklist, saves.
    const h = React.createElement, s = this.state, p = s.project || {}, set = s.settings || {}, R = this.bsGameReport();
    const mono = "'JetBrains Mono','DM Mono',monospace";
    const stop = e => e.stopPropagation();
    const card = (title, col, kids, span) => h('div', { key: title, style: { gridColumn: span ? 'span ' + span : 'auto', padding: '12px 14px', border: '1px solid #2b3150', borderRadius: '6px', background: '#121628', minWidth: 0 } },
      h('div', { style: { fontFamily: "'Silkscreen',monospace", fontSize: '11px', letterSpacing: '1px', color: col, marginBottom: '10px' } }, title), kids);
    const inSt = { width: '100%', boxSizing: 'border-box', padding: '6px 8px', border: '1px solid #2b3150', borderRadius: '4px', background: '#0d1020', color: '#f7f3ff', fontSize: '12px', fontFamily: mono };
    const lab = t => h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: '#7a7f9c', margin: '8px 0 3px' } }, t);
    const field = (key, label, ph) => h('div', { key: key }, lab(label), h('input', { value: p[key] || '', placeholder: ph || '', onKeyDown: stop, onChange: e => this.bsProjSet(key, e.target.value), style: inSt }));
    const btn = (label, fn, col, extra) => h('button', { key: label, onClick: fn, style: Object.assign({ padding: '6px 10px', border: '1px solid ' + (col || '#2b3150'), borderRadius: '4px', background: col ? 'rgba(255,255,255,0.04)' : '#20243b', color: col || '#b6b0ca', fontSize: '10px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' }, extra || {}) }, label);
    const chip = (label, on, fn, col, tip) => h('button', { key: label, title: tip || '', onClick: fn, style: { padding: '5px 9px', border: '1px solid ' + (on ? (col || '#59e391') : '#2b3150'), borderRadius: '14px', background: on ? 'rgba(89,227,145,0.12)' : '#181c30', color: on ? '#f7f3ff' : '#8f93af', fontSize: '10px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    // ---- identity + preview ----
    const preview = h('div', { style: { borderRadius: '6px', overflow: 'hidden', border: '1px solid #3a3f5c', background: '#0b0e1a', boxShadow: '0 6px 22px rgba(0,0,0,0.4)' } },
      h('div', { style: { position: 'relative', aspectRatio: '630 / 500', background: p.cover ? '#000 center/cover url(' + p.cover + ')' : 'linear-gradient(135deg,#2a1450,#0b0e1a 60%,#123a4a)', display: 'flex', alignItems: 'flex-end' } },
        p.cover ? null : h('div', { style: { position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#5b6079', fontSize: '11px', letterSpacing: '2px' } }, 'NO COVER YET'),
        h('div', { style: { position: 'relative', width: '100%', padding: '12px', background: 'linear-gradient(transparent, rgba(0,0,0,0.85))', display: 'flex', alignItems: 'center', gap: '10px' } },
          p.icon ? h('img', { src: p.icon, alt: '', style: { width: '40px', height: '40px', borderRadius: '8px', imageRendering: 'pixelated', border: '1px solid rgba(255,255,255,0.3)' } }) : null,
          h('div', { style: { minWidth: 0 } },
            h('div', { style: { fontFamily: "'Silkscreen',monospace", fontSize: '18px', color: '#fff', textShadow: '0 2px 6px #000', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' } }, p.game_name || 'Untitled'),
            p.subtitle ? h('div', { style: { fontSize: '11px', color: '#e7e2f5' } }, p.subtitle) : null))),
      h('div', { style: { padding: '10px 12px' } },
        h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '5px', marginBottom: '7px' } }, [p.genre, 'v' + (p.version || '0.0.1'), p.platforms].filter(Boolean).map((t, i) => h('span', { key: i, style: { fontSize: '9px', padding: '2px 7px', borderRadius: '10px', border: '1px solid #3a3f5c', color: '#cfd3ea' } }, t))),
        h('div', { style: { fontSize: '12px', color: '#c7cbe0', lineHeight: 1.5 } }, p.description || 'No description yet.'),
        h('div', { style: { fontSize: '10px', color: '#7a7f9c', marginTop: '6px' } }, 'by ' + (p.author || 'you') + (p.company ? ' \u00b7 ' + p.company : ''))));
    const identity = card('GAME IDENTITY', '#d85cff', h('div', { style: { display: 'grid', gridTemplateColumns: 'minmax(0,1fr) minmax(0,1fr)', gap: '14px' } },
      h('div', { key: 'f' }, field('game_name', 'GAME NAME'), field('subtitle', 'SUBTITLE / TAGLINE'),
        h('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' } }, field('author', 'AUTHOR'), field('company', 'COMPANY')),
        h('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' } }, field('genre', 'GENRE', 'Action-adventure'), field('version', 'VERSION', '0.0.1')),
        field('platforms', 'PLATFORMS', 'Web \u00b7 Windows \u00b7 Mac \u00b7 Linux'),
        lab('DESCRIPTION'), h('textarea', { value: p.description || '', rows: 3, onKeyDown: stop, onChange: e => this.bsProjSet('description', e.target.value), style: Object.assign({}, inSt, { resize: 'vertical', lineHeight: 1.45 }) }),
        h('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '10px' } },
          btn(p.cover ? 'CHANGE COVER' : '\u2b06 COVER IMAGE', () => this.bsPickProjImage('cover', 630, 500, 'jpg'), '#78a9ff'),
          p.cover ? btn('\u2715', () => this.bsProjSet('cover', null), '#ff6f91') : null,
          btn(p.icon ? 'CHANGE ICON' : '\u2b06 ICON', () => this.bsPickProjImage('icon', 128, 128, 'png'), '#78a9ff'),
          p.icon ? btn('\u2715 ', () => this.bsProjSet('icon', null), '#ff6f91') : null)),
      h('div', { key: 'p' }, lab('PREVIEW \u00b7 STORE CARD'), preview)), 2);
    // ---- how the game starts ----
    const rooms = s.rooms || [], sr = set.startRoom, srIdx = typeof sr === 'number' && rooms[sr] ? sr : null;
    const srRoom = srIdx != null ? rooms[srIdx] : rooms[s.roomIndex];
    const srEnts = (srIdx != null && srIdx !== s.roomIndex) ? ((srRoom || {}).entities || []) : (s.entities || []);
    const hasSpawn = srEnts.some(e => e && e.type === 'spawn');
    const sel = (val, opts, fn) => h('select', { value: String(val), onKeyDown: stop, onChange: e => fn(e.target.value), style: inSt }, opts.map(o => h('option', { key: o[0], value: String(o[0]) }, o[1])));
    const num = (val, min, max, fn) => h('input', { type: 'number', min: min, max: max, value: val, onKeyDown: stop, onChange: e => fn(Math.max(min, Math.min(max, Number(e.target.value) || 0))), style: Object.assign({}, inSt, { width: '80px' }) });
    const gear = s.gear || {}, ab = s.abilities || {};
    const gearChips = this.GEAR.map(g => g.tiered
      ? chip(this.gearName(g.id) + ' ' + ['\u2014', 'I', 'II', 'III'][gear[g.id] || 0], !!gear[g.id], () => this.cycleTunic(), g.color, 'Click for the next tier')
      : chip(this.gearName(g.id), !!gear[g.id], () => this.toggleGear(g.id), g.color, g.desc));
    const abChips = this.REWARD_POWERS.concat([['missiles', 'Missiles']]).map(a => chip(a[1], !!ab[a[0]], () => this.bsStartSet({ abilities: Object.assign({}, ab, { [a[0]]: !ab[a[0]] }) }), '#d85cff'));
    const varNames = Object.keys(s.vars || {});
    const start = card('HOW THE GAME STARTS', '#59e391', [
      lab('START ROOM'), sel(srIdx != null ? srIdx : 'current', [['current', 'The room open in the editor']].concat(rooms.map((r, i) => [i, (i + 1) + ' \u00b7 ' + r.name])), v => this.setSetting('startRoom', v === 'current' ? 'current' : Number(v))),
      h('div', { key: 'sp', style: { fontSize: '10px', color: hasSpawn ? '#59e391' : '#ff9d5c', marginTop: '4px' } }, hasSpawn ? '\u2714 has a Spawn flag \u2014 the hero starts there' : '\u26a0 no Spawn flag in ' + ((srRoom || {}).name || 'that room') + ' \u2014 the hero starts in the middle (place one: Map \u203a ENTITIES \u203a Spawn)'),
      lab('DIFFICULTY'), h('div', { key: 'df', style: { display: 'flex', gap: '5px' } }, ['chill', 'normal', 'brutal'].map(dd => chip(dd.toUpperCase(), set.difficulty === dd, () => this.applyDifficulty(dd), '#f8d66d'))),
      h('div', { key: 'hw', style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' } },
        h('div', null, lab('STARTING HEARTS'), num(s.playerHp || 3, 1, 20, v => this.bsStartSet({ playerHp: v }))),
        h('div', null, lab('STARTING WEAPON'), sel(s.weaponId || 'sword', Object.keys(this.WEAPONS).map(k => [k, this.WEAPONS[k].name || k]), v => this.bsStartSet({ weaponId: v })))),
      lab('STARTING GEAR'), h('div', { key: 'gr', style: { display: 'flex', flexWrap: 'wrap', gap: '5px' } }, gearChips),
      lab('ABILITIES FROM THE START'), h('div', { key: 'ab', style: { display: 'flex', flexWrap: 'wrap', gap: '5px' } }, abChips),
      h('div', { key: 'am', style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px' } },
        h('div', null, lab('STARTING AMMO'), num(s.startAmmo || 0, 0, 999, v => this.bsStartSet({ startAmmo: v }))),
        h('div', null, lab('STARTING MISSILES'), num(s.startMissiles || 0, 0, 999, v => this.bsStartSet({ startMissiles: v })))),
      lab('SIDEKICK'), h('div', { key: 'sk' }, chip(set.sidekick ? 'ON \u2014 ' + (s.petName || this.bsPetType()) + ' joins from the start' : 'OFF', !!set.sidekick, () => this.toggleSetting('sidekick'), '#a9713f')),
      varNames.length ? lab('VARIABLES START AT') : null,
      varNames.length ? h('div', { key: 'vr', style: { display: 'flex', flexWrap: 'wrap', gap: '8px' } }, varNames.map(n => h('label', { key: n, style: { display: 'flex', alignItems: 'center', gap: '5px', fontSize: '11px', color: '#c7cbe0' } }, n,
        h('input', { type: 'number', value: s.vars[n], onKeyDown: stop, onChange: e => this.setVarStart(n, e.target.value), style: Object.assign({}, inSt, { width: '64px' }) })))) : null]);
    // ---- release checklist ----
    const items = this.bsReleaseItems(R), done = items.filter(i => i[0]).length;
    const go = tool => { if (tool === 'backup') this.exportProject(); else if (tool) this.setState({ activeTool: tool }); };
    const release = card('RELEASE CHECKLIST \u00b7 ' + done + ' / ' + items.length, done === items.length ? '#59e391' : '#ff9d5c', [
      h('div', { key: 'bar', style: { height: '8px', borderRadius: '4px', background: '#23283f', marginBottom: '10px', overflow: 'hidden' } }, h('div', { style: { width: (done / items.length * 100) + '%', height: '100%', background: done === items.length ? '#59e391' : '#f8d66d' } })),
      ...items.map((it, i) => h('div', { key: 'it' + i, style: { display: 'flex', alignItems: 'center', gap: '8px', padding: '5px 0', borderBottom: '1px solid #1b2036', fontSize: '12px' } },
        h('span', { style: { flex: '0 0 16px', color: it[0] ? '#59e391' : '#ff6f91' } }, it[0] ? '\u2714' : '\u2715'),
        h('span', { style: { flex: 1, color: it[0] ? '#8f93af' : '#e7e2f5' } }, it[1]),
        !it[0] && it[3] ? btn(it[2] + ' \u203a', () => go(it[3]), '#78a9ff', { padding: '3px 7px', fontSize: '9px' }) : null)),
      h('div', { key: 'n', style: { fontSize: '10px', color: '#7a7f9c', marginTop: '8px' } }, R.checks.filter(c => c[0] !== 'ok').length + ' report notes in total \u2014 full list: Tool 12 Export')]);
    // ---- saves & backups ----
    const lb = this.bsLastBackup(), stale = Date.now() - lb > 86400000;
    const slots = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(n => [n, this.readProjSlot(n)]).filter(x => x[1]);
    const pct = Math.min(100, R.mb / 5 * 100);
    const saves = card('SAVES & BACKUPS', '#f8d66d', [
      h('div', { key: 'mb', style: { fontSize: '22px', color: '#f7f3ff', fontFamily: mono } }, R.mb.toFixed(2) + ' MB', h('span', { style: { fontSize: '10px', color: '#8f93af', marginLeft: '8px' } }, 'of ~5 MB')),
      h('div', { key: 'bar', style: { height: '8px', borderRadius: '4px', background: '#23283f', margin: '6px 0 12px', overflow: 'hidden' } }, h('div', { style: { width: pct + '%', height: '100%', background: R.mb > 3.5 ? '#ff9d5c' : '#59e391' } })),
      h('div', { key: 'lb', style: { fontSize: '12px', color: stale ? '#ff9d5c' : '#c7cbe0', marginBottom: '8px' } }, 'Last BACKUP: ' + this.bsAgo(lb) + (stale ? ' \u2014 the .bloom.json is the only save that survives a browser reset' : '')),
      btn('\u2b07 BACKUP NOW \u00b7 .bloom.json', () => this.exportProject(), '#f8d66d', { width: '100%', padding: '8px' }),
      h('div', { key: 'nt', style: { fontSize: '9px', color: '#5b6079', margin: '4px 0 10px' } }, 'A backup also bumps the patch version (v' + (p.version || '0.0.1') + ' \u2192 v' + this.nextPatch(p.version) + ').'),
      lab('FILE SLOTS IN THIS BROWSER \u00b7 ' + slots.length + ' / 10'),
      slots.length ? h('div', { key: 'sl' }, slots.map(([n, d]) => h('div', { key: n, style: { display: 'flex', justifyContent: 'space-between', gap: '8px', fontSize: '11px', padding: '3px 0', color: '#c7cbe0' } },
        h('span', null, n + ' \u00b7 ' + (d.slotName || 'Project')), h('span', { style: { color: '#7a7f9c' } }, (d.slotVer ? 'v' + d.slotVer + ' \u00b7 ' : '') + this.bsAgo(d.savedAt))))) : h('div', { key: 'ns', style: { fontSize: '11px', color: '#5b6079' } }, 'None yet \u2014 the FILES list in the PROJECT panel saves to slots.')]);
    return h('div', { 'data-nosec': '1', style: { width: '100%', height: '100%', overflow: 'auto', padding: '18px 20px', boxSizing: 'border-box', fontFamily: mono } },
      h('div', { style: { display: 'flex', alignItems: 'baseline', gap: '12px', marginBottom: '14px', flexWrap: 'wrap' } },
        h('div', { style: { fontFamily: "'Silkscreen',monospace", fontSize: '14px', color: '#d85cff' } }, 'PROJECT'),
        h('div', { style: { fontSize: '13px', color: '#f7f3ff' } }, (p.game_name || 'Untitled') + ' \u00b7 v' + (p.version || '0.0.1')),
        h('div', { style: { fontSize: '11px', color: '#7a7f9c' } }, R.rooms.length + ' rooms \u00b7 engine ' + Component.ENGINE)),
      h('div', { style: { display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '12px', alignItems: 'start' } }, identity, start, release, saves));
  }
  bsGameReport() {"""

# Self-test check (window.bloomHudTest()).
SELF_TEST = r"""      // Build 159: Project home renders; release checklist reads the report; backup time is remembered.
      {
        let el = null; try { el = this.bsProjectHome(); } catch (e) { el = null; }
        const items = this.bsReleaseItems(this.bsGameReport());
        ok('project home: renders, checklist has 10 items with a status each, backup time readable',
          !!(el && el.props) && items.length === 10 && items.every(i => typeof i[0] === 'boolean' && i[1]) && typeof this.bsLastBackup() === 'number' && this.bsAgo(0) === 'never' && this.bsAgo(Date.now()) === 'just now',
          items.map(i => i[0]));
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.51', color: '#d85cff', rows: [
          ['Project home', 'Tool 01 Project now shows GAME IDENTITY (edit name, subtitle, author, genre, description in place, with a store-card preview, COVER + ICON uploads), HOW THE GAME STARTS (start room, spawn check, difficulty, hearts, weapon, gear, abilities, ammo, sidekick, variables), a RELEASE CHECKLIST with fix buttons, and SAVES & BACKUPS.'],
          ['Backup reminder', 'BACKUP remembers when it ran; the Project home nudges you after a day.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    ("  bsGameReport() {", HOME),
    # The Project viewport shows the home instead of the placeholder visor.
    ("showPropsVp: mode === 'props' && t !== 'Settings' && t !== 'Music' && t !== 'Export' && !(t === 'Run' && s.title),",
     "showPropsVp: mode === 'props' && t !== 'Settings' && t !== 'Music' && t !== 'Export' && t !== 'Project' && !(t === 'Run' && s.title), showProjectHome: mode === 'props' && t === 'Project', projectHomeEl: (mode === 'props' && t === 'Project') ? this.bsMenuSafe('project home', () => this.bsProjectHome()) : null,"),
    ('        <sc-if value="{{ showExportReport }}" hint-placeholder-val="{{ false }}">',
     '        <sc-if value="{{ showProjectHome }}" hint-placeholder-val="{{ false }}">\n'
     '          <div style="width:calc(100% + 52px);height:calc(100% + 52px);margin:-26px;display:flex;flex-direction:column;background:#0b0e1a;border-top:1px solid #5b2a7d">{{ projectHomeEl }}</div>\n'
     '        </sc-if>\n'
     '        <sc-if value="{{ showExportReport }}" hint-placeholder-val="{{ false }}">'),
    # BACKUP / EXPORT remembers when it ran.
    ("    this.log('Exported ' + a.download + ' \\u00b7 v' + nv, '#59e391');",
     "    this.log('Exported ' + a.download + ' \\u00b7 v' + nv, '#59e391');\n    try { localStorage.setItem(Component.KEY + ':lastBackup', String(Date.now())); } catch (e) {}"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 159 changes to the app document."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)

    # --- Self-test check, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.50'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.50'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 158 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 159 bundle")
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
