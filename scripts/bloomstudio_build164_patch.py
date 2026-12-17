"""Patch the spiralside.com BloomStudio bundle from build 163 to build 164: shots in water + weapon tuning.

  The bug: every shot (arrows, bullets, beams, missiles, enemy shots) treated water as a wall, so
  firing while swimming did nothing - the shot died the moment it spawned.

  The fix + new weapon settings (Tool 03 Actor > Player > WEAPON, under Damage / Knockback):
  * UNDERWATER (shots + throws): how far a shot travels through water, as a % of its normal range.
    Default 60%. 0 = stops at water (the old behaviour). Enemy shots use 60%.
  * FIRE RATE (every weapon): time between attacks, shown as attacks per second.
  * REACH (melee): how far a swing hits.
  * SHOT SPEED and RANGE (bow, guns, beam, missile).
  * THROW (melee): OFF / THROW (flies out, stops at the first foe) / RETURN (boomerang: passes
    through foes, comes back to you; one out at a time) + THROW RANGE and THROW SPEED. Uses the
    weapon's own sprite skin if it has one.
  All of it saves per weapon in weaponTune (already in the project file). Untouched weapons play as before,
  except shots now cross water.
  * Self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build164_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.55", "2.10.56"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "163", "164"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# weapDef now applies every tuning key, not just damage.
OLD_WEAPDEF = """  weapDef(id) {
    const w = this.WEAPONS[id] || this.WEAPONS.sword;
    const tn = (this.state.weaponTune || {})[id];
    if (!tn || tn.dmg == null) return w;
    return Object.assign({}, w, { dmg: Math.max(1, Math.min(100, Number(tn.dmg) || w.dmg)) });
  }"""
NEW_WEAPDEF = r"""  weapDef(id) {
    // Build 164: damage, fire rate, reach, shot speed and throw settings all come from weaponTune.
    const w = this.WEAPONS[id] || this.WEAPONS.sword;
    const tn = (this.state.weaponTune || {})[id];
    if (!tn) return w;
    const o = Object.assign({}, w);
    const num = (v, lo, hi, d) => { const n = Number(v); return isFinite(n) ? Math.max(lo, Math.min(hi, n)) : d; };
    if (tn.dmg != null) o.dmg = Math.max(1, Math.min(100, Number(tn.dmg) || w.dmg));
    if (tn.cd != null) o.cd = num(tn.cd, 40, 3000, w.cd);
    if (tn.range != null && !w.ranged && !w.hook) o.range = num(tn.range, 16, 240, w.range);
    if (tn.speed != null && w.ranged) o.speed = num(tn.speed, 80, 2000, w.speed || 400);
    if (tn.throwMode && !w.ranged && !w.hook) o.throwMode = tn.throwMode;
    o.trange = num(tn.trange == null ? 192 : tn.trange, 64, 1000, 192);
    o.tspeed = num(tn.tspeed == null ? 420 : tn.tspeed, 120, 1400, 420);
    return o;
  }
  // ---- Shots in water + throwable melee (build 164) ----
  _bsShotWater(ar, cx, cy, dt) {
    // First look at a shot: apply its RANGE tune and remember its UNDERWATER %.
    // Then: null = not water (normal wall test), 'water' = keep flying (range drains faster), 'wall' = stop.
    if (ar._tn === undefined) {
      ar._tn = 1;
      const tn = (ar.foe || !ar.weaponId) ? {} : ((this.state.weaponTune || {})[ar.weaponId] || {});
      if (!ar.thrown && tn.prange != null) { const sp = Math.hypot(ar.dx, ar.dy) || 1; ar.life = Math.max(64, Math.min(2000, Number(tn.prange) || 64)) / sp; }
      ar.uw = tn.uw == null ? 60 : Math.max(0, Math.min(100, Number(tn.uw) || 0));
    }
    const cols = this.state.cols;
    if (cx < 0 || cy < 0 || cx >= cols || cy >= this.state.rows) return null;
    const v = (this.state.mapTiles || [])[cy * cols + cx];
    if (v !== 2 || (this.state.tileSolid || [])[2] === 'solid') return null;
    if (ar.uw <= 0) return 'wall';
    if (ar.uw < 100) ar.life -= dt * (100 / ar.uw - 1);
    return 'water';
  }
  bsShotRange(id) {
    // The RANGE a shot travels in px: the tune, or speed x the weapon's built-in flight time.
    const tn = (this.state.weaponTune || {})[id] || {}, w = this.weapDef(id);
    if (tn.prange != null) return Math.max(64, Math.min(2000, Number(tn.prange) || 64));
    const life = id === 'bow' ? 2.4 : id === 'missile' ? 2.2 : w.pierce ? 1.6 : 1.1;
    return Math.round((w.speed || 400) * life);
  }
  bsThrowWeapon(t, weap, atkBonus) {
    // Throw the held melee weapon along the aim. RETURN comes back like a boomerang.
    if (!this.fxEl) return;
    const id = this.state.weaponId, ret = weap.throwMode === 'return';
    if (ret && (this.arrows || []).some(a => a.thrown && a.ret)) { this.log(weap.name + ' is still out \u2014 wait for it to come back.', '#8a8fac'); return; }
    let ax = this._lastDx || 0, ay = this._lastDy || 0;
    if (!ax && !ay) { ax = this.player.facing || 1; ay = 0; }
    const al = Math.hypot(ax, ay) || 1; ax /= al; ay /= al;
    const spd = weap.tspeed || 420, range = weap.trange || 192;
    const skin = this.weaponSkinURL(id, '');
    const node = document.createElement('div');
    node.style.cssText = skin
      ? ('position:absolute;left:0;top:0;width:22px;height:22px;background-image:url(' + skin + ');background-size:100% 100%;image-rendering:pixelated;pointer-events:none;z-index:5')
      : ('position:absolute;left:0;top:0;width:18px;height:18px;background:linear-gradient(135deg,#fff,' + weap.color + ' 45%,' + weap.accent + ');clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%);filter:drop-shadow(0 0 5px ' + weap.accent + ');pointer-events:none;z-index:5');
    this.fxEl.appendChild(node);
    const bx = this.player.px + 6 + ax * 8, by = this.player.py + 6 + ay * 8;
    const ar = { node: node, x: bx, y: by, dx: ax * spd, dy: ay * spd, dmg: weap.dmg + (atkBonus || 0), weaponId: id,
      thrown: true, ret: ret, spd: spd, pierce: ret, hitSet: null, ang: 0, life: range / spd };
    node.style.transform = 'translate(' + bx + 'px,' + by + 'px)';
    (this.arrows = this.arrows || []).push(ar);
    this.weaponFx(this.player.px + 16 + ax * 14, this.player.py + 16 + ay * 14, id, 'swing', 26);
    this.playWeaponSfx(id, 'shot', null);
    this.log('Threw the ' + weap.name + (ret ? ' \u21ba' : '') + '!', weap.accent);
  }
  _bsThrowStep(ar, dt) {
    // Spin a thrown weapon; on its way back, steer at the hero. True = caught (remove it).
    ar.ang = (ar.ang || 0) + dt * 15;
    if (!ar.back) return false;
    const dx = (this.player.px + 16) - (ar.x + 10), dy = (this.player.py + 16) - (ar.y + 10), L = Math.hypot(dx, dy) || 1;
    if (L < 22) return true;
    ar.dx = dx / L * ar.spd; ar.dy = dy / L * ar.spd;
    return false;
  }
  bsWeapTuneEl() {
    // The extra weapon sliders under Damage / Knockback, shaped to the weapon's kind.
    const h = React.createElement, s = this.state, id = s.weaponId || 'sword';
    const base = this.WEAPONS[id] || this.WEAPONS.sword, w = this.weapDef(id), tn = (s.weaponTune || {})[id] || {};
    const set = (k, v) => this.setWeaponTune(id, k, v);
    const rev = (on) => ({ width: '22px', height: '22px', flex: '0 0 22px', display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 0,
      border: '1px solid ' + (on ? '#f8d66d' : '#2b3150'), borderRadius: '3px', background: '#141829', color: on ? '#f8d66d' : '#5b6079', fontSize: '10px', cursor: 'pointer', fontFamily: 'inherit' });
    const row = (k, label, min, max, step, val, fmt, help) => h('div', { key: k, title: help, style: { display: 'flex', alignItems: 'center', gap: '7px', marginBottom: '6px' } },
      h('span', { style: { fontSize: '10px', color: '#8f93af', flex: '0 0 62px' } }, label),
      h('input', { type: 'range', min: min, max: max, step: step, value: val, onChange: (e) => set(k, Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#f8d66d' } }),
      h('span', { style: { fontSize: '10px', color: tn[k] != null ? '#ffe07a' : '#8f93af', flex: '0 0 62px', textAlign: 'right' } }, fmt(val)),
      h('button', { onClick: () => set(k, null), title: 'Back to the default', style: rev(tn[k] != null) }, '\u21ba'));
    const px = (v) => v + 'px';
    const uwRow = () => row('uw', 'Underwater', 0, 100, 5, tn.uw == null ? 60 : Number(tn.uw), (v) => v ? v + '% range' : 'STOPS',
      'How far it travels through water, as a share of its normal range. 0 = it stops at water.');
    const out = [h('div', { key: 'hd', style: { fontSize: '8px', letterSpacing: '2px', color: '#f8d66d', margin: '4px 0 8px' } }, 'MORE TUNING')];
    out.push(row('cd', 'Fire rate', 40, 2000, 10, w.cd, (v) => (1000 / v).toFixed(1) + '/s', 'Time between attacks. Slide left for faster.'));
    if (base.ranged) {
      out.push(row('speed', 'Shot speed', 100, 1600, 20, w.speed || 400, (v) => v + 'px/s', 'How fast the shot flies.'));
      out.push(row('prange', 'Range', 64, 2000, 16, this.bsShotRange(id), px, 'How far the shot goes before it fades.'));
      out.push(uwRow());
    } else if (!base.hook) {
      out.push(row('range', 'Reach', 16, 200, 2, w.range, px, 'How far a swing hits.'));
      const mode = w.throwMode || 'off';
      out.push(h('div', { key: 'thl', style: { fontSize: '8px', letterSpacing: '1px', color: '#5b6079', margin: '8px 0 6px' } }, 'THROW'));
      out.push(h('div', { key: 'thp', style: { display: 'grid', gridTemplateColumns: 'repeat(3,1fr)', gap: '6px', marginBottom: '8px' } },
        [['off', 'OFF', 'Swing it like normal.'], ['throw', 'THROW', 'Attack throws it. It stops at the first foe.'], ['return', 'RETURN', 'Boomerang: flies through foes and comes back to you.']].map(([m, l, hp]) => {
          const sel = mode === m;
          return h('button', { key: m, title: hp, onClick: () => set('throwMode', m === 'off' ? null : m), style: { padding: '7px 3px', borderRadius: '4px', border: '1px solid ' + (sel ? '#f8d66d' : '#2b3150'),
            background: sel ? 'rgba(248,214,109,0.12)' : '#181c30', color: sel ? '#ffe07a' : '#8f93af', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, l);
        })));
      if (mode !== 'off') {
        out.push(row('trange', 'Throw range', 64, 800, 16, w.trange, px, 'How far it flies.'));
        out.push(row('tspeed', 'Throw speed', 120, 1200, 20, w.tspeed, (v) => v + 'px/s', 'How fast it flies.'));
        out.push(uwRow());
      }
    }
    return h('div', { style: { margin: '6px 0 8px' } }, out);
  }"""

# Self-test checks (window.bloomHudTest()).
SELF_TEST = r"""      // Build 164: weapon tuning applies; shots cross water by UNDERWATER %, 0 stops them; editor renders.
      {
        const keep = { wt: this.state.weaponTune, t: this.state.mapTiles, c: this.state.cols, r: this.state.rows, wi: this.state.weaponId };
        const r = [];
        try {
          this.state.weaponTune = { sword: { cd: 100, range: 90, throwMode: 'return' }, pistol: { speed: 900, uw: 0 }, bow: { uw: 50, prange: 400 } };
          const sw = this.weapDef('sword'), pi = this.weapDef('pistol');
          r.push(sw.cd === 100 && sw.range === 90 && sw.throwMode === 'return', pi.speed === 900);
          this.state.mapTiles = [2, 1]; this.state.cols = 2; this.state.rows = 1;
          r.push(this._bsShotWater({ weaponId: 'pistol', dx: 900, dy: 0, life: 1 }, 0, 0, 0.1));
          const a2 = { weaponId: 'bow', dx: 400, dy: 0, life: 9 };
          r.push(this._bsShotWater(a2, 0, 0, 0.1), Math.round(a2.life * 100));
          r.push(this._bsShotWater({ foe: true, dx: 250, dy: 0, life: 3 }, 1, 0, 0.1));
          this.state.weaponId = 'sword';
          let el = null; try { el = this.bsWeapTuneEl(); } catch (e) { el = null; }
          r.push(!!el);
        } finally { this.state.weaponTune = keep.wt; this.state.mapTiles = keep.t; this.state.cols = keep.c; this.state.rows = keep.r; this.state.weaponId = keep.wi; }
        ok('weapons: tune applies, UNDERWATER 0 stops / 50% drains range, land is normal, editor renders',
          JSON.stringify(r) === '[true,true,"wall","water",90,null,true]', r);
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.56', color: '#f8d66d', rows: [
          ['Shots work in water', 'Arrows, bullets, beams, missiles and enemy shots now travel through water instead of dying in it. Each weapon has an UNDERWATER setting: how far it goes in water (0 = stops at water).'],
          ['Weapon tuning', 'Tool 03 Actor \u203a Player \u203a WEAPON \u203a MORE TUNING: FIRE RATE for every weapon, REACH for melee, SHOT SPEED and RANGE for bows and guns.'],
          ['Throwable melee', 'Any melee weapon can be thrown: THROW (stops at the first foe) or RETURN (boomerang through foes, back to you), with THROW RANGE and SPEED. Uses the weapon\u2019s sprite skin if it has one.']
        ] },
"""

# (old, new) one-for-one patches in the app document.
PATCHES = [
    (OLD_WEAPDEF, NEW_WEAPDEF),
    # Melee weapons set to THROW / RETURN throw instead of swinging.
    ("    let hit = 0;\n    (this.runEnemies || []).forEach((en, idx) => {",
     "    if (weap.throwMode === 'throw' || weap.throwMode === 'return') { this.bsThrowWeapon(t, weap, atkBonus); return; }\n"
     "    let hit = 0;\n    (this.runEnemies || []).forEach((en, idx) => {"),
    # Player shots: spin / steer thrown weapons, and let water through by UNDERWATER %.
    ("      ar.x += ar.dx * dt; ar.y += ar.dy * dt; ar.life -= dt;\n      const cx = Math.floor((ar.x + 10) / 32), cy = Math.floor((ar.y + 3) / 32);\n      const hitWall = this.solidAt(cx, cy);",
     "      ar.x += ar.dx * dt; ar.y += ar.dy * dt; ar.life -= dt;\n"
     "      if (ar.thrown && this._bsThrowStep(ar, dt)) { if (ar.node && ar.node.parentNode) ar.node.parentNode.removeChild(ar.node); continue; }\n"
     "      const cx = Math.floor((ar.x + 10) / 32), cy = Math.floor((ar.y + 3) / 32);\n"
     "      const _wt = this._bsShotWater(ar, cx, cy, dt);\n"
     "      const hitWall = !ar.back && (_wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy)));"),
    # RETURN throws turn round at the end of the out-leg (or a wall) instead of stopping.
    ("      const stop = ar.life <= 0 || hitWall || off || hitSwitch || (hitEnemy && !ar.pierce);",
     "      let stop = ar.life <= 0 || hitWall || off || hitSwitch || (hitEnemy && !ar.pierce);\n"
     "      if (stop && ar.ret && !ar.back) { if (hitWall) this.weaponFx(ar.x + 10, ar.y + 3, ar.weaponId, 'hit', 26); ar.back = true; ar.life = 4; ar.hitSet = null; stop = false; }"),
    # Enemy shots cross water too (60%).
    ("      const cx = Math.floor((s.x + 6) / 32), cy = Math.floor((s.y + 6) / 32);\n      const hitWall = this.solidAt(cx, cy);",
     "      const cx = Math.floor((s.x + 6) / 32), cy = Math.floor((s.y + 6) / 32);\n"
     "      const _wt = this._bsShotWater(s, cx, cy, dt);\n"
     "      const hitWall = _wt === 'wall' || (_wt !== 'water' && this.solidAt(cx, cy));"),
    # Missile fire rate follows its tune.
    ("    this._missileCd = t + 520;", "    this._missileCd = t + (this.weapDef('missile').cd || 520);"),
    # Inspector: the new sliders sit under Damage / Knockback.
    ("      onWeapKbRevert:", "      weapMoreEl: s.actorIndex === 0 ? this.bsMenuSafe('weapon tune', () => this.bsWeapTuneEl()) : null,\n      onWeapKbRevert:"),
    ('{{ weapTuneHint }}</div>', '{{ weapTuneHint }}</div>\n                {{ weapMoreEl }}'),
]


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 164 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.55'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.55'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 163 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 164 bundle")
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
