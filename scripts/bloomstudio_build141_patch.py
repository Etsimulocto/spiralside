"""Patch the spiralside.com BloomStudio bundle from build 140 to build 141: the Pet Builder.

The sidekick was always a dog with fixed moves. Actor -> the Pet now has a PET BUILDER:

  IDENTITY  name + TYPE (Dog, Cat, Dragon, anything you type). The type replaces "dog" in the game:
            pause menu SWITCH TO <TYPE>, log lines, the Actor preview.
  PRESETS   DOG, CAT, DRAGON, BIRD, FISH, GHOST, ROBOT, FAIRY - one click fills every setting
            below as a starting point (name and sprite are kept).
  MOVEMENT  speed, sprint, jump power, extra air jumps, wall jump, FLY (free movement, crosses
            water and FLY OVER tiles, no gravity in side-scroll), SWIM (crosses water), PHASE
            (walks through walls), HOVER (floats and bobs), FOLLOW the hero (+ follow distance)
            when nobody is steering it.
  ATTACK    NONE / MELEE (around it) / BREATH (a cone in front) / SHOT (a projectile aimed at the
            nearest foe); damage, range, cooldown, knockback, stun, AUTO-ATTACK, the attack's
            name ("bites", "breathes fire") and its colour.
  HELPERS   fetch coins, dig, auto-collect (existing), HEAL the hero 1 heart every N seconds.
  LOOK      size and a glow (colour + strength).

  * Saved with the project (petCfg) and in .bloom.json backups.
  * Projects that never touch the builder keep the old dog exactly (follow / auto-attack /
    heal off; bite 1 damage, 48px, 0.5s).
  * Four new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build141_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.32", "2.10.33"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "140", "141"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

PATCHES = [
    # ---------------- saving ----------------
    ("'petName','petAutoCollect',", "'petName','petAutoCollect','petCfg',"),
    ("      petAutoCollect: false,\n", "      petAutoCollect: false,\n      petCfg: null,\n"),
    ("      petAutoCollect: !!this.state.petAutoCollect,\n",
     "      petAutoCollect: !!this.state.petAutoCollect,\n      petCfg: this.state.petCfg || null,\n"),
    ("          if (typeof d.petAutoCollect === 'boolean') next.petAutoCollect = d.petAutoCollect;",
     "          if (typeof d.petAutoCollect === 'boolean') next.petAutoCollect = d.petAutoCollect;\n"
     "          if (d.petCfg && typeof d.petCfg === 'object') next.petCfg = d.petCfg;"),

    # ---------------- collisions: phase / swim / fly ----------------
    ("    if (cx < 0 || cy < 0 || cx > cols - 1 || cy > rows - 1) return true;\n    const v = this.state.mapTiles[cy * cols + cx];\n"
     "    // Per-tile collision override",
     "    if (cx < 0 || cy < 0 || cx > cols - 1 || cy > rows - 1) return true;\n"
     "    // Pet Builder (build 141): a PHASE pet walks through everything inside the map.\n"
     "    if (this._petMove && this._petPhase && this.state.running) return false;\n"
     "    const v = this.state.mapTiles[cy * cols + cx];\n"
     "    // Per-tile collision override"),
    ("    if (forPlayer && this.state.running && this.hasCape() && ((this.state.tileFly || [])[v])) return false;",
     "    if (forPlayer && this.state.running && (this.hasCape() || (this._petMove && this._petFly)) && ((this.state.tileFly || [])[v])) return false;"),
    ("    if (v === 2) { const cross = forPlayer && this.state.running && (((this.state.gear || {}).fins) || this.hasCape()); return !cross; }",
     "    if (v === 2) { const cross = forPlayer && this.state.running && (((this.state.gear || {}).fins) || this.hasCape() || (this._petMove && (this._petSwim || this._petFly))); return !cross; }"),

    # ---------------- side-scroll physics: jump power, speed, swim, air jumps ----------------
    ("    const JP = (this.state.jumpPower || 100) / 100, JH",
     "    const JP = (this._petMove && this._petJP ? this._petJP : 1) * (this.state.jumpPower || 100) / 100, JH"),
    ("    const inWater = !!((this.state.gear || {}).fins) && this.state.mapTiles",
     "    const inWater = (!!((this.state.gear || {}).fins) || !!(this._petMove && this._petSwim)) && this.state.mapTiles"),
    ("    const base = (this.state.playerSpeed || 130) * ((this.state.gear || {}).boots ? 1.55 : 1);\n    let spd = sprint ? base * 1.55 : base;",
     "    const base = (this.state.playerSpeed || 130) * ((this.state.gear || {}).boots ? 1.55 : 1) * (this._petMove && this._petSpd ? this._petSpd : 1);\n"
     "    let spd = (sprint && !(this._petMove && this._petNoSprint)) ? base * 1.55 : base;"),
    ("ab.doubleJump && (this._airJumps || 0) < 1)",
     "ab.doubleJump && (this._airJumps || 0) < (this._petMove && this._petAir ? this._petAir : 1))"),

    # ---------------- stepPet: config, follow AI, auto-attack, fly, speed, fetch, heal, look ----------------
    ("    if (pounce && !this._petPouncePrev) { this._petPouncePrev = true; this.petPounce(t); }",
     "    // Pet Builder (build 141): settings for this frame, FOLLOW when nobody steers, AUTO-ATTACK.\n"
     "    const PC = this.bsPetCfg();\n"
     "    this._petPhase = !!PC.phase; this._petSwim = !!PC.swim; this._petFly = !!PC.fly;\n"
     "    this._petSpd = PC.speed; this._petJP = PC.jump; this._petAir = PC.airJumps; this._petNoSprint = !PC.sprint;\n"
     "    if (Math.abs(dx) < 0.1 && Math.abs(dy) < 0.1 && !jump && PC.follow && this.player && !this._bsDog) {\n"
     "      const f = this.bsPetFollow(PC); dx = f.dx; dy = f.dy; jump = f.jump; if (f.sprint) sprint = true;\n"
     "    }\n"
     "    if (PC.autoAttack && PC.attack !== 'none' && t >= (this._petPounceCd || 0) && this.bsPetTarget(PC.attack === 'shot' ? PC.range * 3 : PC.range)) this.petPounce(t, true);\n"
     "    if (pounce && !this._petPouncePrev) { this._petPouncePrev = true; this.petPounce(t); }"),
    ("    const ab = Object.assign({ missiles: false }, this._runAbilities);\n    let moving = Math.abs(dx) > 0.1 || Math.abs(dy) > 0.1;",
     "    const ab = Object.assign({ missiles: false }, this._runAbilities);\n"
     "    if (PC.airJumps > 0) ab.doubleJump = true;\n"
     "    if (PC.wallJump) ab.wallJump = true;\n"
     "    let moving = Math.abs(dx) > 0.1 || Math.abs(dy) > 0.1;"),
    ("      if (this.roomModeAt(this.state.roomIndex) === 'sidescroll') {\n        if (dx < -0.1) this.player.facing = -1; else if (dx > 0.1) this.player.facing = 1;\n        this.stepPlatformer(dt, dx, sprint, jump, ab, dy);",
     "      if (this.roomModeAt(this.state.roomIndex) === 'sidescroll' && !PC.fly) {\n        if (dx < -0.1) this.player.facing = -1; else if (dx > 0.1) this.player.facing = 1;\n        this.stepPlatformer(dt, dx, sprint, jump, ab, dy);"),
    ("        let speed = (this.state.playerSpeed || 130) * ((this.state.gear || {}).boots ? 1.55 : 1);\n        speed = (sprint ? speed * 1.6 : speed) * dt;\n        this.tryPushBlocks(dx, dy);",
     "        let speed = (this.state.playerSpeed || 130) * ((this.state.gear || {}).boots ? 1.55 : 1) * (PC.speed || 1);\n"
     "        speed = ((sprint && PC.sprint) ? speed * 1.6 : speed) * dt;\n"
     "        if (!PC.phase && !PC.fly) this.tryPushBlocks(dx, dy);"),
    ("    // --- fetch: the dog scoops up loose coins for the hero ---\n    (this.runCoins || []).forEach((c, idx) => {\n      if (c.got) return;",
     "    // --- fetch: the dog scoops up loose coins for the hero ---\n    (this.runCoins || []).forEach((c, idx) => {\n      if (c.got || !PC.fetch) return;"),
    ("    if (this.petEl) {\n      const bounce = moving ? Math.abs(Math.sin(t / 90)) * 3 : 0;\n"
     "      this.petEl.style.transform = 'translate(' + this.pet.px + 'px,' + (this.pet.py - bounce) + 'px) scaleX(' + this.pet.facing + ')';\n    }",
     "    // --- heal: a support pet restores a heart every N seconds ---\n"
     "    if (PC.heal && this.player && (this.hp || 0) < (this._maxHp || 3)) {\n"
     "      if (!this._petHealAt) this._petHealAt = t + PC.healEvery * 1000;\n"
     "      if (t >= this._petHealAt) {\n"
     "        this._petHealAt = t + PC.healEvery * 1000;\n"
     "        this.hp = Math.min(this._maxHp || 3, (this.hp || 0) + 1); this.updateHud(); this.sfx('key');\n"
     "        this.log((this.state.petName || PC.type) + ' heals you +1 \\u2665', '#59e391'); this.fireEvent('pet_heal');\n"
     "      }\n"
     "    } else this._petHealAt = 0;\n"
     "    if (this.petEl) {\n"
     "      const bounce = (moving && !PC.hover) ? Math.abs(Math.sin(t / 90)) * 3 : 0;\n"
     "      const hov = (PC.hover || PC.fly) ? 6 + Math.sin(t / 260) * 4 : 0;\n"
     "      this.petEl.style.transform = 'translate(' + this.pet.px + 'px,' + (this.pet.py - bounce - hov) + 'px) scaleX(' + this.pet.facing + ') scale(' + (PC.size || 1) + ')';\n"
     "      const glow = PC.glowSize > 0 ? 'drop-shadow(0 0 ' + PC.glowSize + 'px ' + (PC.glow || '#ffd36b') + ')' : '';\n"
     "      if (this.petEl._bsGlow !== glow) { this.petEl._bsGlow = glow; this.petEl.style.filter = glow; }\n"
     "    }"),

    # ---------------- labels: the pet's type instead of "dog" ----------------
    ("    if (m.action === 'dog' && m.label === 'SWITCH CHARACTER') return this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO DOG';",
     "    if (m.action === 'dog' && m.label === 'SWITCH CHARACTER') return this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO ' + this.bsPetType().toUpperCase();"),
    ("        if (m.action === 'dog') m = { label: this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO DOG', action: 'dog' };",
     "        if (m.action === 'dog') m = { label: this._bsDog ? 'SWITCH TO HERO' : 'SWITCH TO ' + this.bsPetType().toUpperCase(), action: 'dog' };"),
    ("    this.log('Playing as the dog \\u00b7 move with your normal controls \\u00b7 attack = pounce \\u00b7 menu \\u2192 SWITCH TO HERO to go back', '#a9713f');",
     "    this.log('Playing as ' + (this.state.petName || 'the ' + this.bsPetType().toLowerCase()) + ' \\u00b7 move with your normal controls \\u00b7 attack = ' + this.bsPetCfg().verb + ' \\u00b7 menu \\u2192 SWITCH TO HERO to go back', '#a9713f');"),
    ("isPetActor ? 'Your loyal sidekick. A 2nd gamepad walks it \u2014 it bites, fetches coins & distracts foes. Give it any sprite below.' :",
     "isPetActor ? this.bsPetTag() :"),
    ("      if (isPetActor) return [R('Name', s.petName || 'Sidekick'), R('Bite', '\\u2665 1 + knockback'), R('Fetch', s.petAutoCollect === false ? 'off' : 'on'), R('Speed', 'matches the hero')];",
     "      if (isPetActor) return this.bsPetStatRows(R);"),
    ("isPetActor ? 'Sidekick \u00b7 IJKL or gamepad 2' :",
     "isPetActor ? (this.bsPetType() + ' sidekick \u00b7 IJKL or gamepad 2') :"),
    ("[{ name: 'Default dog', sel: !(s.petSprite >= 0)", "[{ name: 'Default look', sel: !(s.petSprite >= 0)"),

    # ---------------- Actor inspector: the builder ----------------
    ("    else if (isPetActor) actorBigPreview = React.createElement('div', { style: { width: '140px', height: '140px', display: 'flex', alignItems: 'center', justifyContent: 'center' } }",
     "    else if (isPetActor) actorBigPreview = React.createElement('div', { style: { width: '140px', height: '140px', display: 'flex', alignItems: 'center', justifyContent: 'center', transform: 'scale(' + Math.min(1.4, this.bsPetCfg().size) + ')', filter: this.bsPetCfg().glowSize > 0 ? 'drop-shadow(0 0 ' + this.bsPetCfg().glowSize + 'px ' + this.bsPetCfg().glow + ')' : 'none' } }"),
    ("      isPetActor: isPetActor,\n", "      isPetActor: isPetActor,\n      bsPetBuilder: isPetActor ? this.bsMenuSafe('pet builder', () => this.bsPetBuilderUI()) : null,\n"),
]

# Markup: the builder sits right after the Pet's RENAME button.
MARKUP_ANCHOR = '                <button onclick="{{ renamePet }}"'
MARKUP_INSERT = '                <div style="margin-top:14px">{{ bsPetBuilder }}</div>\n'

# petPounce is replaced as a whole (start marker up to the next method).
POUNCE_START = "  petPounce(t) {"
POUNCE_END = "\n  startLoop() {"
NEW_POUNCE = r"""  petPounce(t, auto) {
    // Pet Builder attack (build 141): MELEE around it, BREATH cone in front, SHOT projectile; DIG first.
    if (!this.petActive() || t < (this._petPounceCd || 0)) return;
    const PC = this.bsPetCfg();
    if (PC.attack === 'none' && !PC.dig) return;
    this._petPounceCd = t + Math.max(150, PC.cd * 1000);
    const who = this.state.petName || PC.type;
    if (!auto && PC.dig && this.tryDig(t, this.pet.px, this.pet.py, who)) { this.fireEvent('pet_dig'); return; }
    if (PC.attack === 'none') return;
    const px = this.pet.px + 16, py = this.pet.py + 16, R = PC.range;
    if (PC.attack === 'shot') {
      // Aim at the nearest foe in reach (3x range), else straight ahead.
      const tg = this.bsPetTarget(R * 3);
      let vx = this.pet.facing || 1, vy = 0;
      if (tg) { const ddx = tg.en.px + 16 - px, ddy = tg.en.py + 16 - py, n = Math.hypot(ddx, ddy) || 1; vx = ddx / n; vy = ddy / n; this.pet.facing = vx < 0 ? -1 : 1; }
      if (this.fxEl) {
        const node = document.createElement('div');
        node.style.cssText = 'position:absolute;left:0;top:0;width:12px;height:12px;border-radius:50%;pointer-events:none;z-index:6;background:' + PC.color + ';box-shadow:0 0 10px ' + PC.color;
        this.fxEl.appendChild(node);
        const sp = 380, ar = { node, x: px - 10, y: py - 3, dx: vx * sp, dy: vy * sp, dmg: PC.dmg, weaponId: 'petshot', life: Math.max(0.4, (R * 3) / sp) };
        node.style.transform = 'translate(' + ar.x + 'px,' + ar.y + 'px)';
        (this.arrows = this.arrows || []).push(ar);
      }
      this.sfx('attack'); this.fireEvent('pet_pounce');
      return;
    }
    this.sfx('attack');
    let hit = 0;
    const face = this.pet.facing || 1;
    (this.runEnemies || []).forEach((en, idx) => {
      if (!en || en.dead) return;
      const dx = (en.px + 16) - px, dy = (en.py + 16) - py, d = Math.hypot(dx, dy);
      if (d >= R) return;
      if (PC.attack === 'breath' && !(dx * face > -8 && Math.abs(dy) < Math.max(28, Math.abs(dx) * 0.8))) return;
      const n = d || 1;
      if (PC.knock) { en.px += (dx / n) * PC.knock; en.py += (dy / n) * PC.knock; }
      if (PC.stun) en.stun = t + PC.stun * 1000;
      this.damageEnemy(idx, PC.dmg, t, 'petbite'); hit++;
    });
    if (PC.attack === 'breath') this.bsPetBreathFx(px, py, face, R, PC.color);
    else if (this.petEl) { try { this.petEl.animate([{ filter: 'brightness(2)' }, { filter: this.petEl._bsGlow || 'brightness(1)' }], { duration: 220 }); } catch (e) {} }
    if (hit) { this.log(who + ' ' + PC.verb + ' \u2014 ' + hit + ' hit! \u2726', '#f8d66d'); this.fireEvent('pet_pounce'); }
  }
"""

# Helpers: config, presets, follow AI, targeting, breath effect, UI (placed before bsToggleDog).
HELPERS = r"""  // ---- Pet Builder (build 141) ----
  BS_PET_DEFAULT = { type: 'Dog', speed: 1, sprint: 1, jump: 1, airJumps: 0, wallJump: 0, fly: 0, swim: 0, phase: 0, hover: 0, follow: 0, followDist: 48,
    attack: 'melee', dmg: 1, range: 48, cd: 0.5, knock: 22, stun: 0.95, autoAttack: 0, verb: 'bites', color: '#ff9d5c',
    fetch: 1, dig: 1, heal: 0, healEvery: 10, size: 1, glow: '#ffd36b', glowSize: 0 };
  BS_PET_PRESETS = {
    Dog: { type: 'Dog', speed: 1, sprint: 1, jump: 1, airJumps: 0, wallJump: 0, fly: 0, swim: 1, phase: 0, hover: 0, follow: 1, followDist: 48, attack: 'melee', dmg: 1, range: 48, cd: 0.5, knock: 22, stun: 0.95, autoAttack: 1, verb: 'bites', color: '#ff9d5c', fetch: 1, dig: 1, heal: 0, size: 1, glowSize: 0 },
    Cat: { type: 'Cat', speed: 1.3, sprint: 1, jump: 1.25, airJumps: 1, wallJump: 1, fly: 0, swim: 0, phase: 0, hover: 0, follow: 1, followDist: 56, attack: 'melee', dmg: 1, range: 40, cd: 0.35, knock: 10, stun: 0.5, autoAttack: 1, verb: 'claws', color: '#f8d66d', fetch: 0, dig: 0, heal: 0, size: 0.9, glowSize: 0 },
    Dragon: { type: 'Dragon', speed: 1.1, sprint: 1, jump: 1, airJumps: 0, wallJump: 0, fly: 1, swim: 0, phase: 0, hover: 1, follow: 1, followDist: 64, attack: 'breath', dmg: 2, range: 96, cd: 1.2, knock: 30, stun: 0.6, autoAttack: 1, verb: 'breathes fire', color: '#ff6a2a', fetch: 0, dig: 0, heal: 0, size: 1.25, glow: '#ff7a3c', glowSize: 8 },
    Bird: { type: 'Bird', speed: 1.4, sprint: 1, jump: 1, airJumps: 0, wallJump: 0, fly: 1, swim: 0, phase: 0, hover: 1, follow: 1, followDist: 48, attack: 'melee', dmg: 1, range: 36, cd: 0.4, knock: 8, stun: 0.4, autoAttack: 1, verb: 'pecks', color: '#78a9ff', fetch: 1, dig: 0, heal: 0, size: 0.8, glowSize: 0 },
    Fish: { type: 'Fish', speed: 1.2, sprint: 1, jump: 0.8, airJumps: 0, wallJump: 0, fly: 0, swim: 1, phase: 0, hover: 0, follow: 1, followDist: 48, attack: 'shot', dmg: 1, range: 64, cd: 0.8, knock: 6, stun: 0.3, autoAttack: 1, verb: 'squirts', color: '#59d6ff', fetch: 1, dig: 0, heal: 0, size: 0.9, glowSize: 0 },
    Ghost: { type: 'Ghost', speed: 0.9, sprint: 0, jump: 1, airJumps: 0, wallJump: 0, fly: 1, swim: 1, phase: 1, hover: 1, follow: 1, followDist: 40, attack: 'breath', dmg: 1, range: 72, cd: 1, knock: 0, stun: 1.6, autoAttack: 1, verb: 'chills', color: '#bfefff', fetch: 0, dig: 0, heal: 0, size: 1, glow: '#bfefff', glowSize: 10 },
    Robot: { type: 'Robot', speed: 0.9, sprint: 1, jump: 0.9, airJumps: 0, wallJump: 0, fly: 0, swim: 0, phase: 0, hover: 0, follow: 1, followDist: 56, attack: 'shot', dmg: 1, range: 96, cd: 0.6, knock: 8, stun: 0.2, autoAttack: 1, verb: 'zaps', color: '#59e391', fetch: 1, dig: 1, heal: 0, size: 1, glow: '#59e391', glowSize: 4 },
    Fairy: { type: 'Fairy', speed: 1.2, sprint: 1, jump: 1, airJumps: 0, wallJump: 0, fly: 1, swim: 1, phase: 0, hover: 1, follow: 1, followDist: 40, attack: 'none', dmg: 1, range: 48, cd: 1, knock: 0, stun: 0, autoAttack: 0, verb: 'sparkles', color: '#ff8fd8', fetch: 1, dig: 0, heal: 1, healEvery: 8, size: 0.7, glow: '#ff8fd8', glowSize: 12 }
  };
  bsPetCfg() {
    // The pet's settings: the project's own values over the defaults, numbers clamped.
    const c = Object.assign({}, this.BS_PET_DEFAULT, (this.state && this.state.petCfg) || {});
    const num = (k, lo, hi) => { c[k] = Math.max(lo, Math.min(hi, Number(c[k]))); if (isNaN(c[k])) c[k] = this.BS_PET_DEFAULT[k]; };
    num('speed', 0.2, 3); num('jump', 0.3, 2.5); num('airJumps', 0, 4); num('followDist', 16, 240); num('dmg', 0, 10); num('range', 16, 320);
    num('cd', 0.1, 5); num('knock', 0, 80); num('stun', 0, 4); num('healEvery', 2, 60); num('size', 0.4, 3); num('glowSize', 0, 30);
    if (['none', 'melee', 'breath', 'shot'].indexOf(c.attack) < 0) c.attack = 'melee';
    c.type = String(c.type || 'Dog').slice(0, 20) || 'Dog';
    c.verb = String(c.verb || 'attacks').slice(0, 24);
    // Old projects: auto-collect lived on its own; fetch defaults to on.
    return c;
  }
  bsPetType() { return this.bsPetCfg().type; }
  bsPetSet(k, v) {
    // Change one pet setting (null = back to default) and save.
    this.setState(s => { const c = Object.assign({}, s.petCfg || {}); if (v == null) delete c[k]; else c[k] = v; return { petCfg: c }; });
    setTimeout(() => this.saveState(), 0);
  }
  bsPetPreset(name) {
    // Fill every setting from a preset (name and sprite stay).
    const p = this.BS_PET_PRESETS[name]; if (!p) return;
    this.setState({ petCfg: Object.assign({}, this.BS_PET_DEFAULT, p) });
    setTimeout(() => this.saveState(), 0);
    this.log('Pet \u2192 ' + name + ' preset \u00b7 tweak anything below', '#a9713f');
  }
  bsPetTarget(range) {
    // Nearest living foe within range of the pet: { en, idx, d } or null.
    if (!this.pet) return null;
    const px = this.pet.px + 16, py = this.pet.py + 16;
    let best = null;
    (this.runEnemies || []).forEach((en, idx) => {
      if (!en || en.dead) return;
      const d = Math.hypot(en.px + 16 - px, en.py + 16 - py);
      if (d < range && (!best || d < best.d)) best = { en, idx, d };
    });
    return best;
  }
  bsPetFollow(PC) {
    // FOLLOW: head for a spot just behind the hero; jump when the hero is above or a wall blocks;
    // catch up with sprint when far; snap over when very far (another screen).
    const hero = this.player, pet = this.pet, out = { dx: 0, dy: 0, jump: false, sprint: false };
    if (!hero || !pet) return out;
    const tx = hero.px - (hero.facing || 1) * Math.min(PC.followDist, 40), ty = hero.py;
    const ddx = tx - pet.px, ddy = ty - pet.py, dist = Math.hypot(hero.px - pet.px, hero.py - pet.py);
    if (dist > 420) { pet.px = Math.max(0, hero.px - (hero.facing || 1) * 34); pet.py = hero.py; return out; }
    if (dist < PC.followDist) return out;
    out.sprint = dist > PC.followDist * 3;
    const side = this.roomModeAt(this.state.roomIndex) === 'sidescroll' && !PC.fly;
    if (side) {
      if (Math.abs(ddx) > 10) out.dx = ddx < 0 ? -1 : 1;
      const blocked = out.dx && this.collides(pet.px + out.dx * 6, pet.py, true);
      if (ddy < -40 || blocked) out.jump = true;
    } else {
      const n = Math.hypot(ddx, ddy) || 1;
      if (n > 6) { out.dx = ddx / n; out.dy = ddy / n; }
    }
    return out;
  }
  bsPetBreathFx(px, py, face, R, color) {
    // A short-lived cone of colour in front of the pet.
    if (!this.fxEl) return;
    const node = document.createElement('div');
    node.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none;z-index:6;width:' + R + 'px;height:30px;border-radius:0 50% 50% 0;transform-origin:0 50%;'
      + 'background:linear-gradient(90deg,' + color + ',' + color + '88 55%,transparent);filter:blur(1px);';
    node.style.transform = 'translate(' + px + 'px,' + (py - 15) + 'px) scaleX(' + face + ')';
    this.fxEl.appendChild(node);
    try { node.animate([{ opacity: 0.95 }, { opacity: 0 }], { duration: 320, easing: 'ease-out' }).onfinish = () => node.remove(); } catch (e) { setTimeout(() => node.remove(), 320); }
  }
  bsPetTag() {
    // One-line description for the Actor preview.
    const c = this.bsPetCfg(), moves = [];
    if (c.fly) moves.push('flies'); if (c.swim) moves.push('swims'); if (c.phase) moves.push('walks through walls'); if (c.follow) moves.push('follows you');
    const atk = c.attack === 'none' ? 'never attacks' : (c.verb + (c.autoAttack ? ' on its own' : ' on command'));
    return 'Your ' + c.type.toLowerCase() + ' sidekick: ' + (moves.length ? moves.join(', ') + ', ' : '') + atk + (c.heal ? ', heals you every ' + c.healEvery + 's' : '') + '. A 2nd gamepad (or IJKL) can steer it. Build it below.';
  }
  bsPetStatRows(R) {
    // The Actor preview's stat list for the pet.
    const c = this.bsPetCfg(), s = this.state;
    const atkName = { none: 'none', melee: 'melee', breath: 'breath cone', shot: 'shot' }[c.attack];
    const moves = [c.fly ? 'fly' : null, c.swim ? 'swim' : null, c.phase ? 'phase' : null, c.hover ? 'hover' : null, c.airJumps ? (c.airJumps + ' air jump' + (c.airJumps > 1 ? 's' : '')) : null, c.wallJump ? 'wall jump' : null].filter(Boolean);
    return [R('Name', s.petName || 'Sidekick'), R('Type', c.type), R('Attack', c.attack === 'none' ? 'none' : (atkName + ' \u00b7 \u2665 ' + c.dmg + ' \u00b7 ' + c.range + 'px \u00b7 ' + c.cd + 's' + (c.autoAttack ? ' \u00b7 auto' : ''))),
      R('Moves', (moves.length ? moves.join(', ') : 'walks') + ' \u00b7 ' + Math.round(c.speed * 100) + '% speed'), R('Helps', [c.follow ? 'follows' : null, c.fetch ? 'fetches coins' : null, c.dig ? 'digs' : null, c.heal ? ('heals every ' + c.healEvery + 's') : null].filter(Boolean).join(', ') || 'nothing')];
  }
  bsPetBuilderUI() {
    // Actor -> Pet: the PET BUILDER (type, presets, movement, attack, helpers, look).
    const h = React.createElement, c = this.bsPetCfg(), own = (this.state.petCfg || {});
    const set = (k, v) => this.bsPetSet(k, v);
    const lab = { fontSize: '9px', color: '#8f93af', letterSpacing: '1px', minWidth: '64px' };
    const head = (txt, color, tip) => h('div', { key: 'h-' + txt, title: tip || '', style: { fontSize: '12px', letterSpacing: '1px', color, margin: '16px 0 8px', cursor: tip ? 'help' : 'default' } }, txt);
    const rev = k => h('button', { onClick: () => set(k, null), title: 'Back to default', disabled: own[k] == null,
      style: { padding: '2px 5px', border: '1px solid #2b3150', borderRadius: '3px', background: 'transparent', color: own[k] != null ? '#f8d66d' : '#2b3150', fontSize: '9px', cursor: 'pointer', fontFamily: 'inherit' } }, '\u21ba');
    const row = (label, ctl, k, tip) => h('div', { key: 'r-' + label, title: tip || '', style: { display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' } },
      h('span', { style: lab }, label), h('div', { style: { flex: 1, display: 'flex', alignItems: 'center', gap: '5px', minWidth: 0, flexWrap: 'wrap' } }, ctl), k ? rev(k) : null);
    const slider = (k, label, min, max, step, fmt, tip) => row(label, [
      h('input', { key: 'r', type: 'range', min, max, step, value: Number(c[k]) || 0, onChange: e => set(k, Number(e.target.value)), style: { flex: 1, minWidth: 0, accentColor: '#a9713f' } }),
      h('span', { key: 'v', style: { fontSize: '9px', color: '#f1d3b3', minWidth: '40px', textAlign: 'right' } }, fmt ? fmt(Number(c[k]) || 0) : String(c[k]))], k, tip);
    const tabs = (k, label, opts, tip) => row(label, opts.map(o => h('button', { key: String(o[0]), onClick: () => set(k, o[0]),
      style: { padding: '4px 7px', border: '1px solid ' + (String(c[k]) === String(o[0]) ? '#a9713f' : '#2b3150'), borderRadius: '3px', background: String(c[k]) === String(o[0]) ? 'rgba(169,113,63,0.22)' : '#20243b',
        color: String(c[k]) === String(o[0]) ? '#f7f3ff' : '#b6b0ca', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, o[1])), k, tip);
    const toggle = (k, label, tip) => tabs(k, label, [[1, 'ON'], [0, 'OFF']], tip);
    const text = (k, label, ph, tip) => row(label, h('input', { value: own[k] != null ? own[k] : '', placeholder: ph, onChange: e => set(k, e.target.value.slice(0, 24) || null), onKeyDown: e => e.stopPropagation(), onKeyUp: e => e.stopPropagation(),
      style: { flex: 1, minWidth: 0, padding: '5px 6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '10px', fontFamily: 'inherit', boxSizing: 'border-box' } }), k, tip);
    const colour = (k, label, tip) => row(label, h('label', { style: { position: 'relative', width: '30px', height: '18px', borderRadius: '3px', border: '1px solid #2b3150', background: c[k], overflow: 'hidden', cursor: 'pointer' } },
      h('input', { type: 'color', value: /^#[0-9a-f]{6}$/i.test(c[k] || '') ? c[k] : '#ffffff', onChange: e => set(k, e.target.value), style: { position: 'absolute', inset: 0, opacity: 0, width: '100%', height: '100%', cursor: 'pointer' } })), k, tip);
    const pct = v => Math.round(v * 100) + '%', sec = v => v.toFixed(1) + 's', px = v => v + 'px';
    const presets = h('div', { key: 'presets', style: { display: 'grid', gridTemplateColumns: 'repeat(4,1fr)', gap: '4px', marginBottom: '8px' } },
      Object.keys(this.BS_PET_PRESETS).map(n => h('button', { key: n, onClick: () => this.bsPetPreset(n), title: 'Fill every setting with a ' + n.toLowerCase() + ' starting point (name and sprite stay)',
        style: { padding: '6px 2px', border: '1px solid ' + (c.type === n ? '#a9713f' : '#2b3150'), borderRadius: '3px', background: c.type === n ? 'rgba(169,113,63,0.22)' : '#20243b', color: c.type === n ? '#f7f3ff' : '#b6b0ca', fontSize: '8px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, n.toUpperCase())));
    return h('div', null,
      h('div', { style: { fontSize: '13px', letterSpacing: '2px', color: '#d8a97f', margin: '4px 0 4px' } }, 'PET BUILDER'),
      h('div', { style: { fontSize: '8px', color: '#5b6079', lineHeight: 1.5, marginBottom: '6px' } }, 'Make your sidekick anything \u2014 pick a preset, then tweak. \u21ba puts one setting back.'),
      head('TYPE', '#d8a97f', 'What kind of creature it is. Shows in the game: SWITCH TO DRAGON, \u201cMochi the Cat claws\u2026\u201d'),
      text('type', 'TYPE', 'Dog', 'Any word: Dog, Cat, Dragon, Slime, Robot\u2026'),
      presets,
      head('MOVEMENT', '#78a9ff'),
      slider('speed', 'SPEED', 0.2, 3, 0.05, pct, 'Of the hero\u2019s speed'),
      toggle('sprint', 'SPRINT', 'Can it run faster with the sprint button'),
      slider('jump', 'JUMP', 0.3, 2.5, 0.05, pct, 'Jump power in side-scroll rooms'),
      slider('airJumps', 'AIR JUMPS', 0, 4, 1, v => String(v), 'Extra jumps in mid-air (side-scroll)'),
      toggle('wallJump', 'WALL JUMP', 'Kick off walls (side-scroll)'),
      toggle('fly', 'FLY', 'Free movement in every room, no gravity; crosses water and FLY OVER tiles'),
      toggle('swim', 'SWIM', 'Crosses water'),
      toggle('phase', 'PHASE', 'Walks straight through walls'),
      toggle('hover', 'HOVER', 'Floats above the ground and bobs'),
      toggle('follow', 'FOLLOW', 'Follows the hero when nobody is steering it (single-player sidekick)'),
      slider('followDist', 'DISTANCE', 16, 240, 4, px, 'How close it stays'),
      head('ATTACK', '#ff6f91'),
      tabs('attack', 'TYPE', [['none', 'NONE'], ['melee', 'MELEE'], ['breath', 'BREATH'], ['shot', 'SHOT']], 'MELEE hits all around it \u00b7 BREATH hits a cone in front \u00b7 SHOT fires at the nearest foe'),
      text('verb', 'NAME', c.verb, 'What the log says it does: bites, claws, breathes fire\u2026'),
      slider('dmg', 'DAMAGE', 0, 10, 1, v => '\u2665 ' + v),
      slider('range', 'RANGE', 16, 320, 4, px, c.attack === 'shot' ? 'Shots reach 3\u00d7 this' : 'How far it reaches'),
      slider('cd', 'COOLDOWN', 0.1, 5, 0.05, sec, 'Time between attacks'),
      slider('knock', 'KNOCKBACK', 0, 80, 1, px),
      slider('stun', 'STUN', 0, 4, 0.05, sec),
      toggle('autoAttack', 'AUTO', 'Attacks foes in range on its own'),
      colour('color', 'COLOUR', 'Breath and shot colour'),
      head('HELPERS', '#59e391'),
      toggle('fetch', 'FETCH', 'Picks up coins for the hero'),
      toggle('dig', 'DIG', 'The attack button digs at Dig Spots first'),
      toggle('heal', 'HEAL', 'Restores 1 heart to the hero every few seconds'),
      slider('healEvery', 'EVERY', 2, 60, 1, v => v + 's'),
      head('LOOK', '#f8d66d'),
      slider('size', 'SIZE', 0.4, 3, 0.05, pct, 'Looks only \u2014 it still fits through 1-tile gaps'),
      colour('glow', 'GLOW'),
      slider('glowSize', 'GLOW SIZE', 0, 30, 1, px),
      h('button', { onClick: () => { this.setState({ petCfg: null }); setTimeout(() => this.saveState(), 0); }, title: 'Back to the original dog',
        style: { marginTop: '10px', width: '100%', padding: '7px', border: '1px solid #2b3150', borderRadius: '3px', background: '#20243b', color: '#ff6f91', fontSize: '9px', letterSpacing: '1px', cursor: 'pointer', fontFamily: 'inherit' } }, 'RESET PET'));
  }
  bsToggleDog() {"""

# Four checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Pet Builder (2.10.33): defaults = the old dog; presets fill settings; the type labels the menu; clamps.
      {
        const keep = this.state.petCfg;
        this.state.petCfg = null;
        const c0 = this.bsPetCfg();
        ok('pet: untouched projects keep the old dog', c0.type === 'Dog' && c0.attack === 'melee' && c0.dmg === 1 && c0.range === 48 && !c0.follow && !c0.fly, c0);
        this.state.petCfg = Object.assign({}, this.BS_PET_DEFAULT, this.BS_PET_PRESETS.Dragon);
        ok('pet: the dragon preset flies and breathes', this.bsPetCfg().fly === 1 && this.bsPetCfg().attack === 'breath', this.bsPetCfg());
        ok('pet: the menu says SWITCH TO DRAGON', this.bsMenuLabel({ action: 'dog', label: 'SWITCH CHARACTER' }) === 'SWITCH TO DRAGON', this.bsMenuLabel({ action: 'dog', label: 'SWITCH CHARACTER' }));
        this.state.petCfg = { speed: 99, attack: 'laser' };
        ok('pet: settings are clamped', this.bsPetCfg().speed === 3 && this.bsPetCfg().attack === 'melee', this.bsPetCfg());
        this.state.petCfg = keep;
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.33', color: '#a9713f', rows: [
          ['Pet Builder', 'Actor \u2192 your pet: give it a TYPE (Dog, Cat, Dragon\u2026), start from a preset, then set how it moves (fly, swim, phase, hover, air jumps, follow), how it fights (melee, breath, shot, damage, range, auto-attack) and how it helps (fetch, dig, heal).'],
          ['Pet type everywhere', 'The pause menu says SWITCH TO <TYPE>, and the log names what your pet does.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook (found " + str(text.count(old)) + ") for " + repr(old[:90]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 141 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    for old, new in PATCHES:
        patch(old, new)
    # Replace petPounce as a whole.
    if app.count(POUNCE_START) != 1:
        raise ValueError("petPounce not found")
    a = app.index(POUNCE_START)
    b = app.index(POUNCE_END, a)
    app = app[:a] + NEW_POUNCE + app[b:]
    patch("  bsToggleDog() {", HELPERS)
    patch(MARKUP_ANCHOR, MARKUP_INSERT + MARKUP_ANCHOR)

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.32'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.32'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 140 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 141 bundle")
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
