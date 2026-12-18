"""Patch the spiralside.com BloomStudio bundle from build 195 to build 196: turret shot types + breakable turrets.

  Before: every turret fired the same fireball, and turrets could not be destroyed.

  Now (Map > Turret brush > SHOT TYPE and HEALTH):
  * FIREBALL (as before), BULLET (fast, small), SPREAD (3 in a fan), HOMING (slow orb that curves
    toward the hero), LASER (a thin warning line, then a beam to the first wall, within range) and
    ZAP FIELD (a ring around the turret flickers as a warning, then electrocutes the hero inside it).
    The turret's own BULLET skin still dresses fireball / bullet / spread / homing shots.
  * HEALTH: infinity (default - old turrets unchanged) or 1-20. Arrows, bullets, wand spells, melee and
    bombs chip it down (a floating -N shows each hit); at 0 the turret blows up and stops firing for
    this visit. New Logic WHEN: "A turret is destroyed".
  * Laser / zap visuals are cleaned up with the other shots when you change rooms or stop.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build196_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.87", "2.10.88"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "195", "196"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Turret shot types + breakable turrets (build 196) ----
  BS_TUR_SHOTS = [['ball', '\u25cf FIREBALL', 'The classic: a fireball that flies straight.'],
    ['bullet', '\u2022 BULLET', 'Small and fast.'],
    ['spread', '\u2234 SPREAD', 'Three shots in a fan.'],
    ['homing', '\u25ce HOMING', 'A slow orb that curves toward the hero.'],
    ['laser', '\u2501 LASER', 'A thin warning line, then a beam to the first wall (within RANGE). Dodge the line!'],
    ['zap', '\u03df ZAP FIELD', 'A ring around the turret flickers as a warning, then electrocutes the hero inside it. Ring = half the RANGE.']];
  bsTurretFire(tu, ang, t) {
    // Fire whatever this turret shoots.
    const k = tu.shot || 'ball';
    if (k === 'laser') { this.bsTurretLaser(tu, ang, t); return; }
    if (k === 'zap') { this.bsTurretZap(tu, t); return; }
    if (k === 'bullet') { this.fireTurret(tu, ang, t, { speed: 430, css: 'position:absolute;left:0;top:0;width:9px;height:9px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff7c0,#f8d66d 60%,#b8860b);box-shadow:0 0 6px #f8d66d;pointer-events:none;z-index:4;will-change:transform' }); return; }
    if (k === 'spread') { [-0.3, 0, 0.3].forEach((o, j) => this.fireTurret(tu, ang + o, t, { speed: 230, quiet: j > 0 })); return; }
    if (k === 'homing') { this.fireTurret(tu, ang, t, { speed: 150, home: true, css: 'position:absolute;left:0;top:0;width:13px;height:13px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#f3d0ff,#d85cff 60%,#6b2a8a);box-shadow:0 0 9px #d85cff,0 0 16px rgba(216,92,255,0.5);pointer-events:none;z-index:4;will-change:transform' }); return; }
    this.fireTurret(tu, ang, t);
  }
  _bsTurFxEl(css) {
    // A laser / zap visual on the play layer (removed by clearArrows).
    if (!this.fxEl) return null;
    const el = document.createElement('div'); el.style.cssText = css;
    this.fxEl.appendChild(el); (this._turFx = this._turFx || []).push(el);
    return el;
  }
  bsTurretLaser(tu, ang, t) {
    // Lock the angle, measure to the first wall, show a warning line.
    let L = 16;
    while (L < tu.range) { const x = tu.x + Math.cos(ang) * L, y = tu.y + Math.sin(ang) * L; if (this.solidAt(Math.floor(x / 32), Math.floor(y / 32))) break; L += 6; }
    const el = this._bsTurFxEl('position:absolute;left:0;top:0;width:' + L + 'px;height:2px;transform-origin:0 50%;transform:translate(' + tu.x + 'px,' + (tu.y - 1) + 'px) rotate(' + ang + 'rad);background:rgba(255,80,100,0.5);pointer-events:none;z-index:6');
    tu.laser = { ang: ang, L: L, t0: t, el: el, hit: false, fired: false };
  }
  bsTurretZap(tu, t) {
    // Warning ring, then a crackling field.
    const R = Math.max(40, Math.min(160, tu.range * 0.5));
    const el = this._bsTurFxEl('position:absolute;left:0;top:0;width:' + (2 * R) + 'px;height:' + (2 * R) + 'px;border-radius:50%;box-sizing:border-box;transform:translate(' + (tu.x - R) + 'px,' + (tu.y - R) + 'px);border:1px dashed rgba(143,233,255,0.6);pointer-events:none;z-index:6');
    tu.zap = { R: R, t0: t, el: el, hit: false, fired: false };
  }
  bsTurretFxStep(tu, t) {
    // Run a turret's laser / zap: warning 450ms, then live 300ms (one hit), then gone.
    const hurt = (dx, dy, by) => { if (this._driving || t < (this._invulnUntil || 0)) return; this.hurtPlayerShot({ dmg: tu.dmg, dx: dx, dy: dy, by: by }, t); };
    const px = this.player.px + 16, py = this.player.py + 16;
    const L = tu.laser;
    if (L) {
      const e = t - L.t0;
      if (e >= 750) { if (L.el && L.el.parentNode) L.el.parentNode.removeChild(L.el); tu.laser = null; }
      else if (e >= 450) {
        if (!L.fired) { L.fired = true; this.sfx('zap'); if (L.el) { L.el.style.height = '6px'; L.el.style.transform = 'translate(' + tu.x + 'px,' + (tu.y - 3) + 'px) rotate(' + L.ang + 'rad)'; L.el.style.background = 'linear-gradient(#fff,#ff3b5c,#fff)'; L.el.style.boxShadow = '0 0 10px #ff3b5c,0 0 22px #ff3b5c'; } }
        if (!L.hit) {
          const ux = Math.cos(L.ang), uy = Math.sin(L.ang), along = Math.max(0, Math.min(L.L, (px - tu.x) * ux + (py - tu.y) * uy));
          if (Math.hypot(px - (tu.x + ux * along), py - (tu.y + uy * along)) < 14) { L.hit = true; hurt(ux, uy, 'laser'); }
        }
      }
    }
    const Z = tu.zap;
    if (Z) {
      const e = t - Z.t0;
      if (e >= 750) { if (Z.el && Z.el.parentNode) Z.el.parentNode.removeChild(Z.el); tu.zap = null; }
      else if (e >= 450) {
        if (!Z.fired) { Z.fired = true; this.sfx('zap'); if (Z.el) { Z.el.style.border = '2px solid #8fe9ff'; Z.el.style.background = 'radial-gradient(circle,rgba(143,233,255,0.30),rgba(55,208,255,0.08) 68%,transparent 70%)'; Z.el.style.boxShadow = '0 0 14px #37d0ff,inset 0 0 18px rgba(143,233,255,0.6)'; } }
        if (Z.el) Z.el.style.opacity = String(0.55 + Math.random() * 0.45);
        if (!Z.hit) { const d = Math.hypot(px - tu.x, py - tu.y); if (d < Z.R) { Z.hit = true; const l = d || 1; hurt((px - tu.x) / l, (py - tu.y) / l, 'zap field'); } }
      } else if (Z.el) Z.el.style.opacity = (Math.floor(e / 90) % 2) ? '0.35' : '0.9';
    }
  }
  bsHitTurret(x, y, r, dmg, t, src) {
    // Player damage at (x, y) within r: breakable turrets (HEALTH set) lose health; 0 = destroyed.
    let any = false;
    (this.runTurrets || []).forEach((tu, i) => {
      if (tu.dead || !(tu.hp > 0)) return;
      if (src && src.turSet && src.turSet.has(i)) return;
      if (Math.hypot(tu.x - x, tu.y - y) >= r + 14) return;
      any = true;
      if (src) (src.turSet = src.turSet || new Set()).add(i);
      tu.hp = Math.max(0, tu.hp - Math.max(0.25, Number(dmg) || 1));
      const el = this.turretEls && this.turretEls[i];
      if (el) { el.style.filter = 'brightness(2.4)'; setTimeout(() => { if (el) el.style.filter = ''; }, 90); }
      this.bsLootPop(tu.cx, tu.cy, '-' + (Math.round((Number(dmg) || 1) * 100) / 100), '#ff8a5c');
      this.sfx('hit');
      if (tu.hp <= 0) {
        tu.dead = true;
        if (el) el.style.display = 'none';
        [tu.laser, tu.zap].forEach(o => { if (o && o.el && o.el.parentNode) o.el.parentNode.removeChild(o.el); });
        tu.laser = null; tu.zap = null;
        if (this.missileBurst) this.missileBurst(tu.x - 10, tu.y - 3);
        this.sfx('defeat');
        this.log('Turret destroyed! \u2738', '#ff8a5c');
        this.fireEvent('turret_destroyed');
      }
    });
    return any;
  }
  bsTurretUiEl() {
    // Map > Turret brush: SHOT TYPE + HEALTH.
    const h = React.createElement, s = this.state, cur = s.turShot || 'ball', hp = s.turHp || 0;
    const def = this.BS_TUR_SHOTS.find(x => x[0] === cur) || this.BS_TUR_SHOTS[0];
    return h('div', { style: { marginTop: '10px' } },
      h('div', { style: { fontSize: '8px', letterSpacing: '2px', color: '#ff8a5c', marginBottom: '7px' } }, 'TURRET \u00b7 SHOT TYPE'),
      h('div', { style: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '5px' } }, this.BS_TUR_SHOTS.map(([k, l, tip]) => {
        const sel = k === cur;
        return h('button', { key: k, title: tip, onClick: () => { this.setState({ turShot: k, brushKind: 'turret' }); this.log('Turret shot \u2192 ' + l, '#ff8a5c'); },
          style: { padding: '7px 2px', borderRadius: '4px', border: '1px solid ' + (sel ? '#ff8a5c' : '#2b3150'), background: sel ? 'rgba(255,138,92,0.16)' : '#20243b', color: sel ? '#ffd0bd' : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l);
      })),
      h('div', { style: { fontSize: '8px', color: '#7a7f9c', margin: '6px 0 2px', lineHeight: 1.5 } }, def[2]),
      h('div', { style: { display: 'flex', alignItems: 'center', gap: '10px', padding: '8px 0 2px' } },
        h('span', { style: { fontSize: '9px', color: '#8f93af', flex: '0 0 auto', minWidth: '52px' } }, 'Health'),
        h('input', { type: 'range', min: 0, max: 20, step: 1, value: hp, onChange: e => this.setState({ turHp: Number(e.target.value) || 0, brushKind: 'turret' }), style: { flex: 1, accentColor: '#ff8a5c', cursor: 'pointer' } }),
        h('span', { style: { fontSize: '9px', color: '#ffd0bd', flex: '0 0 auto', minWidth: '44px', textAlign: 'right' } }, hp ? (hp + ' hits') : '\u221e')),
      h('div', { style: { fontSize: '8px', color: '#7a7f9c', lineHeight: 1.5 } }, hp ? 'Arrows, bullets, spells, melee and bombs wear it down; at 0 it blows up (back next visit).' : '\u221e = can\u2019t be destroyed. Slide right to make it breakable.'));
  }
  stepTurrets(dt, t) {"""

SELF_TEST = r"""      // Build 196: spread fires 3 shots; a breakable turret dies at 0 health.
      {
        const keep = { tu: this.runTurrets, fs: this.foeShots, fx: this.fxEl, els: this.turretEls, ev: this.fireEvent, pop: this.bsLootPop };
        let r = [];
        try {
          this.fxEl = document.createElement('div'); this.foeShots = []; this.turretEls = []; this.fireEvent = () => {}; this.bsLootPop = () => {};
          const tu = { cx: 3, cy: 3, x: 112, y: 112, dmg: 1, range: 180, shot: 'spread', hp: 2 };
          this.runTurrets = [tu];
          this.bsTurretFire(tu, 0, 0); r.push(this.foeShots.length === 3);
          this.bsHitTurret(112, 112, 6, 1, 0); r.push(tu.hp === 1 && !tu.dead);
          this.bsHitTurret(112, 112, 6, 1, 0); r.push(tu.dead === true);
          const solid = { cx: 5, cy: 5, x: 176, y: 176, dmg: 1, range: 180, hp: 0 }; this.runTurrets = [solid];
          r.push(this.bsHitTurret(176, 176, 6, 5, 0) === false);
        } finally { this.clearArrows(); this.runTurrets = keep.tu; this.foeShots = keep.fs; this.fxEl = keep.fx; this.turretEls = keep.els; this.fireEvent = keep.ev; this.bsLootPop = keep.pop; }
        ok('turrets: SPREAD fires 3; HEALTH turret breaks at 0; infinite one cannot be hurt', JSON.stringify(r) === '[true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.88', color: '#ff8a5c', rows: [
          ['Turret shot types', 'Map \u203a Turret \u203a SHOT TYPE: FIREBALL, BULLET, SPREAD, HOMING, LASER (warning line, then a beam) and ZAP FIELD (a ring that flickers, then electrocutes).'],
          ['Breakable turrets', 'Turret HEALTH: \u221e (can\u2019t be destroyed) or 1\u201320 hits. Arrows, bullets, spells, melee and bombs wear it down; at 0 it blows up. Logic WHEN: A turret is destroyed.']
        ] },
"""

PATCHES = [
    ("  stepTurrets(dt, t) {", CODE),
    # Placement carries shot + health.
    ("if (type === 'turret') extra = { range: this.state.turRange || 180, dmg: this.state.turDmg || 1, aim: this.state.turAim || 'track', rate: this.state.turRate || 1.2 };",
     "if (type === 'turret') extra = { range: this.state.turRange || 180, dmg: this.state.turDmg || 1, aim: this.state.turAim || 'track', rate: this.state.turRate || 1.2, shot: this.state.turShot || 'ball', hp: this.state.turHp || 0 };"),
    # Stepping: dead turrets do nothing; laser / zap run; fire by type (not while a beam / field is up).
    ("    this.runTurrets.forEach((tu, i) => {\n      const dx = px - tu.x, dy = py - tu.y;",
     "    this.runTurrets.forEach((tu, i) => {\n      if (tu.dead) return;\n      if (tu.laser || tu.zap) this.bsTurretFxStep(tu, t);\n      const dx = px - tu.x, dy = py - tu.y;"),
    ("""      tu.cd -= dt;
      if (tu.cd <= 0 && dist <= tu.range && !this._driving) {
        tu.cd = 1 / (tu.rate || 1);
        this.fireTurret(tu, barrelAng, t);
      }""", """      tu.cd -= dt;
      if (tu.cd <= 0 && dist <= tu.range && !this._driving && !tu.laser && !tu.zap) {
        tu.cd = 1 / (tu.rate || 1);
        this.bsTurretFire(tu, barrelAng, t);
      }"""),
    # fireTurret options: speed, look, homing, quiet.
    ("  fireTurret(tu, ang, t) {\n    if (!this.fxEl) return;\n    const speed = 250;",
     "  fireTurret(tu, ang, t, opt) {\n    if (!this.fxEl) return;\n    const speed = (opt && opt.speed) || 250;"),
    ("    this.fxEl.appendChild(node);\n    const bx = tu.x - 6 + Math.cos(ang) * 15",
     "    if (opt && opt.css && !_bu) node.style.cssText = opt.css;\n    this.fxEl.appendChild(node);\n    const bx = tu.x - 6 + Math.cos(ang) * 15"),
    ("const shot = { node: node, x: bx, y: by, dx: Math.cos(ang) * speed, dy: Math.sin(ang) * speed, dmg: tu.dmg, life: 3.4 };\n",
     "const shot = { node: node, x: bx, y: by, dx: Math.cos(ang) * speed, dy: Math.sin(ang) * speed, dmg: tu.dmg, life: 3.4 };\n    if (opt && opt.home) { shot.home = true; shot.spd = speed; shot.life = 4.5; }\n"),
    # Homing shots steer toward the hero.
    ("      s.x += s.dx * dt; s.y += s.dy * dt; s.life -= dt;\n      const cx = Math.floor((s.x + 6) / 32), cy = Math.floor((s.y + 6) / 32);\n",
     "      if (s.home && this.player) {\n"
     "        const a0 = Math.atan2(s.dy, s.dx), a1 = Math.atan2((this.player.py + 16) - (s.y + 6), (this.player.px + 16) - (s.x + 6));\n"
     "        let da = a1 - a0; while (da > Math.PI) da -= 2 * Math.PI; while (da < -Math.PI) da += 2 * Math.PI;\n"
     "        const na = a0 + Math.max(-2.2 * dt, Math.min(2.2 * dt, da)); s.dx = Math.cos(na) * s.spd; s.dy = Math.sin(na) * s.spd;\n"
     "      }\n"
     "      s.x += s.dx * dt; s.y += s.dy * dt; s.life -= dt;\n      const cx = Math.floor((s.x + 6) / 32), cy = Math.floor((s.y + 6) / 32);\n"),
    # Player damage reaches breakable turrets: arrows / bullets / spells, melee, bombs.
    ("      const off = ar.x < -24 || ar.x > this.state.cols * 32 + 24 || ar.y < -24 || ar.y > this.state.rows * 32 + 24;\n",
     "      if (!ar.foe && !ar.back && !(hitEnemy && !ar.pierce) && this.bsHitTurret(ar.x + 10, ar.y + 3, 6, ar.dmg, t, ar)) hitEnemy = true;\n"
     "      const off = ar.x < -24 || ar.x > this.state.cols * 32 + 24 || ar.y < -24 || ar.y > this.state.rows * 32 + 24;\n"),
    ("    if (hit) this.log(weap.name + ' hit ' + hit + ' slime' + (hit > 1 ? 's' : '') + '!', weap.accent);",
     "    if (this.bsHitTurret(this.player.px + 16, this.player.py + 16, weap.range, weap.dmg + atkBonus, t)) hit++;\n"
     "    if (hit) this.log(weap.name + ' hit ' + hit + ' slime' + (hit > 1 ? 's' : '') + '!', weap.accent);"),
    ("    const bx = bm.px + 16, by = bm.py + 16, R = 52;\n", "    const bx = bm.px + 16, by = bm.py + 16, R = 52;\n    this.bsHitTurret(bx, by, R, 3, t);\n"),
    # Laser / zap visuals go with the other shots.
    ("    (this.foeShots || []).forEach(a => { if (a.node && a.node.parentNode) a.node.parentNode.removeChild(a.node); });\n    this.foeShots = [];\n  }",
     "    (this.foeShots || []).forEach(a => { if (a.node && a.node.parentNode) a.node.parentNode.removeChild(a.node); });\n    this.foeShots = [];\n"
     "    (this._turFx || []).forEach(el => { if (el && el.parentNode) el.parentNode.removeChild(el); });\n    this._turFx = [];\n"
     "    (this.runTurrets || []).forEach(tu => { tu.laser = null; tu.zap = null; });\n  }"),
    # Logic WHEN.
    ("{ id:'defeat_boss', label:'Defeat the boss', g:'COMBAT' },", "{ id:'defeat_boss', label:'Defeat the boss', g:'COMBAT' },\n    { id:'turret_destroyed', label:'A turret is destroyed', g:'COMBAT' },"),
    # Inspector.
    ("                  <sc-for list=\"{{ turAimOptions }}\" as=\"ta\" hint-placeholder-count=\"6\">\n                    <button onclick=\"{{ ta.onClick }}\" style=\"{{ ta.style }}\">{{ ta.label }}</button>\n                  </sc-for>\n                </div>\n",
     "                  <sc-for list=\"{{ turAimOptions }}\" as=\"ta\" hint-placeholder-count=\"6\">\n                    <button onclick=\"{{ ta.onClick }}\" style=\"{{ ta.style }}\">{{ ta.label }}</button>\n                  </sc-for>\n                </div>\n                {{ turShotEl }}\n"),
    ("      turRange: s.turRange || 180,\n", "      turShotEl: this.bsMenuSafe('turret shot', () => this.bsTurretUiEl()),\n      turRange: s.turRange || 180,\n"),
    # Manual: Hazards row.
    ("Turret shoots at the player.'],\n", "Turret shoots at the player \\u2014 SHOT TYPE: fireball, bullet, spread, homing, laser or zap field; HEALTH \\u221e or 1\\u201320 hits (breakable).'],\n"),
]

MULTI = [
    ("rate: e.rate || 1.2, cd: 0.3 + Math.random() * 0.6, ang: Math.random() * 6.28 }));",
     "rate: e.rate || 1.2, cd: 0.3 + Math.random() * 0.6, ang: Math.random() * 6.28, shot: e.shot || 'ball', hp: Number(e.hp) || 0, maxHp: Number(e.hp) || 0 }));", 3),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 196 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.87'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.87'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 195 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 196 bundle")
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
