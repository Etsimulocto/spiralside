"""Patch the spiralside.com BloomStudio bundle from build 183 to build 184: pets use things + can take damage.

  Before: the pet could not climb ladders, ride teleports, flip gate switches or (in sidescroll) push
  blocks - those only ever checked the hero - and nothing could hurt it.

  Pet Builder (Actor > Pet) gets two new sections:
  * CAN USE (all ON by default): LADDERS (climb up / down; a following pet climbs toward the hero),
    TELEPORTS (rides pads in the same room; respects ENTRY / EXIT), SWITCHES (stepping on a Gate
    Switch flips it), PUSH BLOCKS (top-down and sidescroll).
  * HEALTH: TAKES DAMAGE (OFF by default, so existing pets are unchanged) + HP. When on, enemies,
    enemy shots, spikes, lava and kill tiles hurt it; it blinks for a second after a hit. At 0 HP it
    is knocked out for 4 seconds (faded, enemies ignore it), then comes back next to the hero, healed.
  * Self-test check.

Usage (Git Bash):
  python scripts/bloomstudio_build184_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.75", "2.10.76"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "183", "184"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

CODE = r"""  // ---- Pets use things + take damage (build 184) ----
  bsPetName() { return this.state.petName || this.bsPetType(); }
  _bsPetLadder(dt, dx, dy, jump) {
    // Ladder climbing for the pet. Runs inside the pet's physics swap (this.player is the pet,
    // this._onLadder / _vy / _jHeld are the pet's). True = it is climbing this frame.
    const up = dy < -0.4, down = dy > 0.4, L = this.runLadders || [];
    const cxL = Math.floor((this.player.px + 16) / 32), cyL = Math.floor((this.player.py + 16) / 32);
    const onLad = L.some(l => l.cx === cxL && l.cy === cyL), ladBelow = L.some(l => l.cx === cxL && l.cy === cyL + 1);
    if (!this._onLadder && ((onLad && (up || down)) || (ladBelow && down && this.solidBelow()))) {
      this._onLadder = true; this._vy = 0; this._jumping = false;
      if (!onLad && ladBelow) this.player.py += 6;
    }
    if (!this._onLadder) return false;
    const jumpOff = jump && !this._jHeld; this._jHeld = jump;
    if (!(onLad || ladBelow) || jumpOff) {
      this._onLadder = false;
      if (jumpOff) { this._vy = -480 * 0.85; this._jumping = true; } else if (up) this._vy = -260;
      return false;
    }
    if (dx) this.moveAxisX(dx * 70 * dt);
    this.player.px += ((cxL * 32) - this.player.px) * Math.min(1, 8 * dt);
    if (up || down) this.moveAxisY((up ? -105 : 105) * dt);
    this._vy = 0;
    if (down && this.solidBelow() && !ladBelow) this._onLadder = false;
    return true;
  }
  _bsPetTele(t) {
    // The pet rides teleport pads in this room (ENTRY / EXIT respected). One ride per pad visit.
    const p = this.pet; if (!p || !this.runTeles || !this.runTeles.length || t < (this._petTeleCd || 0)) return;
    const cx = Math.floor((p.px + 16) / 32), cy = Math.floor((p.py + 16) / 32);
    const pad = this.runTeles.find(tp => tp.cx === cx && tp.cy === cy);
    if (!pad) { this._petTeleOn = null; return; }
    if (this._petTeleOn === pad || pad.way === 'out') { this._petTeleOn = pad; return; }
    const chain = this.runTeles.filter(tp => (tp.ch || 0) === (pad.ch || 0));
    let dest = null;
    for (let k = 1; k < chain.length && !dest; k++) { const c2 = chain[(chain.indexOf(pad) + k) % chain.length]; if (c2.way !== 'in') dest = c2; }
    if (!dest) { this._petTeleOn = pad; return; }
    p.px = dest.cx * 32; p.py = dest.cy * 32; this._petTeleOn = dest; this._petTeleCd = t + 400;
    const F = this._petPhys; if (F) { F._vy = 0; F._onLadder = false; }
    this.sfx('zap');
    this.log(this.bsPetName() + ' teleported \u29bf', '#37d0ff');
  }
  _bsPetSwitch() {
    // Stepping on a Gate Switch flips it (once per step, like the hero).
    const p = this.pet; if (!p) return;
    const sw = this.gateSwitchAt(Math.floor((p.px + 16) / 32), Math.floor((p.py + 16) / 32));
    if (sw && this._petOnSw !== sw) { this._petOnSw = sw; this.flipGateSwitch(sw, 'pet'); }
    else if (!sw) this._petOnSw = null;
  }
  _bsPetKO(t) {
    // Knocked out: skip the pet's turn until it recovers, then bring it back to the hero, healed.
    const p = this.pet; if (!p || !p.ko) return false;
    if (t < p.ko) { if (this.petEl) this.petEl.style.opacity = '0.25'; return true; }
    p.ko = 0; p.hp = this.bsPetCfg().hp; p.inv = t + 1500;
    if (this.petEl) this.petEl.style.opacity = '1';
    this.recallPet();
    this.log(this.bsPetName() + ' is back on its feet \u2665', '#59e391');
    return false;
  }
  _bsPetHurtHit(t, PC) {
    // TAKES DAMAGE: enemies, enemy shots, spikes, lava and kill tiles hurt the pet.
    const p = this.pet; if (!p) return;
    if (!PC.hurt) { p.hp = null; if (this.petEl && this.petEl.style.opacity !== '1') this.petEl.style.opacity = '1'; return; }
    if (p.hp == null) p.hp = PC.hp;
    if (t < (p.inv || 0)) { if (this.petEl) this.petEl.style.opacity = Math.floor(t / 90) % 2 ? '0.35' : '1'; return; }
    if (this.petEl && this.petEl.style.opacity !== '1') this.petEl.style.opacity = '1';
    const cx = Math.floor((p.px + 16) / 32), cy = Math.floor((p.py + 16) / 32);
    let dmg = 0, why = '';
    const en = (this.runEnemies || []).find(e => e && !e.dead && !e.hidden && Math.hypot(e.px - p.px, e.py - p.py) < 24);
    if (en) { dmg = Number(en.dmg) || 1; why = 'hit by ' + (en.name || en.ename || 'an enemy'); }
    if (!dmg) { const sh = (this.foeShots || []).find(s => s && s.life > 0 && Math.hypot((s.x + 6) - (p.px + 16), (s.y + 6) - (p.py + 16)) < 14); if (sh) { dmg = Number(sh.dmg) || 1; why = 'shot'; sh.life = 0; } }
    if (!dmg && (this.runSpikes || []).some(s => s.cx === cx && s.cy === cy)) { dmg = 2; why = 'spikes'; }
    if (!dmg && !PC.fly && this.state.mapTiles[cy * this.state.cols + cx] === 5) { dmg = 1; why = 'lava'; }
    if (!dmg && (this.runKills || []).some(k => this.inFoot(k, cx, cy))) { dmg = 999; why = 'a kill tile'; }
    if (!dmg) return;
    p.hp -= dmg; p.inv = t + 1000; this.sfx('hit');
    if (p.hp <= 0) {
      p.hp = 0; p.ko = t + 4000;
      this.log(this.bsPetName() + ' is knocked out (' + why + ')! Back in 4s', '#ff6f91');
      this.fireEvent('pet_hurt');
    } else {
      this.log(this.bsPetName() + ' was hurt (' + why + ') \u00b7 ' + p.hp + ' \u2665 left', '#ff9d5c');
      this.fireEvent('pet_hurt');
    }
  }
  bsPetFollow(PC) {"""

SELF_TEST = r"""      // Build 184: pet rides a teleport, flips a switch, takes spike damage, and gets knocked out.
      {
        const keep = { pet: this.pet, te: this.runTeles, gs: this.runGateSwitches, go: this._gatesOpen, sp: this.runSpikes, en: this.runEnemies, fs: this.foeShots, tcd: this._petTeleCd, ton: this._petTeleOn, osw: this._petOnSw, kl: this.runKills };
        let r = [];
        try {
          this._petTeleCd = 0; this._petTeleOn = null; this._petOnSw = null; this.runEnemies = []; this.foeShots = []; this.runKills = [];
          this.pet = { px: 32, py: 32, facing: 1 };
          this.runTeles = [{ cx: 1, cy: 1, ch: 0, way: 'both' }, { cx: 6, cy: 1, ch: 0, way: 'both' }];
          this._bsPetTele(1000); r.push(this.pet.px === 192);
          this.pet = { px: 96, py: 96, facing: 1 }; this._gatesOpen = {}; this.runGateSwitches = [{ cx: 3, cy: 3, ch: 2 }];
          this._bsPetSwitch(); r.push(this._gatesOpen[2] === true);
          this.runSpikes = [{ cx: 3, cy: 3 }];
          const PC = Object.assign({}, this.bsPetCfg(), { hurt: 1, hp: 3 });
          this._bsPetHurtHit(5000, PC); r.push(this.pet.hp === 1);
          this._bsPetHurtHit(5500, PC); r.push(this.pet.hp === 1);            // still blinking: no second hit
          this._bsPetHurtHit(7000, PC); r.push(this.pet.hp === 0 && this.pet.ko > 7000);
          r.push(this._bsPetKO(8000) === true);
        } finally { Object.assign(this, { pet: keep.pet, runTeles: keep.te, runGateSwitches: keep.gs, _gatesOpen: keep.go, runSpikes: keep.sp, runEnemies: keep.en, foeShots: keep.fs, _petTeleCd: keep.tcd, _petTeleOn: keep.ton, _petOnSw: keep.osw, runKills: keep.kl }); }
        ok('pets: teleport, gate switch, spike damage with a blink, knocked out at 0', JSON.stringify(r) === '[true,true,true,true,true,true]', r);
      }
"""

WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.76', color: '#a9713f', rows: [
          ['Pets use things', 'Pet Builder \u203a CAN USE: ladders, teleports, gate switches and push blocks (all on). A following pet climbs ladders toward you.'],
          ['Pets take damage', 'Pet Builder \u203a HEALTH: TAKES DAMAGE + HP. Enemies, shots, spikes, lava and kill tiles hurt it; at 0 it\u2019s knocked out for 4 seconds, then comes back healed.']
        ] },
"""

PATCHES = [
    ("  bsPetFollow(PC) {", CODE),
    # Defaults + limits.
    ("    fetch: 1, dig: 1, heal: 0, healEvery: 10, size: 1, glow: '#ffd36b', glowSize: 0 };",
     "    fetch: 1, dig: 1, heal: 0, healEvery: 10, size: 1, glow: '#ffd36b', glowSize: 0,\n    ladders: 1, tele: 1, switches: 1, push: 1, hurt: 0, hp: 3 };"),
    ("num('glowSize', 0, 30);", "num('glowSize', 0, 30); num('hp', 1, 20);"),
    # Builder UI.
    ("      slider('followDist', 'DISTANCE', 16, 240, 4, px, 'How close it stays'),\n",
     "      slider('followDist', 'DISTANCE', 16, 240, 4, px, 'How close it stays'),\n"
     "      head('CAN USE', '#37d0ff', 'Things in the world the pet can use, like the hero'),\n"
     "      toggle('ladders', 'LADDERS', 'Climbs ladders (side-scroll). A following pet climbs toward the hero'),\n"
     "      toggle('tele', 'TELEPORTS', 'Rides teleport pads in the same room'),\n"
     "      toggle('switches', 'SWITCHES', 'Stepping on a Gate Switch flips it'),\n"
     "      toggle('push', 'PUSH BLOCKS', 'Pushes push blocks'),\n"
     "      head('HEALTH', '#ff6f91', 'Can the pet be hurt'),\n"
     "      toggle('hurt', 'TAKES DMG', 'Enemies, enemy shots, spikes, lava and kill tiles hurt it. At 0 HP it is knocked out for 4 seconds'),\n"
     "      slider('hp', 'HP', 1, 20, 1, v => '\\u2665 ' + v, 'How many hits it can take'),\n"),
    # Knocked out: skip the turn.
    ("  stepPet(dt, t) {\n    if (!this.petActive() || this._driving) return;\n",
     "  stepPet(dt, t) {\n    if (!this.petActive() || this._driving) return;\n    if (this._bsPetKO(t)) return;\n"),
    ("    this._petPhase = !!PC.phase; this._petSwim = !!PC.swim; this._petFly = !!PC.fly;\n",
     "    this._petPhase = !!PC.phase; this._petSwim = !!PC.swim; this._petFly = !!PC.fly;\n    this._petPush = !!PC.push;\n"),
    # Following pet climbs toward the hero.
    ("      const f = this.bsPetFollow(PC); dx = f.dx; dy = f.dy; jump = f.jump; if (f.sprint) sprint = true;\n",
     "      const f = this.bsPetFollow(PC); dx = f.dx; dy = f.dy; jump = f.jump; if (f.sprint) sprint = true;\n"
     "      if (PC.ladders && this.pet && this._ssMode) {\n"
     "        const lcx = Math.floor((this.pet.px + 16) / 32), lcy = Math.floor((this.pet.py + 16) / 32), L = this.runLadders || [], hy = this.player.py - this.pet.py;\n"
     "        const onL = L.some(l => l.cx === lcx && l.cy === lcy), belowL = L.some(l => l.cx === lcx && l.cy === lcy + 1);\n"
     "        if (hy < -40 && (onL || (this._petPhys && this._petPhys._onLadder))) { dy = -1; dx = 0; jump = false; }\n"
     "        else if (hy > 40 && (belowL || onL)) { dy = 1; dx = 0; jump = false; }\n"
     "      }\n"),
    # Sidescroll: ladder first, else normal platforming.
    ("        this.stepPlatformer(dt, dx, sprint, jump, ab, dy);\n",
     "        if (!(PC.ladders && this._bsPetLadder(dt, dx, dy, jump))) this.stepPlatformer(dt, dx, sprint, jump, ab, dy);\n"),
    # Push blocks.
    ("        if (!PC.phase && !PC.fly) this.tryPushBlocks(dx, dy);", "        if (!PC.phase && !PC.fly && PC.push) this.tryPushBlocks(dx, dy);"),
    ("    if (dir !== 0 && !this._petMove) this.tryPushBlocks(dir, 0);", "    if (dir !== 0 && (!this._petMove || this._petPush)) this.tryPushBlocks(dir, 0);"),
    # Teleports, switches, damage after the move.
    ("    // --- auto-collect (opt-in): walk-overs land in the shared inventory ---",
     "    if (PC.tele) this._bsPetTele(t);\n    if (PC.switches) this._bsPetSwitch();\n    this._bsPetHurtHit(t, PC);\n"
     "    // --- auto-collect (opt-in): walk-overs land in the shared inventory ---"),
    # Enemies ignore a knocked-out pet.
    ("    if (!(en && en.boss) && this.petActive()) {", "    if (!(en && en.boss) && this.petActive() && !(this.pet && this.pet.ko)) {"),
]

MULTI = []


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 184 changes to the app document."""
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
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.75'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.75'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 183 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 184 bundle")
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
