"""Patch the spiralside.com BloomStudio bundle from build 164 to build 165: WANDS, the WAND BUILDER and MANA.

  Tool 03 Actor > Player > WAND BUILDER (under WEAPON):
  * Make as many wands as you like. Start from a template: FIRE, EARTH, WATER, AIR, AETHER.
  * Each wand: name, ELEMENT, SHAPE (BOLT / SPREAD / BURST ring / HOMING), EFFECT (NONE / BURN damage
    over time / SLOW / PUSH), PIERCE, damage, mana cost, cooldown, speed, range, size, shot count
    (spread / burst), underwater %, two colours, WAND ART and SPELL ART (your sprites, optional).
  * MANA for the hero: max mana + regen per second. Casting costs mana; empty = can't cast.
    A mana bar shows in play while a wand is out.
  * Wands are real weapons: they show in the weapon picker, can be the starting weapon, placed as
    pickups, given / equipped by Logic, and listed in boss weapon damage.
  * Enemies: WAND setting in the enemy inspector (under WATER). An enemy with a wand casts it at the
    hero when in range and in sight (slower than the hero casts).
  * Saved in the project: wands, manaMax, manaRegen.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build165_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.56", "2.10.57"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "164", "165"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# Everything wand-related. Inserted in front of _bsShotWater.
CODE = r"""  // ---- Wands, Wand Builder and mana (build 165) ----
  WAND_TPL = {
    fire:   { name: 'Fire Wand',   element: 'fire',   shape: 'bolt',   effect: 'burn', dmg: 2, mana: 8,  cd: 380, speed: 430, range: 360, size: 12, count: 1, pierce: false, uw: 0,   c1: '#ffb347', c2: '#ff3c1f' },
    earth:  { name: 'Earth Wand',  element: 'earth',  shape: 'bolt',   effect: 'push', dmg: 4, mana: 14, cd: 750, speed: 260, range: 260, size: 20, count: 1, pierce: true,  uw: 40,  c1: '#d8b26a', c2: '#6b4a2a' },
    water:  { name: 'Water Wand',  element: 'water',  shape: 'spread', effect: 'slow', dmg: 1, mana: 10, cd: 450, speed: 380, range: 300, size: 9,  count: 3, pierce: false, uw: 100, c1: '#8fe9ff', c2: '#2f6fd6' },
    air:    { name: 'Air Wand',    element: 'air',    shape: 'bolt',   effect: 'push', dmg: 1, mana: 5,  cd: 220, speed: 720, range: 420, size: 10, count: 1, pierce: true,  uw: 30,  c1: '#f7f3ff', c2: '#9fb4d8' },
    aether: { name: 'Aether Wand', element: 'aether', shape: 'homing', effect: 'none', dmg: 3, mana: 12, cd: 520, speed: 340, range: 520, size: 12, count: 1, pierce: false, uw: 60,  c1: '#f0c8ff', c2: '#9b5cff' }
  };
  WAND_ELEMENTS = [['fire', 'FIRE'], ['earth', 'EARTH'], ['water', 'WATER'], ['air', 'AIR'], ['aether', 'AETHER']];
  WAND_SHAPES = [['bolt', 'BOLT', 'One shot along your aim.'], ['spread', 'SPREAD', 'A fan of shots (COUNT).'], ['burst', 'BURST', 'A ring of shots all around you (COUNT).'], ['homing', 'HOMING', 'Curves toward the nearest foe.']];
  WAND_EFFECTS = [['none', 'NONE', 'Just damage.'], ['burn', 'BURN', 'Sets the foe burning: extra damage every 0.8s for a few seconds.'], ['slow', 'SLOW', 'Slows the foe for 2 seconds.'], ['push', 'PUSH', 'Knocks the foe back.']];
  bsWandList() { return Array.isArray(this.state.wands) ? this.state.wands : []; }
  bsWandById(id) { return this.bsWandList().find(w => w && w.id === id) || null; }
  bsWandWeapon(wd) {
    // The WEAPONS entry for a wand, so pickers, pickups, Logic and the HUD treat it like any weapon.
    return { name: wd.name || 'Wand', range: 999, cd: wd.cd || 400, dmg: wd.dmg || 1, ranged: true, wand: true, wandId: wd.id,
      speed: wd.speed || 400, color: wd.c1 || '#d85cff', accent: wd.c2 || '#9b5cff', tag: 'wand',
      desc: (wd.element || 'magic').toUpperCase() + ' wand \u00b7 ' + (wd.shape || 'bolt') + (wd.effect && wd.effect !== 'none' ? ' \u00b7 ' + wd.effect : '') + ' \u00b7 ' + (wd.mana || 0) + ' mana a cast.' };
  }
  bsSyncWands() {
    // Keep WEAPONS / WEAPON_ORDER in step with the project's wands (cheap: skips when unchanged).
    const list = this.bsWandList(), key = JSON.stringify(list);
    if (this._wandKey === key) return;
    this._wandKey = key;
    if (!this._baseWeapOrder) this._baseWeapOrder = this.WEAPON_ORDER.slice();
    Object.keys(this.WEAPONS).forEach(k => { if (this.WEAPONS[k] && this.WEAPONS[k].wand) delete this.WEAPONS[k]; });
    list.forEach(wd => { if (wd && wd.id) this.WEAPONS[wd.id] = this.bsWandWeapon(wd); });
    this.WEAPON_ORDER = this._baseWeapOrder.concat(list.filter(wd => wd && wd.id).map(wd => wd.id));
  }
  bsWandGlyph(size, w) {
    // Default wand icon: a wooden stick with a glowing orb in the wand's colours.
    const h = React.createElement, k = size / 32;
    return h('div', { style: { width: size + 'px', height: size + 'px', position: 'relative' } },
      h('div', { style: { position: 'absolute', left: (14 * k) + 'px', top: (9 * k) + 'px', width: (4 * k) + 'px', height: (21 * k) + 'px', background: 'linear-gradient(#c9a26b,#6b4a2a)', borderRadius: (2 * k) + 'px', transform: 'rotate(32deg)', transformOrigin: '50% 100%' } }),
      h('div', { style: { position: 'absolute', left: (17 * k) + 'px', top: (3 * k) + 'px', width: (10 * k) + 'px', height: (10 * k) + 'px', borderRadius: '50%', background: 'radial-gradient(circle at 35% 35%,#fff,' + w.color + ' 50%,' + w.accent + ')', boxShadow: '0 0 ' + (6 * k) + 'px ' + w.color } }));
  }
  _bsSpellNode(wd, sz, foe) {
    // One spell shot. Centred on its hit point with margins (player shots hit at x+10,y+3; foe shots at x+6,y+6).
    const node = document.createElement('div');
    const mx = (foe ? 6 : 10) - sz / 2, my = (foe ? 6 : 3) - sz / 2;
    const base = 'position:absolute;left:0;top:0;margin-left:' + mx + 'px;margin-top:' + my + 'px;width:' + sz + 'px;height:' + sz + 'px;pointer-events:none;z-index:5;will-change:transform';
    const u = this.weaponSkinURL(wd.id, 'shot');
    node.style.cssText = u ? (base + ';background-image:url(' + u + ');background-size:100% 100%;image-rendering:pixelated')
      : (base + ';border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff,' + (wd.c1 || '#d85cff') + ' 45%,' + (wd.c2 || '#9b5cff') + ');box-shadow:0 0 ' + Math.round(sz * 0.8) + 'px ' + (wd.c1 || '#d85cff'));
    this.fxEl.appendChild(node);
    return node;
  }
  _bsSpellAngles(wd, base) {
    // The angles one cast fires along, by SHAPE.
    const n = Math.max(1, Math.min(16, Number(wd.count) || 1));
    if (wd.shape === 'burst') { const m = Math.max(3, n); return Array.from({ length: m }, (_, i) => base + i * Math.PI * 2 / m); }
    if (wd.shape === 'spread' && n > 1) { const sp = 0.16 * (n - 1); return Array.from({ length: n }, (_, i) => base - sp / 2 + sp * i / (n - 1)); }
    return [base];
  }
  bsCastWand(t, weap) {
    // Hero casts the held wand: pays mana, then fires by SHAPE.
    const wd = this.bsWandById(weap.wandId);
    if (!wd || !this.fxEl) return;
    const cost = Math.max(0, Number(wd.mana) || 0);
    if (this.mana == null) this.mana = this.bsManaMax();
    if (this.mana < cost) { this._attackCd = t + 220; if (t > (this._noManaLog || 0)) { this._noManaLog = t + 900; this.log('Not enough mana \u2726', '#78a9ff'); } return; }
    this.mana -= cost;
    let ax = this._lastDx || 0, ay = this._lastDy || 0;
    if (!ax && !ay) { ax = this.player.facing || 1; ay = 0; }
    const base = Math.atan2(ay, ax), spd = Math.max(60, Number(wd.speed) || 400), sz = Math.max(4, Math.min(48, Number(wd.size) || 12));
    const life = Math.max(40, Number(wd.range) || 300) / spd;
    const cx = this.player.px + 16 + Math.cos(base) * 10, cy = this.player.py + 16 + Math.sin(base) * 10;
    this._bsSpellAngles(wd, base).forEach(ang => {
      const node = this._bsSpellNode(wd, sz, false);
      const x = cx - 10, y = cy - 3;
      node.style.transform = 'translate(' + x + 'px,' + y + 'px)';
      (this.arrows = this.arrows || []).push({ node: node, x: x, y: y, dx: Math.cos(ang) * spd, dy: Math.sin(ang) * spd, dmg: Math.max(1, Number(wd.dmg) || 1),
        weaponId: wd.id, ang: ang, life: life, pierce: !!wd.pierce, hitSet: null, eff: wd.effect || 'none', homing: wd.shape === 'homing', _tn: 1, uw: wd.uw == null ? 60 : Number(wd.uw) });
    });
    this.weaponFx(cx, cy, wd.id, 'swing', 28);
    this.playWeaponSfx(wd.id, 'swing', 'attack');
    this.playWeaponSfx(wd.id, 'shot', null);
  }
  bsEnemyCast(en, t) {
    // An enemy with a WAND casts it at the hero when in range and in sight.
    const wd = this.bsWandById(en.wandId);
    if (!wd || !this.fxEl || en.dead || en.hidden || t < (en.stun || 0) || t < (en.wcd || 0)) return;
    const cx = en.px + 16, cy = en.py + 16, tx = this.player.px + 16, ty = this.player.py + 16;
    const d = Math.hypot(tx - cx, ty - cy), range = Math.max(40, Number(wd.range) || 300);
    if (d > range || !this.hasLOS(cx, cy, tx, ty)) return;
    en.wcd = t + Math.max(450, (Number(wd.cd) || 400) * 2.2);
    en.atkUntil = t + 260;
    this.playEnemySfx(en, 'atk', null);
    const spd = Math.max(60, Math.min(900, Number(wd.speed) || 400) * 0.8), sz = Math.max(4, Math.min(48, Number(wd.size) || 12));
    this._bsSpellAngles(wd, Math.atan2(ty - cy, tx - cx)).forEach(ang => {
      const node = this._bsSpellNode(wd, sz, true);
      const x = cx - 6, y = cy - 6;
      node.style.transform = 'translate(' + x + 'px,' + y + 'px)';
      (this.foeShots = this.foeShots || []).push({ node: node, x: x, y: y, dx: Math.cos(ang) * spd, dy: Math.sin(ang) * spd, dmg: Math.max(1, Number(wd.dmg) || 1), life: range / spd, _tn: 1, uw: wd.uw == null ? 60 : Number(wd.uw) });
    });
    this.sfx('attack');
  }
  _bsHomeStep(ar, dt) {
    // HOMING spells turn toward the nearest live foe within 320px.
    let best = null, bd = 320;
    (this.runEnemies || []).forEach(en => { if (en.dead || en.hidden) return; const dd = Math.hypot(en.px + 16 - (ar.x + 10), en.py + 16 - (ar.y + 3)); if (dd < bd) { bd = dd; best = en; } });
    if (!best) return;
    const sp = Math.hypot(ar.dx, ar.dy) || 1, want = Math.atan2(best.py + 16 - (ar.y + 3), best.px + 16 - (ar.x + 10));
    let cur = Math.atan2(ar.dy, ar.dx);
    const dif = ((want - cur + Math.PI * 3) % (Math.PI * 2)) - Math.PI, turn = 6 * dt;
    cur += Math.max(-turn, Math.min(turn, dif));
    ar.dx = Math.cos(cur) * sp; ar.dy = Math.sin(cur) * sp; ar.ang = cur;
  }
  _bsSpellHit(en, ar, t) {
    // EFFECT on a hit foe.
    if (ar.eff === 'burn') { en.burnUntil = t + 2600; en.burnDmg = Math.max(1, Math.round(ar.dmg / 2)); en.burnWid = ar.weaponId; en.burnNext = t + 800; }
    else if (ar.eff === 'slow') en.slowUntil = t + 2200;
    else if (ar.eff === 'push') this.knockEnemy(en, 46, t);
  }
  _bsSpellFx(en, idx, dt, t) {
    // Runs before each foe moves: SLOW lowers its speed, BURN ticks damage, and a glow shows which.
    if (en.slowUntil) {
      if (t < en.slowUntil) { if (!en._slowed) { en._slowed = 1; en._spd0 = en.spd; en.spd = Math.max(8, (en.spd || 60) * 0.45); } }
      else { if (en._slowed) { en.spd = en._spd0; en._slowed = 0; } en.slowUntil = 0; }
    }
    if (en.burnUntil) {
      if (t < en.burnUntil) { if (t >= (en.burnNext || 0)) { en.burnNext = t + 800; this.damageEnemy(idx, en.burnDmg || 1, t, en.burnWid); } }
      else en.burnUntil = 0;
    }
    const tint = en.burnUntil ? 'b' : en._slowed ? 's' : '';
    if (tint !== (en._fxTint || '')) {
      en._fxTint = tint;
      const el = this.enemyEls && this.enemyEls[idx];
      if (el) el.style.filter = tint === 'b' ? 'drop-shadow(0 0 6px #ff7a3c) drop-shadow(0 0 10px rgba(255,90,40,0.7))' : tint === 's' ? 'drop-shadow(0 0 6px #8fe9ff) saturate(0.6)' : '';
    }
  }
  bsManaMax() { return Math.max(1, Math.min(999, Number(this.state.manaMax) || 50)); }
  _bsManaTick(dt) {
    // Mana refills over time; the bar shows while the hero owns or holds a wand.
    if (!this.state.running) return;
    this.bsSyncWands();
    const mx = this.bsManaMax();
    if (this.mana == null) this.mana = mx;
    const rg = this.state.manaRegen == null ? 6 : Math.max(0, Number(this.state.manaRegen) || 0);
    this.mana = Math.min(mx, this.mana + rg * dt);
    const host = this._playStage;
    if (!host) return;
    const held = !!(this.WEAPONS[this.state.weaponId] || {}).wand;
    const owns = held || (this.runWeapons || []).some(id => (this.WEAPONS[id] || {}).wand);
    if (!this._manaEl || this._manaEl.parentNode !== host) {
      const el = document.createElement('div');
      el.style.cssText = 'position:absolute;left:14px;bottom:14px;width:150px;height:12px;border:2px solid #2b3150;border-radius:7px;background:rgba(8,10,20,0.75);z-index:60;pointer-events:none;overflow:hidden;display:none';
      el.innerHTML = '<div style="height:100%;width:100%;background:linear-gradient(90deg,#4a6cff,#8fe9ff);box-shadow:0 0 8px #78a9ff"></div><div style="position:absolute;left:0;top:0;width:100%;text-align:center;font-size:8px;line-height:8px;color:#f7f3ff;letter-spacing:1px">MANA</div>';
      host.appendChild(el); this._manaEl = el;
    }
    this._manaEl.style.display = owns ? 'block' : 'none';
    if (owns) this._manaEl.firstChild.style.width = Math.round(100 * this.mana / mx) + '%';
  }
  bsWandAdd(tpl) {
    // New wand from a template; selected in the builder.
    const T = this.WAND_TPL[tpl] || this.WAND_TPL.fire;
    const id = 'wand_' + Date.now().toString(36);
    const n = this.bsWandList().filter(w => w.element === T.element).length;
    const wd = Object.assign({ id: id }, JSON.parse(JSON.stringify(T)), { name: T.name + (n ? ' ' + (n + 1) : '') });
    this.setState(s => ({ wands: (Array.isArray(s.wands) ? s.wands : []).concat([wd]), wandSel: id }));
    setTimeout(() => this.saveState(), 0);
    this.log('New ' + wd.name + ' \u2726', wd.c1);
  }
  bsWandSet(key, val) {
    const id = this.state.wandSel;
    this.setState(s => ({ wands: (Array.isArray(s.wands) ? s.wands : []).map(w => w.id === id ? Object.assign({}, w, { [key]: val }) : w) }));
    clearTimeout(this._wandSaveT); this._wandSaveT = setTimeout(() => this.saveState(), 250);
  }
  bsWandDel() {
    const wd = this.bsWandById(this.state.wandSel);
    if (!wd || !window.confirm('Delete "' + wd.name + '"?')) return;
    this.setState(s => ({ wands: (s.wands || []).filter(w => w.id !== wd.id), wandSel: null, weaponId: s.weaponId === wd.id ? 'sword' : s.weaponId,
      enemies: (s.enemies || []).map(e => e.wand === wd.id ? Object.assign({}, e, { wand: null }) : e) }));
    setTimeout(() => this.saveState(), 0);
  }
  bsWandBuilderEl() {
    // Tool 03 Actor > Player: the WAND BUILDER panel.
    const h = React.createElement, s = this.state, list = this.bsWandList();
    const cur = this.bsWandById(s.wandSel) || null;
    const btn = (k, label, on, onClick, col, help) => h('button', { key: k, title: help || '', onClick: onClick, style: { padding: '7px 3px', borderRadius: '4px', border: '1px solid ' + (on ? col : '#2b3150'),
      background: on ? 'rgba(216,92,255,0.12)' : '#181c30', color: on ? col : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, label);
    const grid = (k, n, kids) => h('div', { key: k, style: { display: 'grid', gridTemplateColumns: 'repeat(' + n + ',1fr)', gap: '6px', marginBottom: '9px' } }, kids);
    const lab = (k, txt) => h('div', { key: k, style: { fontSize: '8px', letterSpacing: '1px', color: '#5b6079', margin: '6px 0 5px' } }, txt);
    const row = (k, label, min, max, step, val, fmt, onSet, help) => h('div', { key: k, title: help || '', style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '6px' } },
      h('span', { style: { fontSize: '10px', color: '#8f93af', flex: '0 0 62px' } }, label),
      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: (e) => onSet(Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#d85cff' } }),
      h('span', { style: { fontSize: '10px', color: '#e7b6ff', flex: '0 0 56px', textAlign: 'right' } }, fmt(val)));
    const out = [];
    out.push(h('div', { key: 'hd', style: { fontSize: '12px', letterSpacing: '1px', color: '#d85cff', margin: '18px 0 9px' } }, 'WAND BUILDER \u2726'));
    out.push(row('mmax', 'Max mana', 10, 300, 5, this.bsManaMax(), (v) => String(v), (v) => { this.setState({ manaMax: v }); setTimeout(() => this.saveState(), 0); }, 'The hero\u2019s mana pool. Each cast costs mana.'));
    out.push(row('mreg', 'Mana regen', 0, 50, 1, s.manaRegen == null ? 6 : Number(s.manaRegen), (v) => v + '/s', (v) => { this.setState({ manaRegen: v }); setTimeout(() => this.saveState(), 0); }, 'Mana refilled per second.'));
    out.push(lab('nl', '+ NEW WAND FROM A TEMPLATE'));
    out.push(grid('tp', 5, this.WAND_ELEMENTS.map(([k, l]) => btn('t' + k, l, false, () => this.bsWandAdd(k), this.WAND_TPL[k].c1, 'New ' + this.WAND_TPL[k].name))));
    if (list.length) {
      out.push(lab('yl', 'YOUR WANDS'));
      out.push(grid('wl', 2, list.map(w => btn('w' + w.id, w.name, cur && cur.id === w.id, () => this.setState({ wandSel: w.id }), w.c1 || '#d85cff'))));
    }
    if (!cur) { out.push(h('div', { key: 'hint', style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.5 } }, list.length ? 'Pick a wand to edit it.' : 'Make a wand from a template, then tune it here. Wands show in the WEAPON list above.')); return h('div', null, out); }
    const set = (k, v) => this.bsWandSet(k, v);
    const box = [];
    box.push(h('div', { key: 'nm', style: { display: 'flex', gap: '6px', marginBottom: '9px' } },
      h('input', { value: cur.name || '', onChange: (e) => set('name', e.target.value.slice(0, 28)), style: { flex: 1, minWidth: 0, background: '#141829', border: '1px solid #2b3150', borderRadius: '4px', color: '#f7f3ff', padding: '6px', fontFamily: 'inherit', fontSize: '11px' } }),
      btn('eq', s.weaponId === cur.id ? 'EQUIPPED' : 'EQUIP', s.weaponId === cur.id, () => { this.setState({ weaponId: cur.id }); setTimeout(() => this.saveState(), 0); }, '#59e391', 'Start the game holding this wand.'),
      btn('del', 'DELETE', false, () => this.bsWandDel(), '#ff6f91')));
    box.push(lab('el', 'ELEMENT \u00b7 picking one loads its template look and numbers'));
    box.push(grid('elg', 5, this.WAND_ELEMENTS.map(([k, l]) => btn('e' + k, l, cur.element === k, () => {
      const T = this.WAND_TPL[k];
      this.setState(st => ({ wands: (st.wands || []).map(w => w.id === cur.id ? Object.assign({}, w, JSON.parse(JSON.stringify(T)), { id: w.id, name: w.name }) : w) }));
      setTimeout(() => this.saveState(), 0);
    }, this.WAND_TPL[k].c1))));
    box.push(lab('sh', 'SHAPE'));
    box.push(grid('shg', 4, this.WAND_SHAPES.map(([k, l, hp]) => btn('s' + k, l, (cur.shape || 'bolt') === k, () => set('shape', k), '#d85cff', hp))));
    box.push(lab('ef', 'EFFECT'));
    box.push(grid('efg', 5, this.WAND_EFFECTS.map(([k, l, hp]) => btn('f' + k, l, (cur.effect || 'none') === k, () => set('effect', k), '#ffb347', hp))
      .concat([btn('pierce', 'PIERCE', !!cur.pierce, () => set('pierce', !cur.pierce), '#59e391', 'Flies through foes instead of stopping at the first.')])));
    box.push(row('dmg', 'Damage', 1, 30, 1, Number(cur.dmg) || 1, String, (v) => set('dmg', v)));
    box.push(row('mana', 'Mana cost', 0, 100, 1, Number(cur.mana) || 0, String, (v) => set('mana', v), '0 = free to cast.'));
    box.push(row('cd', 'Cooldown', 60, 3000, 20, Number(cur.cd) || 400, (v) => (v / 1000).toFixed(2) + 's', (v) => set('cd', v), 'Time between casts.'));
    box.push(row('speed', 'Speed', 80, 1400, 20, Number(cur.speed) || 400, (v) => v + 'px/s', (v) => set('speed', v)));
    box.push(row('range', 'Range', 48, 1200, 16, Number(cur.range) || 300, (v) => v + 'px', (v) => set('range', v)));
    box.push(row('size', 'Size', 4, 48, 1, Number(cur.size) || 12, (v) => v + 'px', (v) => set('size', v)));
    if (cur.shape === 'spread' || cur.shape === 'burst') box.push(row('count', 'Count', 1, 16, 1, Number(cur.count) || 1, String, (v) => set('count', v), 'Shots per cast.'));
    box.push(row('uw', 'Underwater', 0, 100, 5, cur.uw == null ? 60 : Number(cur.uw), (v) => v ? v + '%' : 'STOPS', (v) => set('uw', v), 'How far it travels through water. 0 = stops at water.'));
    box.push(h('div', { key: 'cols', style: { display: 'flex', alignItems: 'center', gap: '8px', margin: '4px 0 9px' } },
      h('span', { style: { fontSize: '10px', color: '#8f93af', flex: '0 0 62px' } }, 'Colours'),
      h('input', { type: 'color', value: cur.c1 || '#d85cff', onChange: (e) => set('c1', e.target.value), style: { width: '34px', height: '24px', border: 'none', background: 'none', padding: 0 } }),
      h('input', { type: 'color', value: cur.c2 || '#9b5cff', onChange: (e) => set('c2', e.target.value), style: { width: '34px', height: '24px', border: 'none', background: 'none', padding: 0 } }),
      h('div', { style: { width: '18px', height: '18px', borderRadius: '50%', background: 'radial-gradient(circle at 35% 35%,#fff,' + (cur.c1 || '#d85cff') + ' 45%,' + (cur.c2 || '#9b5cff') + ')', boxShadow: '0 0 10px ' + (cur.c1 || '#d85cff') } })));
    const sprOpts = [h('option', { key: -1, value: -1 }, '\u2014 default \u2014')].concat((s.sprites || []).map((sp, i) => h('option', { key: i, value: i }, (sp && sp.name) || ('sprite ' + i))));
    const skin = (slot) => { const v = (s.entitySkins || {})['weapon:' + cur.id + (slot ? ':' + slot : '')]; return v == null ? -1 : v; };
    const sel = (k, label, slot) => h('div', { key: k, style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' } },
      h('span', { style: { fontSize: '10px', color: '#8f93af', flex: '0 0 62px' } }, label),
      h('select', { value: skin(slot), onChange: (e) => this.setEntitySkin('weapon:' + cur.id + (slot ? ':' + slot : ''), Number(e.target.value)), style: { flex: 1, minWidth: 0, background: '#141829', border: '1px solid #2b3150', borderRadius: '4px', color: '#f7f3ff', padding: '5px', fontFamily: 'inherit', fontSize: '10px' } }, sprOpts));
    box.push(sel('wa', 'Wand art', ''));
    box.push(sel('sa', 'Spell art', 'shot'));
    out.push(h('div', { key: 'box', style: { padding: '11px', border: '1px solid #4a2a5e', borderRadius: '4px', background: 'rgba(216,92,255,0.05)' } }, box));
    return h('div', null, out);
  }
  bsEnemyWandEl(curEnemy) {
    // Enemy inspector: which wand (if any) this enemy casts.
    const h = React.createElement, list = this.bsWandList();
    return h('div', null,
      h('div', { title: 'Give this enemy a wand from the Wand Builder (Player). It casts at the hero when in range and in sight.', style: { display: 'flex', alignItems: 'baseline', gap: '8px', margin: '16px 0 9px', cursor: 'help' } },
        h('span', { style: { fontSize: '12px', letterSpacing: '1px', color: '#d85cff' } }, 'WAND')),
      list.length
        ? h('select', { value: curEnemy.wand || '', onChange: (e) => this.setEnemyField('wand', e.target.value || null), style: { width: '100%', background: '#141829', border: '1px solid #2b3150', borderRadius: '4px', color: '#f7f3ff', padding: '6px', fontFamily: 'inherit', fontSize: '10px' } },
            [h('option', { key: 'n', value: '' }, '\u2014 no wand \u2014')].concat(list.map(w => h('option', { key: w.id, value: w.id }, w.name))))
        : h('div', { style: { fontSize: '9px', color: '#5b6079', lineHeight: 1.5 } }, 'No wands yet \u2014 make one in the Player\u2019s WAND BUILDER.'));
  }
  _bsShotWater(ar, cx, cy, dt) {"""

SELF_TEST = r"""      // Build 165: wands sync into WEAPONS, glyph + builder render, spell effects apply.
      {
        const keep = { w: this.state.wands, sel: this.state.wandSel, wi: this.state.weaponId };
        const r = [];
        try {
          this.state.wands = [Object.assign({ id: 'wand_t' }, JSON.parse(JSON.stringify(this.WAND_TPL.fire)))];
          this.state.wandSel = 'wand_t'; this.bsSyncWands();
          r.push(!!(this.WEAPONS.wand_t && this.WEAPONS.wand_t.wand), this.WEAPON_ORDER.indexOf('wand_t') >= 0);
          let g = null, b = null; try { g = this.weaponGlyph(24, 'wand_t'); b = this.bsWandBuilderEl(); } catch (e) { g = null; }
          r.push(!!g && !!b);
          const en = { spd: 60 };
          this._bsSpellHit(en, { eff: 'burn', dmg: 4, weaponId: 'wand_t' }, 1000); r.push(en.burnUntil === 3600 && en.burnDmg === 2);
          this._bsSpellHit(en, { eff: 'slow' }, 1000); this._bsSpellFx(en, -1, 0.016, 1500); r.push(en._slowed === 1 && en.spd < 60);
          r.push(this._bsSpellAngles({ shape: 'burst', count: 4 }, 0).length === 4, this._bsSpellAngles({ shape: 'spread', count: 3 }, 0).length === 3);
        } finally { this.state.wands = keep.w; this.state.wandSel = keep.sel; this.state.weaponId = keep.wi; this.bsSyncWands(); }
        ok('wands: sync to WEAPONS + order, glyph + builder render, burn + slow apply, burst / spread counts',
          JSON.stringify(r) === '[true,true,true,true,true,true,true]' && !this.WEAPONS.wand_t, r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.57', color: '#d85cff', rows: [
          ['Wands + Wand Builder', 'Tool 03 Actor \u203a Player \u203a WAND BUILDER: make as many wands as you want from FIRE, EARTH, WATER, AIR or AETHER templates. Tune shape (bolt / spread / burst / homing), effect (burn / slow / push), pierce, damage, mana cost, cooldown, speed, range, size, count, underwater, colours, and your own wand + spell sprites.'],
          ['Mana', 'Set the hero\u2019s max mana and regen in the Wand Builder. Each cast costs mana; a mana bar shows in play while you have a wand.'],
          ['Enemy wands', 'Enemy inspector \u203a WAND: give any enemy one of your wands and it casts at the hero when in range and in sight.']
        ] },
"""

PATCHES = [
    ("  _bsShotWater(ar, cx, cy, dt) {", CODE),
    # Casting: wands go before guns in doAttack (and the wand list is synced first).
    ("    if (weap.gun) {\n      if (weap.beam)", "    if (weap.wand) { this.bsCastWand(t, weap); return; }\n    if (weap.gun) {\n      if (weap.beam)"),
    ("  doAttack(t) {\n    if (t < (this._attackCd || 0)) return;", "  doAttack(t) {\n    if (t < (this._attackCd || 0)) return;\n    this.bsSyncWands();"),
    # Mana ticks every frame (before the no-arrows early return); fresh mana each play.
    ("  updateArrows(dt, t) {\n    if (!this.arrows", "  updateArrows(dt, t) {\n    this._bsManaTick(dt);\n    if (!this.arrows"),
    ("  stopPlay() {\n    this.bsLoadoutRestore();", "  stopPlay() {\n    this.bsLoadoutRestore();\n    this.mana = null; if (this._manaEl) this._manaEl.style.display = 'none';"),
    # Spells: homing steer, effects on hit.
    ("      if (ar.thrown && this._bsThrowStep(ar, dt))", "      if (ar.homing) this._bsHomeStep(ar, dt);\n      if (ar.thrown && this._bsThrowStep(ar, dt))"),
    ("          this.damageEnemy(idx, ar.dmg, t, ar.weaponId);\n", "          this.damageEnemy(idx, ar.dmg, t, ar.weaponId);\n          if (ar.eff && ar.eff !== 'none' && !en.dead) this._bsSpellHit(en, ar, t);\n"),
    # Enemies: burn / slow each frame, and cast their wand.
    ("      if (en.dead) return;\n      this._bsEnWater(en);\n",
     "      if (en.dead) return;\n      this._bsEnWater(en);\n      this._bsSpellFx(en, idx, dt, t);\n      if (en.dead) return;\n      if (en.wandId) this.bsEnemyCast(en, t);\n"),
    ("poses: bp.poses || null };", "poses: bp.poses || null, wandId: bp.wand || null };"),
    # Wand icon.
    ("    const _sk = this.entitySkinGlyph('weapon', size, id); if (_sk) return _sk;",
     "    const _sk = this.entitySkinGlyph('weapon', size, id); if (_sk) return _sk;\n    { const _wd = this.WEAPONS[id]; if (_wd && _wd.wand) return this.bsWandGlyph(size, _wd); }"),
    # Save / load.
    ("static PROJECT_KEYS = ['weaponTune',", "static PROJECT_KEYS = ['wands','manaMax','manaRegen','weaponTune',"),
    ("      weaponTune: this.state.weaponTune || {},\n", "      wands: this.bsWandList(),\n      manaMax: this.state.manaMax == null ? 50 : this.state.manaMax,\n      manaRegen: this.state.manaRegen == null ? 6 : this.state.manaRegen,\n      weaponTune: this.state.weaponTune || {},\n"),
    ("            if (d.weaponTune && typeof d.weaponTune === 'object') next.weaponTune = d.weaponTune;\n",
     "            if (d.weaponTune && typeof d.weaponTune === 'object') next.weaponTune = d.weaponTune;\n"
     "            if (Array.isArray(d.wands)) next.wands = d.wands;\n"
     "            if (d.manaMax != null) next.manaMax = d.manaMax;\n"
     "            if (d.manaRegen != null) next.manaRegen = d.manaRegen;\n"),
    # Inspector: builder under the weapon block (synced every render), wand pick on enemies.
    ("      weapMoreEl: s.actorIndex === 0",
     "      wandBuilderEl: (this.bsSyncWands(), s.actorIndex === 0 ? this.bsMenuSafe('wand builder', () => this.bsWandBuilderEl()) : null),\n      weapMoreEl: s.actorIndex === 0"),
    ('{{ weapTuneHint }}</div>\n                {{ weapMoreEl }}', '{{ weapTuneHint }}</div>\n                {{ weapMoreEl }}\n                {{ wandBuilderEl }}'),
    ("      enemyWaterHelp:", "      enemyWandEl: isEnemyActor ? this.bsMenuSafe('enemy wand', () => this.bsEnemyWandEl(curEnemy)) : null,\n      enemyWaterHelp:"),
    ('{{ enemyWaterHelp }}</div>\n', '{{ enemyWaterHelp }}</div>\n                {{ enemyWandEl }}\n'),
    # Wands are tuned in the builder, not the gun sliders.
    ("    if (base.ranged) {\n      out.push(row('speed'",
     "    if (base.wand) { out.push(h('div', { key: 'wn', style: { fontSize: '9px', color: '#e7b6ff', lineHeight: 1.5, marginBottom: '6px' } }, 'This is a wand \u2014 tune it in the WAND BUILDER below.')); return h('div', { style: { margin: '6px 0 8px' } }, out.slice(0, 1).concat(out.slice(2))); }\n"
     "    if (base.ranged) {\n      out.push(row('speed'"),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 165 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.56'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.56'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 164 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 165 bundle")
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
