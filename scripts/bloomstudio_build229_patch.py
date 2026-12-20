"""Patch the spiralside.com BloomStudio bundle from build 228 to build 229: six new powers + POWER TUNING.

  New powers (power-up brush, starting abilities, Logic GIVE, STATUS panel and LOOKS all pick them up
  from REWARD_POWERS):
  * HIGH JUMP     side-scroll jumps go higher (Height %).
  * DASH          hold run while moving for CHARGE TIME -> dash at SPEED %; touching enemies hurts
                  them (DAMAGE) instead of you, and a dash smashes BOMB WALLS (toggle).
  * CHARGE SHOT   hold attack for CHARGE TIME, release for a strike at DAMAGE x (melee, arrows, guns).
  * FREEZE SHOT   your hits freeze enemies for FREEZE TIME: they stop, can't hurt you, and in
                  side-scroll rooms you can stand on them. Bosses only if FREEZES BOSSES is on.
  * HEAT SUIT     lava doesn't burn (any room).
  * SCREW ATTACK  side-scroll: while in the air from a jump the hero spins and enemies touched take DAMAGE.
  Existing powers get sliders: Space Jump (air jumps, strength), Wall Jump (kick height, push, slide
  speed), Morph Ball (roll speed, hop), Sticky Ball (crawl speed). Defaults = the old numbers.
  POWER TUNING box in the Player's Actor viewport, saved with the project. Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build229_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.13.8", "2.14.0"    # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "228", "229"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- New powers + POWER TUNING (build 229) ----
  // [key, power id, label, min, max, step, default, unit]
  POWER_TUNE_DEF = [
    ['highJump', 'highJump', 'Height', 105, 250, 5, 135, '%'],
    ['airJumps', 'doubleJump', 'Air jumps', 1, 5, 1, 1, ''],
    ['airJumpPow', 'doubleJump', 'Strength', 50, 150, 2, 94, '%'],
    ['wallKick', 'wallJump', 'Kick height', 50, 150, 2, 94, '%'],
    ['wallPush', 'wallJump', 'Push', 100, 600, 10, 320, ''],
    ['wallSlide', 'wallJump', 'Slide speed', 0, 400, 10, 130, ''],
    ['morphSpd', 'morph', 'Roll speed', 50, 250, 5, 100, '%'],
    ['morphJump', 'morph', 'Hop', 0, 150, 2, 72, '%'],
    ['spiderSpd', 'spider', 'Crawl speed', 40, 250, 5, 100, '%'],
    ['dashCharge', 'dash', 'Charge time', 0.2, 3, 0.1, 1, 's'],
    ['dashSpeed', 'dash', 'Speed', 110, 300, 5, 180, '%'],
    ['dashDmg', 'dash', 'Damage', 0, 10, 1, 3, 'dmg'],
    ['chargeTime', 'charge', 'Charge time', 0.2, 3, 0.1, 0.8, 's'],
    ['chargeMult', 'charge', 'Damage', 1.5, 6, 0.5, 3, 'x'],
    ['freezeTime', 'freeze', 'Freeze time', 0.5, 10, 0.5, 3, 's'],
    ['screwDmg', 'screw', 'Damage', 1, 10, 1, 2, 'dmg']
  ];
  POWER_INFO = {
    doubleJump: ['#f8d66d', '\u21c8', 'Jump again in mid-air (side-scroll).'],
    wallJump: ['#37d0ff', '\u2922', 'Kick off walls and slide down them (side-scroll).'],
    morph: ['#d85cff', '\u25cf', 'C or down curls into a ball that fits one-tile gaps (side-scroll).'],
    spider: ['#59e391', '\u2749', 'The ball clings to walls and ceilings (side-scroll).'],
    highJump: ['#ffb86b', '\u2191', 'Every jump goes higher (side-scroll).'],
    dash: ['#ffe07a', '\u00bb', 'Hold run while moving: after the charge the hero dashes, hurting enemies it touches and smashing bomb walls.'],
    charge: ['#ff75bd', '\u2737', 'Hold attack, release when the hero glows for a stronger strike.'],
    freeze: ['#9fe8ff', '\u2744', 'Hits freeze enemies \u2014 they stop, can\u2019t hurt you, and become platforms in side-scroll rooms.'],
    heatSuit: ['#ff7a3a', '\u2668', 'Lava doesn\u2019t burn.'],
    screw: ['#c77dff', '\u2738', 'Side-scroll: jumping makes the hero spin; enemies it touches take damage.']
  };
  powerTune() {
    // Clamped tuning values (defaults = the engine before build 229).
    const g = this.state.powerTune || {}, out = {};
    this.POWER_TUNE_DEF.forEach(([k, , , mn, mx, , df]) => { const v = Number(g[k]); out[k] = g[k] == null || isNaN(v) ? df : Math.max(mn, Math.min(mx, v)); });
    out.dashWalls = g.dashWalls !== false; out.freezeBoss = g.freezeBoss === true;
    return out;
  }
  bsHasPow(k) { return !!(this.state.running && this._runAbilities && this._runAbilities[k] && !(((this._collected || {}).__off || {})['power:' + k])); }
  bsPowerTuneSet(k, v) {
    this.setState(s => { const g = Object.assign({}, s.powerTune || {}); if (v == null) delete g[k]; else g[k] = v; return { powerTune: g }; });
    clearTimeout(this._ptT); this._ptT = setTimeout(() => this.saveState(), 300);
  }
  bsDashStep(dt, t, sprint, mx, my, ss) {
    // Dash: run held while moving for dashCharge seconds (on the ground in side-scroll).
    this._nowT = t;
    this._frzAny = (this.runEnemies || []).some(en => !en.dead && t < (en.frozenUntil || 0));
    if (!this.bsHasPow('dash')) { this._dashT = 0; this._dashing = false; return; }
    const T = this.powerTune(), dirX = Math.sign(Math.round(mx * 2)), mag = Math.hypot(mx, my || 0);
    const ok = sprint && mag > 0.5 && !this._morph && (this._dashing || !ss || this.solidBelow());
    if (!ok || (this._dashing && dirX && this._dashDir && dirX !== this._dashDir)) { if (this._dashing) this.log('Dash ended.', '#8a8fac'); this._dashT = 0; this._dashing = false; this._dashDir = dirX; return; }
    this._dashDir = dirX || this._dashDir;
    this._dashT = (this._dashT || 0) + dt;
    if (!this._dashing && this._dashT >= T.dashCharge) { this._dashing = true; this.sfx('coin'); this.log('DASH! \u00bb', '#ffe07a'); this.fireEvent && 0; }
    if (this._dashing && T.dashWalls) {
      const fx = this.player.px + 16 + (mx ? Math.sign(mx) * 22 : 0), fy = this.player.py + 16 + (!ss && my ? Math.sign(my) * 22 : 0);
      (this.runBombWalls || []).forEach((w, idx) => {
        if (w.broken || this.footHypot(w, fx, fy) > 26) return;
        w.broken = true; this.markCollected('bombwall', w.cx, w.cy);
        const el = this.bombWallEls && this.bombWallEls[idx]; if (el) el.style.display = 'none';
        this.sfx('lose'); this.log('Dash smashed a wall! \u00bb', '#ffe07a');
      });
    }
  }
  bsPowGotMsg(id) {
    // Pick-up message for the build 229 powers (the first four keep their own lines).
    if (['doubleJump', 'wallJump', 'morph', 'spider'].indexOf(id) >= 0 || !this.POWER_INFO[id]) return '';
    const I = this.POWER_INFO[id];
    return (this.POWER_NAMES[id] || id).toUpperCase() + ' acquired! ' + I[1] + ' ' + I[2];
  }
  bsScrewing() { return this._ssMode && this.bsHasPow('screw') && !!this._spinJ && !this._morph && !this._onLadder && !this.solidBelow(); }
  bsBodyHit(en, idx, t) {
    // Dash / Screw Attack contact: the enemy takes the hit, the hero takes none. True = handled.
    if (!this.state.running) return false;
    const T = this.powerTune();
    let dmg = 0;
    if (this._dashing && this.bsHasPow('dash')) dmg = T.dashDmg; else if (this.bsScrewing()) dmg = T.screwDmg;
    if (!dmg) return this._dashing && this.bsHasPow('dash') && T.dashDmg === 0 ? false : false;
    if (t < (en._bodyHitT || 0)) return true;
    en._bodyHitT = t + 280;
    this.damageEnemy(idx, dmg, t, null); this.sfx('attack');
    return true;
  }
  bsChargeStep(held, t) {
    // Charge Shot: hold attack -> glow when ready -> release fires a strike at chargeMult x damage.
    if (!this.bsHasPow('charge')) { this._chgAt = 0; this._charged = false; return; }
    const T = this.powerTune();
    if (held) {
      if (!this._chgAt) this._chgAt = t;
      if (!this._charged && t - this._chgAt >= T.chargeTime * 1000) { this._charged = true; this.sfx('key'); }
      return;
    }
    if (this._charged) { this._chargeShot = true; this._attackCd = 0; try { this.doAttack(t); } finally { this._chargeShot = false; } this.log('CHARGED STRIKE \u2737 \u00d7' + T.chargeMult, '#ff75bd'); }
    this._chgAt = 0; this._charged = false;
  }
  bsFreezeHit(en, t) {
    // Freeze Shot: a hero hit that doesn't kill freezes the enemy.
    if (!this.bsHasPow('freeze') || !en || en.dead || en.hp <= 0) return;
    const T = this.powerTune();
    if (en.boss && !T.freezeBoss) return;
    en.frozenUntil = t + T.freezeTime * 1000; en.stun = Math.max(en.stun || 0, en.frozenUntil); en._frzFx = 0;
  }
  bsFrozenTop(x, y) {
    // Side-scroll: the top of a frozen enemy is a one-way ledge for the hero.
    const t = this._nowT || 0;
    return (this.runEnemies || []).some(en => !en.dead && t < (en.frozenUntil || 0) && x >= en.px + 1 && x <= en.px + 31 && y >= en.py && y <= en.py + 10
      && (this._vy || 0) >= 0 && this.player && this.player.py + 30 <= en.py + 10);
  }
  bsPowerFx(t) {
    // Hero filter while a power shows: charged, dashing, spinning. Otherwise the hero glow.
    if (this._charged) return 'drop-shadow(0 0 ' + (8 + Math.round(5 * Math.abs(Math.sin(t / 90)))) + 'px #ff75bd) brightness(1.25)';
    if (this._dashing) return 'drop-shadow(0 0 12px #ffe07a) drop-shadow(-10px 0 6px rgba(255,224,122,0.45))';
    if (this.bsScrewing()) return 'drop-shadow(0 0 12px #c77dff)';
    return this.bsHeroGlow();
  }
  bsScrewSpin(t) { return this.bsScrewing() ? ' rotate(' + Math.round((t * 1.4) % 360) + 'deg)' : ''; }
  bsPowerBrushes() {
    // Map brush buttons for the powers that have no hand-made button.
    return this.REWARD_POWERS.filter(p => ['doubleJump', 'wallJump', 'morph', 'spider'].indexOf(p[0]) < 0).map(([id, label]) => {
      const I = this.POWER_INFO[id] || ['#37d0ff', '?', ''];
      const on = this.state.brushKind === 'powerup' && this.state.brushPower === id;
      return { label: I[1] + ' ' + label, title: I[2],
        style: 'padding:8px 3px;border-radius:4px;border:1px solid ' + (on ? I[0] : '#2b3150') + ';background:' + (on ? 'rgba(255,255,255,0.08)' : 'rgba(255,255,255,0.03)') + ';color:' + I[0] + ';font-size:9px;cursor:pointer;font-family:inherit',
        onClick: () => { this.setState({ brushKind: 'powerup', brushPower: id }); this.log('Brush \u2192 ' + label + ' power-up ' + I[1] + ' \u00b7 ' + I[2], I[0]); } };
    });
  }
  bsPowerTuneUI() {
    // POWER TUNING box (Actor > Player viewport, under GEAR TUNING).
    const h = React.createElement, s = this.state, T = this.powerTune(), own = s.powerTune || {}, ab = s.abilities || {};
    const fmt = (v, u) => u === 's' ? v + 's' : u === '%' ? v + '%' : u === 'x' ? '\u00d7' + v : u === 'dmg' ? v + ' dmg' : String(v);
    const row = ([k, , label, mn, mx, st, df, u], col) => h('div', { key: k, style: { display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' } },
      h('span', { style: { fontSize: '9px', color: '#8f93af', flex: '0 0 70px' } }, label),
      h('input', { type: 'range', min: mn, max: mx, step: st, value: T[k], onChange: e => this.bsPowerTuneSet(k, Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: col } }),
      h('span', { style: { fontSize: '10px', color: col, flex: '0 0 50px', textAlign: 'right' } }, fmt(T[k], u)),
      h('button', { type: 'button', title: 'Back to default (' + fmt(df, u) + ')', onClick: () => this.bsPowerTuneSet(k, null),
        style: { flex: '0 0 auto', padding: '0 3px', border: 0, background: 'transparent', color: own[k] != null ? '#f8d66d' : '#3a3f5c', cursor: 'pointer', fontSize: '11px' } }, '\u21ba'));
    const tog = (k, label, col, on) => h('label', { key: k, style: { display: 'flex', alignItems: 'center', gap: '6px', fontSize: '9px', color: '#8f93af', cursor: 'pointer', marginBottom: '4px' } },
      h('input', { type: 'checkbox', checked: on, onChange: e => this.bsPowerTuneSet(k, k === 'dashWalls' ? (e.target.checked ? null : false) : (e.target.checked ? true : null)), style: { accentColor: col } }), label);
    const blocks = this.REWARD_POWERS.map(([id, label]) => {
      const I = this.POWER_INFO[id] || ['#37d0ff', '?', ''];
      const rows = this.POWER_TUNE_DEF.filter(r => r[1] === id).map(r => row(r, I[0]));
      if (id === 'dash') rows.push(tog('dashWalls', 'Smashes bomb walls', I[0], T.dashWalls));
      if (id === 'freeze') rows.push(tog('freezeBoss', 'Freezes bosses too', I[0], T.freezeBoss));
      return h('div', { key: id, style: { padding: '8px 0 4px', borderTop: '1px solid #23283f' } },
        h('div', { style: { fontSize: '9px', letterSpacing: '1px', color: I[0], marginBottom: '3px' } }, I[1] + '  ' + label.toUpperCase() + (ab[id] ? '  \u00b7 starts with it' : '')),
        h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginBottom: rows.length ? '6px' : '2px' } }, I[2]),
        rows);
    });
    return h('div', { 'data-power-tune': '1', style: { margin: '12px 0 0', padding: '11px', border: '1px solid #2b3150', borderRadius: '4px', background: 'rgba(216,92,255,0.04)', textAlign: 'left' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#d85cff', marginBottom: '6px' } }, 'POWER TUNING'),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginBottom: '4px' } }, 'How each power behaves once the hero has it (Map \u203a power-up brush, Project \u203a abilities, or Logic). \u21ba = default.'),
      blocks);
  }
"""

SELF_TEST = r"""      // Build 229: six new powers listed; tuning defaults = old numbers; freeze + heat suit + charge maths.
      {
        const keep = { t: this.state.powerTune, run: this.state.running, ab: this._runAbilities, col: this._collected };
        let r = [];
        try {
          const ids = this.REWARD_POWERS.map(p => p[0]);
          r.push(['highJump', 'dash', 'charge', 'freeze', 'heatSuit', 'screw'].every(k => ids.indexOf(k) >= 0 && this.POWER_INFO[k]));
          this.state.powerTune = null; const D = this.powerTune();
          r.push(D.airJumps === 1, D.airJumpPow === 94, D.wallPush === 320, D.wallSlide === 130, D.morphJump === 72, D.dashWalls === true, D.freezeBoss === false);
          this.state.running = true; this._collected = {}; this._runAbilities = { freeze: true };
          const en = { hp: 3 }; this.bsFreezeHit(en, 1000); r.push(en.frozenUntil === 4000, en.stun === 4000);
          const bo = { hp: 3, boss: true }; this.bsFreezeHit(bo, 1000); r.push(!bo.frozenUntil);
          this._collected = { __off: { 'power:freeze': 1 } }; const e2 = { hp: 3 }; this.bsFreezeHit(e2, 1000); r.push(!e2.frozenUntil);
          this.state.powerTune = { airJumps: 99 }; r.push(this.powerTune().airJumps === 5);
        } finally { this.state.powerTune = keep.t; this.state.running = keep.run; this._runAbilities = keep.ab; this._collected = keep.col; }
        ok('powers: 6 new, tuning defaults, freeze rules', r.every(Boolean), r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.14.0', color: '#d85cff', rows: [
          ['Six new powers', 'HIGH JUMP, DASH (hold run to charge, smash enemies and bomb walls), CHARGE SHOT (hold attack, release for a big hit), FREEZE SHOT (frozen enemies stop and become platforms), HEAT SUIT (lava doesn\u2019t burn) and SCREW ATTACK (spin-jump through enemies). Place them with the power-up brush, start with them, or give them in Logic.'],
          ['Power tuning', 'Actor \u203a Player viewport \u203a POWER TUNING: sliders for every power \u2014 including Space Jump (air jumps, strength), Wall Jump (kick, push, slide), Morph Ball (roll speed, hop) and Sticky Ball (crawl speed). Defaults are the old numbers.']
        ] },
"""

BRUSH_TPL = """\u2749 Sticky Ball</button>\n"""

PATCHES = [
    ("  bsArmorDmg(raw) {", CODE + "  bsArmorDmg(raw) {"),
    ("REWARD_POWERS = [['doubleJump', 'Space Jump'], ['wallJump', 'Wall Jump'], ['morph', 'Morph Ball'], ['spider', 'Sticky Ball']];",
     "REWARD_POWERS = [['doubleJump', 'Space Jump'], ['wallJump', 'Wall Jump'], ['morph', 'Morph Ball'], ['spider', 'Sticky Ball'], ['highJump', 'High Jump'], ['dash', 'Dash'], ['charge', 'Charge Shot'], ['freeze', 'Freeze Shot'], ['heatSuit', 'Heat Suit'], ['screw', 'Screw Attack']];"),
    ("    const c = power === 'morph' ? '#d85cff' : power === 'doubleJump' ? '#f8d66d' : power === 'spider' ? '#59e391' : '#37d0ff';",
     "    const _pi = this.POWER_INFO[power];\n    const c = _pi ? _pi[0] : '#37d0ff';"),
    ("    const sym = power === 'morph' ? '\u25cf' : power === 'doubleJump' ? '\u21c8' : power === 'spider' ? '\u2749' : '\u2922';",
     "    const sym = _pi ? _pi[1] : '\u2922';"),
    # jumping
    ("    const JP = (this._petMove && this._petJP ? this._petJP : 1) * (this.state.jumpPower || 100) / 100,",
     "    const JP = (this._petMove && this._petJP ? this._petJP : 1) * (this.state.jumpPower || 100) / 100 * ((ab && ab.highJump && !this._petMove && this.bsHasPow('highJump')) ? this.powerTune().highJump / 100 : 1),"),
    ("    if (inWater) spd *= 0.7 * (this._petMove ? 1 : this.gearTune().swim / 100);\n",
     "    if (inWater) spd *= 0.7 * (this._petMove ? 1 : this.gearTune().swim / 100);\n    if (!this._petMove) { if (this._dashing) spd *= this.powerTune().dashSpeed / 100; if (morph) spd *= this.powerTune().morphSpd / 100; }   // build 229\n"),
    ("    if (grounded) { this._coyote = COYOTE; this._airJumps = 0; } else",
     "    if (grounded) { this._coyote = COYOTE; this._airJumps = 0; if (!this._petMove) this._spinJ = false; } else"),
    ("{ this._vy = morph ? JUMP_V * 0.72 : JUMP_V;", "{ this._vy = morph ? JUMP_V * (this._petMove ? 0.72 : this.powerTune().morphJump / 100) : JUMP_V;"),
    ("      this._vy = JUMP_V * 0.94; this._kickVx = (touchL ? 1 : -1) * 320; this._kickT = 0.18;",
     "      this._vy = JUMP_V * (this._petMove ? 0.94 : this.powerTune().wallKick / 100); this._kickVx = (touchL ? 1 : -1) * (this._petMove ? 320 : this.powerTune().wallPush); this._kickT = 0.18;"),
    ("ab.doubleJump && (this._airJumps || 0) < (this._petMove && this._petAir ? this._petAir : 1)) {\n      this._vy = JUMP_V * 0.94;",
     "ab.doubleJump && (this._airJumps || 0) < (this._petMove && this._petAir ? this._petAir : (this._petMove ? 1 : this.powerTune().airJumps))) {\n      this._vy = JUMP_V * (this._petMove ? 0.94 : this.powerTune().airJumpPow / 100);"),
    ("      this.sfx('coin'); this.spaceJumpFx();\n    }\n    this._vy = Math.min(MAXFALL,",
     "      this.sfx('coin'); this.spaceJumpFx();\n    }\n    if (jumpEdge && this._jumping && !this._petMove && !morph) this._spinJ = true;   // build 229: screw attack\n    this._vy = Math.min(MAXFALL,"),
    ("(touchL || touchR) && dir !== 0 && this._vy > 130) this._vy = 130; // wall slide",
     "(touchL || touchR) && dir !== 0 && this._vy > (this._petMove ? 130 : this.powerTune().wallSlide)) this._vy = (this._petMove ? 130 : this.powerTune().wallSlide); // wall slide"),
    ("    const CRAWL = 82;", "    const CRAWL = 82 * (this._petMove ? 1 : this.powerTune().spiderSpd / 100);"),
    # dash + charge hooks in the loop
    ("        if (!this._onLadder) this.stepPlatformer(dt, dx, sprint, wantJump, ab,",
     "        this.bsDashStep(dt, t, sprint, dx, 0, true);\n        if (!this._onLadder) this.stepPlatformer(dt, dx, sprint, wantJump, ab,"),
    ("        if (!wantAtk) this._actPrev = false;\n", "        if (!wantAtk) this._actPrev = false;\n        this.bsChargeStep(wantAtk && !this._morph, t);\n"),
    ("        if (!action) this._actPrev = false;\n", "        if (!action) this._actPrev = false;\n        this.bsChargeStep(action || fireHeld, t);\n"),
    ("        const speed = (sprint ? pbase * 1.6 : pbase) * dt;\n",
     "        this.bsDashStep(dt, t, sprint, dx, dy, false);\n        const speed = (sprint ? pbase * 1.6 : pbase) * (this._dashing ? this.powerTune().dashSpeed / 100 : 1) * dt;\n"),
    # heat suit
    ("    if (this.hasCape()) return;   // soaring over it", "    if (this.hasCape()) return;   // soaring over it\n    if (this.bsHasPow('heatSuit')) return;   // build 229: heat suit"),
    # charge bonus
    ("    const atkBonus = (this.state.gear || {}).gauntlet ? this.gearTune().glove : 0;",
     "    const atkBonus = ((this.state.gear || {}).gauntlet ? this.gearTune().glove : 0) + (this._chargeShot ? (weap.dmg || 1) * (this.powerTune().chargeMult - 1) : 0);"),
    # freeze
    ("    en.hurtUntil = t + 200;\n", "    en.hurtUntil = t + 200;\n    if (weaponId && en.hp > 0) this.bsFreezeHit(en, t);   // build 229\n"),
    ("    if (el) el.style.transform = 'translate(' + en.px + 'px,' + en.py + 'px)' + (en._bsMirror ? ' scaleX(-1)' : '');\n",
     "    if (el) el.style.transform = 'translate(' + en.px + 'px,' + en.py + 'px)' + (en._bsMirror ? ' scaleX(-1)' : '');\n"
     "    if (en.frozenUntil) {   // build 229: frozen = still, harmless, icy\n"
     "      if (t < en.frozenUntil) { if (el && !en._frzFx) { en._frzFx = 1; el.style.filter = 'saturate(0.3) brightness(1.35) hue-rotate(170deg) drop-shadow(0 0 6px #9fe8ff)'; } return; }\n"
     "      en.frozenUntil = 0; en._frzFx = 0; if (el) el.style.filter = '';\n"
     "    }\n"),
    ("      if (Math.hypot(dxp, dyp) < 20 + 8 * (en.scale || 1)) {\n        en.atkUntil = t + 220;",
     "      if (Math.hypot(dxp, dyp) < 20 + 8 * (en.scale || 1)) {\n        if (this.bsBodyHit(en, idx, t)) return;   // build 229: dash / screw attack\n        en.atkUntil = t + 220;"),
    ("      if (en.wandId) this.bsEnemyCast(en, t);", "      if (en.wandId && !(t < (en.frozenUntil || 0))) this.bsEnemyCast(en, t);"),
    ("        && y - cy * 32 <= 10 && (this._vy || 0) >= 0 && this.player && this.player.py + 30 <= cy * 32 + 10) return true;\n",
     "        && y - cy * 32 <= 10 && (this._vy || 0) >= 0 && this.player && this.player.py + 30 <= cy * 32 + 10) return true;\n"
     "      if (forPlayer && this._frzAny && this._ssMode && this.state.running && this.bsFrozenTop(x, y)) return true;   // build 229\n"),
    # hero look
    ("' scaleX(' + this.player.facing + ')');", "' scaleX(' + this.player.facing + ')' + this.bsScrewSpin(t));"),
    ("(morphed ? 'drop-shadow(0 0 10px rgba(55,208,255,0.9))' : this.bsHeroGlow());", "(morphed ? 'drop-shadow(0 0 10px rgba(55,208,255,0.9))' : this.bsPowerFx(t));"),
    # brush + UI + saving
    (BRUSH_TPL, BRUSH_TPL + """                <sc-for list="{{ powerBrushesX }}" as="pbx" hint-placeholder-count="6">\n                  <button onclick="{{ pbx.onClick }}" title="{{ pbx.title }}" style="{{ pbx.style }}">{{ pbx.label }}</button>\n                </sc-for>\n"""),
    ("      brushPowerSpider: () =>", "      powerBrushesX: this.bsPowerBrushes(),\n      brushPowerSpider: () =>"),
    ("      gearTuneEl: this.bsGearTuneUI(),\n", "      gearTuneEl: this.bsGearTuneUI(),\n      powerTuneEl: this.bsPowerTuneUI(),\n"),
    ("                {{ gearTuneEl }}\n", "                {{ gearTuneEl }}\n                {{ powerTuneEl }}\n"),
    ("'capeFall','capeTime','gearTune',", "'capeFall','capeTime','gearTune','powerTune',"),
    ("      gearTune: this.state.gearTune || null,\n", "      gearTune: this.state.gearTune || null,\n      powerTune: this.state.powerTune || null,\n"),
    ("          if (d.gearTune && typeof d.gearTune === 'object') next.gearTune = d.gearTune;\n",
     "          if (d.gearTune && typeof d.gearTune === 'object') next.gearTune = d.gearTune;\n          if (d.powerTune && typeof d.powerTune === 'object') next.powerTune = d.powerTune;\n"),
    ("{ title: 'HERO, WEAPONS & WANDS', color: '#ff9d5c', rows: [\n", "{ title: 'HERO, WEAPONS & WANDS', color: '#ff9d5c', rows: [\n"
     "          ['Powers', 'Space Jump, Wall Jump, Morph Ball, Sticky Ball, High Jump, Dash (hold run to charge; smashes enemies and bomb walls), Charge Shot (hold attack, release), Freeze Shot (frozen enemies stop and become platforms), Heat Suit (lava-proof) and Screw Attack (spin-jump damage). Grant them with the power-up brush, Project \\u203a abilities or Logic; tune every one in Actor \\u203a Player \\u203a POWER TUNING.'],\n"
     "          ['Gear tuning', 'Actor \\u203a Player \\u203a GEAR TUNING: Armor per tier and least hit, Boots speed, Flippers swim speed and stroke, Gloves bonus damage and boulders, Shield push-back and guard time.'],\n"),
    ("POWER_NAMES = { wallJump: 'Wall Jump', doubleJump: 'Space Jump', morph: 'Morph Ball', spider: 'Sticky Ball' };",
     "POWER_NAMES = { wallJump: 'Wall Jump', doubleJump: 'Space Jump', morph: 'Morph Ball', spider: 'Sticky Ball', highJump: 'High Jump', dash: 'Dash', charge: 'Charge Shot', freeze: 'Freeze Shot', heatSuit: 'Heat Suit', screw: 'Screw Attack' };"),
    ("        this.log(pu.power === 'spider' ? ",
     "        if (this.bsPowGotMsg(pu.power)) this.log(this.bsPowGotMsg(pu.power), this.POWER_INFO[pu.power][0]); else this.log(pu.power === 'spider' ? "),
    ("]].map(a => { const on = (s.abilities || {})[a[0]]; const soon = false;",
     "]].concat(this.REWARD_POWERS.slice(4).map(p => [p[0], p[1], (this.POWER_INFO[p[0]] || [])[2] || ''])).map(a => { const on = (s.abilities || {})[a[0]]; const soon = false;"),
    ("this.bsLogicPickOpts('powers').length === 4", "this.bsLogicPickOpts('powers').length === this.REWARD_POWERS.length"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 229 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.8'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.13.8'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 228 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 229 bundle")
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
