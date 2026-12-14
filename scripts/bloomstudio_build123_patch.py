"""Patch the spiralside.com BloomStudio bundle from build 122 to build 123: pose sets for every actor.

Phase 1 of the Sprite Builder spec (claude.ai doc "BloomStudio Sprite Builder spec"):

  * Enemies and bosses get UP / SIDE / PROFILE / DEATH poses (plus ATTACK / HURT for bosses).
    In play they pick a pose from how they move, flip to face left, animate while moving, and
    play DEATH once before disappearing.
  * NPCs get SIDE / PROFILE: side-scrolling rooms show PROFILE (or SIDE) instead of the front view.
  * The pet gets UP / SIDE / PROFILE, picked from how it follows you.
  * The hero keeps facing the last direction when it stops in top-down rooms (was: snapped to DOWN).
  * Sprite tool: a POSES panel beside the canvas shows the chosen actor's whole pose set with
    live previews. Click an empty pose to use the sprite you're editing, click a filled pose to
    edit that sprite, right-click to clear. The inspector's pose row works on the same actor.
  * Deleting a sprite now also fixes enemy ATTACK / DAMAGED / BULLET art, boss art and every pose.
  * Six new self-test checks.

Usage (Git Bash):
  python scripts/bloomstudio_build123_patch.py bloomstudio/index.html --output bloomstudio/index.html
"""
import argparse  # command-line arguments
import json      # the app document is stored as a JSON string inside the bundle
import re        # locating the bundle template
from pathlib import Path  # file reading and writing

# ---------------------------------------------------------------------------------------------
# Version identity
# ---------------------------------------------------------------------------------------------
OLD_ENGINE, NEW_ENGINE = "2.10.14", "2.10.15"  # engine version shown in the app and checked by self-test
OLD_BUILD, NEW_BUILD = "122", "123"            # build number in the bundle head

# The bundler keeps the whole app (markup + component script) as one JSON string in this tag.
BUNDLE_TEMPLATE = re.compile(r'(<script type="__bundler/template">\s*)([\s\S]*?)(\s*</script>)')

# ---------------------------------------------------------------------------------------------
# Component methods: pose data, the Sprite tool panel, and run-time pose picking
# ---------------------------------------------------------------------------------------------
POSE_METHODS = r"""
  // ---- Pose sets for every actor (build 123) ----
  // Which poses each kind of actor has, in the order the panel shows them.
  BS_POSE_SLOTS = {
    hero: ['down', 'up', 'side', 'profile', 'jump', 'hurt', 'ball'],
    enemy: ['down', 'up', 'side', 'profile', 'attack', 'hurt', 'death'],
    boss: ['down', 'up', 'side', 'profile', 'attack', 'hurt', 'death'],
    npc: ['down', 'side', 'profile'],
    pet: ['down', 'up', 'side', 'profile']
  };
  // Tooltip for each pose.
  BS_POSE_TIPS = {
    down: 'Front view: walking down, and standing still', up: 'Back view: walking up (top-down rooms)',
    side: 'Walking left or right in top-down rooms. Draw it facing right; it flips for left',
    profile: 'Side-scrolling rooms. Draw it facing right; it flips for left. Empty = uses SIDE',
    jump: 'In the air (side-scrolling rooms)', hurt: 'Taking a hit', attack: 'Striking or shooting',
    ball: 'Morph ball', death: 'Plays once when defeated, then the actor disappears'
  };
  bsPoseActors() {
    // Every actor that can have poses: hero, enemy blueprints, bosses, NPCs, pet.
    const s = this.state, out = [{ key: 'hero', kind: 'hero', label: 'Hero' }];
    (s.enemies || []).forEach(e => out.push({ key: 'enemy:' + e.id, kind: 'enemy', label: e.name || 'Enemy' }));
    this.bossList().forEach((b, i) => out.push({ key: 'boss:' + i, kind: 'boss', label: b.name || ('Boss ' + (i + 1)) }));
    (s.npcs || []).forEach(n => out.push({ key: 'npc:' + n.id, kind: 'npc', label: n.name || 'NPC' }));
    out.push({ key: 'pet', kind: 'pet', label: 'Pet' });
    return out;
  }
  bsPoseActor() {
    // The actor the POSES panel is showing (falls back to the hero).
    const list = this.bsPoseActors();
    return list.find(a => a.key === this.state.bsPoseActor) || list[0];
  }
  bsPoseGet(a, slot) {
    // Sprite index stored for one pose of one actor (existing fields are reused where they exist).
    const s = this.state;
    if (a.kind === 'hero') return slot === 'down' ? s.playerSprite : (s.heroPoses || {})[slot];
    if (a.kind === 'pet') return slot === 'down' ? s.petSprite : (s.petPoses || {})[slot];
    if (a.kind === 'enemy') {
      const e = (s.enemies || []).find(x => 'enemy:' + x.id === a.key);
      if (!e) return null;
      if (slot === 'down') return e.sprite;
      if (slot === 'attack') return e.spriteAtk;
      if (slot === 'hurt') return e.spriteHurt;
      return (e.poses || {})[slot];
    }
    if (a.kind === 'npc') {
      const n = (s.npcs || []).find(x => 'npc:' + x.id === a.key);
      if (!n) return null;
      return slot === 'down' ? n.sprite : (n.poses || {})[slot];
    }
    if (a.kind === 'boss') {
      const b = this.bossList()[Number(a.key.split(':')[1])];
      if (!b) return null;
      return slot === 'down' ? b.sprite : (b.poses || {})[slot];
    }
    return null;
  }
  bsPoseSet(a, slot, v) {
    // Store sprite index v (or null to clear) for one pose of one actor, then save.
    const put = (o, k) => { const p = Object.assign({}, (o && o[k]) || {}); if (v == null) delete p[slot]; else p[slot] = v; return p; };
    if (a.kind === 'hero') {
      if (slot === 'down') { if (v != null) this.setState({ playerSprite: v }); }
      else this.setState(s => ({ heroPoses: put(s, 'heroPoses') }));
    } else if (a.kind === 'pet') {
      if (slot === 'down') this.setState({ petSprite: v == null ? -1 : v });
      else this.setState(s => ({ petPoses: put(s, 'petPoses') }));
    } else if (a.kind === 'enemy' || a.kind === 'npc') {
      const listKey = a.kind === 'enemy' ? 'enemies' : 'npcs', id = a.key.slice(a.key.indexOf(':') + 1);
      const field = slot === 'down' ? 'sprite'
        : (a.kind === 'enemy' && slot === 'attack') ? 'spriteAtk'
        : (a.kind === 'enemy' && slot === 'hurt') ? 'spriteHurt' : null;
      this.setState(s => ({ [listKey]: (s[listKey] || []).map(x => x.id !== id ? x
        : (field ? Object.assign({}, x, { [field]: v }) : Object.assign({}, x, { poses: put(x, 'poses') }))) }));
    } else if (a.kind === 'boss') {
      const i = Number(a.key.split(':')[1]);
      this.writeBoss(i, b => slot === 'down' ? Object.assign({}, b, { sprite: v }) : Object.assign({}, b, { poses: put(b, 'poses') }));
    }
    setTimeout(() => this.saveState(), 0);
  }
  bsPoseEmptyNote(a, slot) {
    // What the game shows when a pose is empty, for the empty card.
    if (slot === 'down') return a.kind === 'pet' ? 'no sprite' : (a.kind === 'hero' ? 'needed' : 'default look');
    if (slot === 'profile') return 'uses SIDE';
    if (slot === 'death') return 'just vanishes';
    if (a.kind === 'hero' && (slot === 'jump' || slot === 'hurt' || slot === 'ball')) return 'uses DOWN';
    return 'uses DOWN';
  }
  bsPoseCards() {
    // One card per pose for the POSES panel, with a live animated preview.
    const a = this.bsPoseActor(), cur = this.state.spriteIndex;
    this.bsPoseTick();
    return this.BS_POSE_SLOTS[a.kind].map(slot => {
      const v = this.bsPoseGet(a, slot), has = this.bsOkSpr(v), editing = has && v === cur;
      const box = { width: '48px', height: '48px', margin: '0 auto', boxSizing: 'border-box' };
      const thumb = has
        ? React.createElement('div', { 'data-bs-pose-sp': String(v), style: Object.assign(box, { backgroundImage: 'url(' + this.spriteDataURL(v, 0) + ')', backgroundSize: '100% 100%', imageRendering: 'pixelated' }) })
        : React.createElement('div', { style: Object.assign(box, { border: '1px dashed ' + (slot === 'down' && a.kind === 'hero' ? '#ff6f91' : '#2b3150'), borderRadius: '3px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#5b6079', fontSize: '14px' }) }, '+');
      return {
        label: slot.toUpperCase(),
        note: has ? ((this.state.sprites[v] || {}).name || 'sprite') : this.bsPoseEmptyNote(a, slot),
        thumb,
        title: this.BS_POSE_TIPS[slot] + (has ? '. Click: edit this sprite. Right-click: clear.' : '. Click: use the sprite you are editing.'),
        style: 'padding:7px 4px 6px;border-radius:4px;cursor:pointer;text-align:center;min-width:0;border:1px solid ' +
          (editing ? '#d85cff' : has ? '#2b3150' : '#1b1f36') + ';background:' + (editing ? 'rgba(216,92,255,0.12)' : '#12152a'),
        labelStyle: 'font-size:9px;letter-spacing:1px;margin-top:5px;color:' + (has ? '#f7f3ff' : '#5b6079'),
        onClick: () => {
          if (has) { this.setState({ spriteIndex: v, spriteFrame: 0 }); return; }
          this.bsPoseSet(a, slot, cur);
          this.log(((this.state.sprites[cur] || {}).name || 'sprite') + ' \u2192 ' + a.label + ' ' + slot + ' pose', '#78a9ff');
        },
        onClear: (e) => {
          if (e && e.preventDefault) e.preventDefault();
          if (!has) return;
          if (a.kind === 'hero' && slot === 'down') { this.log('The hero always needs a DOWN sprite.', '#ff9d5c'); return; }
          this.bsPoseSet(a, slot, null);
          this.log(a.label + ' ' + slot + ' pose cleared.', '#78a9ff');
        }
      };
    });
  }
  bsPoseTick() {
    // One shared timer animates every pose preview on screen (does nothing when none are shown).
    if (this._bsPoseTimer) return;
    this._bsPoseTimer = setInterval(() => {
      const els = document.querySelectorAll('[data-bs-pose-sp]');
      if (!els.length) return;
      const t = performance.now();
      els.forEach(el => {
        const i = Number(el.getAttribute('data-bs-pose-sp')), sp = this.state.sprites[i];
        if (!sp) return;
        const n = this.spFrames(sp).length, f = n > 1 ? Math.floor(t * this.animSpd(sp) / 150) % n : 0;
        const u = this.spriteDataURL(i, f);
        if (u && el._bsU !== u) { el._bsU = u; el.style.backgroundImage = 'url(' + u + ')'; }
      });
    }, 150);
  }
  bsPoseActorSelect() {
    // Dropdown in the POSES panel header that picks which actor's poses are shown.
    const a = this.bsPoseActor();
    return React.createElement('select', {
      value: a.key, onChange: e => this.setState({ bsPoseActor: e.target.value }),
      style: { maxWidth: '160px', minWidth: 0, padding: '3px 6px', border: '1px solid #2b3150', borderRadius: '3px', background: '#141829', color: '#f7f3ff', fontSize: '9px', fontFamily: 'inherit' }
    }, this.bsPoseActors().map(o => React.createElement('option', { key: o.key, value: o.key, style: { background: '#151a30' } },
      (o.kind === 'hero' || o.kind === 'pet' ? '' : o.kind.toUpperCase() + ' \u00b7 ') + o.label)));
  }
  bsPoseHint() {
    // One line under the cards explaining when each pose shows in play.
    const k = this.bsPoseActor().kind;
    if (k === 'npc') return 'NPCs stand still: DOWN in top-down rooms, PROFILE (or SIDE) in side-scrolling rooms.';
    const base = 'Top-down rooms pick DOWN, UP or SIDE from how it moves. Side-scrolling rooms use PROFILE (or SIDE). SIDE and PROFILE face right and flip for left.';
    if (k === 'enemy' || k === 'boss') return base + ' DEATH plays once, then it disappears.';
    return base;
  }
  // ---- Run-time pose picking ----
  bsOkSpr(i) { return i != null && i >= 0 && !!this.state.sprites[i] && this.spriteHasArt(i); }
  bsPoseDir(o, x, y, t, side) {
    // Track one moving actor: facing (1 right / -1 left), direction pose, and when it last moved.
    const mx = x - (o._bsX == null ? x : o._bsX), my = y - (o._bsY == null ? y : o._bsY);
    o._bsX = x; o._bsY = y;
    if (Math.abs(mx) > 0.01 || Math.abs(my) > 0.01) o._bsMoved = t;
    if (Math.abs(mx) > 0.01) o._bsFace = mx < 0 ? -1 : 1;
    if (side) o._bsDir = 'profile';
    else if (Math.abs(my) > Math.abs(mx) + 0.01) o._bsDir = my < 0 ? 'up' : 'down';
    else if (Math.abs(mx) > 0.01) o._bsDir = 'side';
    else if (!o._bsDir || o._bsDir === 'profile') o._bsDir = 'down';
    return o._bsDir;
  }
  bsDirIdx(P, dir) {
    // Sprite for a direction pose; PROFILE falls back to SIDE. null means "use the front view".
    if (dir === 'profile') return this.bsOkSpr(P.profile) ? P.profile : (this.bsOkSpr(P.side) ? P.side : null);
    if (dir === 'up' || dir === 'side') return this.bsOkSpr(P[dir]) ? P[dir] : null;
    return null;
  }
  bsEnemyPose(en, el, t) {
    // Enemies and bosses: hurt > attack > direction pose > front view; animate while moving.
    const P = en.poses || {}, side = this.roomModeAt(this.state.roomIndex) === 'sidescroll';
    const dir = this.bsPoseDir(en, en.px, en.py, t, side);
    const hurt = this.bsOkSpr(en.sprHurt) ? en.sprHurt : (this.bsOkSpr(P.hurt) ? P.hurt : null);
    const atk = this.bsOkSpr(en.sprAtk) ? en.sprAtk : (this.bsOkSpr(P.attack) ? P.attack : null);
    let idx = null, always = false, mirror = false;
    if (t < (en.hurtUntil || 0) && hurt != null) { idx = hurt; always = true; }
    else if (t < (en.atkUntil || 0) && atk != null) { idx = atk; always = true; }
    else {
      idx = this.bsDirIdx(P, dir);
      if (idx != null) mirror = dir === 'side' || dir === 'profile';
      else idx = this.enemyBaseSprIdx(en);
    }
    en._bsMirror = mirror && en._bsFace === -1;
    const sp = this.state.sprites[idx];
    if (!sp) return;
    const n = this.spFrames(sp).length;
    const f = (n > 1 && (always || t - (en._bsMoved || -1e9) < 140)) ? Math.floor(t * this.animSpd(sp) / 150) % n : 0;
    const key = idx + ':' + f;
    if (en._bsKey === key) return;
    en._bsKey = key;
    const u = this.spriteDataURL(idx, f), img = el.firstElementChild;
    if (u && img) img.style.backgroundImage = 'url(' + u + ')';
  }
  bsPlayDeath(en, el) {
    // Play the DEATH pose once, hold the last frame briefly, then hide. false = no death art.
    const i = (en.poses || {}).death;
    if (!this.bsOkSpr(i) || !el || !el.firstElementChild) return false;
    const img = el.firstElementChild, sp = this.state.sprites[i], n = this.spFrames(sp).length;
    const step = Math.max(40, 150 / this.animSpd(sp)), gen = this._runGen;
    el.style.filter = '';
    el.style.transform = 'translate(' + en.px + 'px,' + en.py + 'px)' + (en._bsMirror ? ' scaleX(-1)' : '');
    for (let k = 0; k < n; k++) {
      setTimeout(() => {
        if (this._runGen !== gen) return;
        const u = this.spriteDataURL(i, k);
        if (u) img.style.backgroundImage = 'url(' + u + ')';
      }, k * step);
    }
    setTimeout(() => { if (this._runGen === gen) el.style.display = 'none'; }, n * step + 600);
    return true;
  }
  bsNpcSprite(np) {
    // NPCs stand still: PROFILE (or SIDE) in side-scrolling rooms, otherwise their normal sprite.
    if (this.roomModeAt(this.state.roomIndex) !== 'sidescroll') return np.sprite;
    const bp = this.npcById(np.npcId) || {}, i = this.bsDirIdx(bp.poses || {}, 'profile');
    return i != null ? i : np.sprite;
  }
  bsPetIdx(t) {
    // Pet: direction pose from how it follows you; the pet already flips itself to face left.
    const P = this.state.petPoses || {};
    const dir = this.bsPoseDir(this.pet, this.pet.px, this.pet.py, t, this.roomModeAt(this.state.roomIndex) === 'sidescroll');
    const i = this.bsDirIdx(P, dir);
    return i != null ? i : this.state.petSprite;
  }
  bsRemapPoses(s, remapN) {
    // After a sprite is deleted: shift every enemy, NPC, boss and pet sprite reference.
    const m = v => { const n = remapN(v); return (n == null || n < 0) ? null : n; };
    const mp = p => { if (!p) return p; const o = {}; Object.keys(p).forEach(k => { const n = m(p[k]); if (n != null) o[k] = n; }); return o; };
    const out = {
      enemies: (s.enemies || []).map(en => Object.assign({}, en, { sprite: remapN(en.sprite), spriteAtk: m(en.spriteAtk), spriteHurt: m(en.spriteHurt), spriteShot: m(en.spriteShot), poses: mp(en.poses) })),
      npcs: (s.npcs || []).map(np => Object.assign({}, np, { sprite: remapN(np.sprite), poses: mp(np.poses) })),
      petPoses: mp(s.petPoses)
    };
    if (s.bosses && s.bosses.length) {
      out.bosses = s.bosses.map(b => Object.assign({}, b, { sprite: m(b.sprite), poses: mp(b.poses) }));
      out.boss = Object.assign({}, out.bosses[0]);
    } else if (s.boss) out.boss = Object.assign({}, s.boss, { sprite: m(s.boss.sprite), poses: mp(s.boss.poses) });
    return out;
  }
"""

# Inspector pose row (build 122's hero-only row), now working on the panel's actor.
SLOT_METHODS = r"""  bsPoseSlots() {
    // One toggle per pose of the panel's actor; lit when the sprite being edited is that pose.
    const a = this.bsPoseActor(), idx = this.state.spriteIndex;
    return this.BS_POSE_SLOTS[a.kind].map(k => {
      const on = this.bsPoseGet(a, k) === idx;
      return { label: k.toUpperCase(), title: this.BS_POSE_TIPS[k], onClick: () => this.bsSetPose(k),
        style: 'padding:5px 8px;border-radius:3px;font-size:9px;letter-spacing:1px;cursor:pointer;font-family:inherit;border:1px solid ' +
          (on ? '#78a9ff;background:rgba(120,169,255,0.18);color:#f7f3ff' : '#2b3150;background:#20243b;color:#8f93af') };
    });
  }
  bsSetPose(k) {
    // Toggle: the sprite being edited becomes pose k of the panel's actor, or stops being it.
    const a = this.bsPoseActor(), idx = this.state.spriteIndex;
    const name = (this.state.sprites[idx] || {}).name || 'sprite';
    const was = this.bsPoseGet(a, k) === idx;
    if (was && a.kind === 'hero' && k === 'down') { this.log('The hero always needs a DOWN sprite.', '#ff9d5c'); return; }
    this.bsPoseSet(a, k, was ? null : idx);
    this.log(was ? (a.label + ' ' + k + ' pose cleared.') : (name + ' \u2192 ' + a.label + ' ' + k + ' pose'), '#78a9ff');
  }
"""

# POSES panel beside the sprite canvas.
POSES_PANEL = """
          <div style="flex:0 1 250px;min-width:210px;padding:12px;background:#0b0e1a;border:1px solid #2b3150;box-sizing:border-box;max-height:100%;overflow:auto">
            <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px">
              <span title="Every pose of one actor. Pick the actor on the right." style="font-size:9px;color:#d85cff;letter-spacing:1px;cursor:help">POSES</span>
              {{ bsPoseActorSelect }}
            </div>
            <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px">
              <sc-for list="{{ bsPoseCards }}" as="pc" hint-placeholder-count="7">
                <div onclick="{{ pc.onClick }}" oncontextmenu="{{ pc.onClear }}" title="{{ pc.title }}" style="{{ pc.style }}">
                  {{ pc.thumb }}
                  <div style="{{ pc.labelStyle }}">{{ pc.label }}</div>
                  <div style="font-size:7px;color:#5b6079;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{{ pc.note }}</div>
                </div>
              </sc-for>
            </div>
            <div style="font-size:8px;color:#5b6079;margin-top:10px;line-height:1.5">{{ bsPoseHint }}</div>
            <div style="font-size:8px;color:#5b6079;margin-top:6px;line-height:1.5">Click an empty pose to use the sprite you're editing. Click a filled pose to edit it. Right-click clears.</div>
          </div>
"""

# Six checks added to the built-in self-test (window.bloomHudTest()).
SELF_TEST = r"""      // Pose sets (2.10.15): direction picking, facing, idle memory, side-scroll, fallback.
      {
        const o = {};
        this.bsPoseDir(o, 0, 0, 0, false);
        ok('pose: moving up picks UP', this.bsPoseDir(o, 0, -5, 16, false) === 'up', o._bsDir);
        ok('pose: moving left picks SIDE facing left', this.bsPoseDir(o, -5, -5, 32, false) === 'side' && o._bsFace === -1, [o._bsDir, o._bsFace]);
        ok('pose: standing still keeps the last direction', this.bsPoseDir(o, -5, -5, 48, false) === 'side', o._bsDir);
        ok('pose: side-scroll rooms use PROFILE', this.bsPoseDir(o, -5, -5, 64, true) === 'profile', o._bsDir);
        ok('pose: empty PROFILE falls back to SIDE', this.bsDirIdx({ side: 0 }, 'profile') === (this.bsOkSpr(0) ? 0 : null), this.bsDirIdx({ side: 0 }, 'profile'));
        ok('pose: DOWN means the front view', this.bsDirIdx({ up: 0 }, 'down') === null, this.bsDirIdx({ up: 0 }, 'down'));
      }
"""

# In-app WHAT'S NEW entry for this build (newest entries sit first in the manual).
WHATS_NEW = r"""        { title: 'WHAT\u2019S NEW \u00b7 v2.10.15', color: '#78a9ff', rows: [
          ['Poses for every actor', 'Enemies, bosses, NPCs and the pet get their own UP, SIDE and PROFILE poses. In play they face where they walk, flip for left and animate while moving.'],
          ['Death animations', 'Give an enemy or boss a DEATH pose and it plays once when defeated, then the enemy disappears.'],
          ['POSES panel', 'The Sprite tool shows every pose of one actor beside the canvas. Click an empty pose to use the sprite you\u2019re editing, click a filled one to edit it, right-click to clear.'],
          ['Hero keeps facing', 'In top-down rooms the hero now keeps facing the way it last walked instead of turning to the front.']
        ] },
"""


def replace_once(text, old, new):
    """Replace exactly one occurrence; fail loudly if the hook is missing or repeated."""
    if text.count(old) != 1:
        raise ValueError("Expected exactly one build " + OLD_BUILD + " hook for " + repr(old[:70]))
    return text.replace(old, new, 1)


def patch_app(app):
    """All build 123 changes to the app document (markup and component script)."""
    def patch(old, new):
        nonlocal app
        app = replace_once(app, old, new)

    # --- New methods, inserted before an existing one. ---
    patch("  openTitle() {", POSE_METHODS + "  openTitle() {")

    # --- Inspector pose row: replace build 122's hero-only methods with actor-aware ones. ---
    start = app.index("  bsPoseSlots() {")
    end = app.index("  genHeroPoses() {", start)
    if "bsSetPose(k)" not in app[start:end]:
        raise ValueError("Build 122 pose-row methods not found where expected.")
    app = app[:start] + SLOT_METHODS + app[end:]
    patch(">HERO POSE</div>", ">{{ bsPoseRowTitle }}</div>")
    patch("Use this sprite for one of the hero's poses. SIDE is the side view in top-down rooms; PROFILE is the side view in side-scrolling rooms. Click a lit pose again to clear it.",
          "Use this sprite for a pose of the actor chosen in the POSES panel. Click a lit pose again to clear it.")
    # Render-context values for the panel; the cards are only built while the Sprite tool is open.
    patch("      bsPoseSlots: this.bsPoseSlots(),",
          "      bsPoseSlots: this.bsPoseSlots(),\n"
          "      bsPoseRowTitle: 'POSE \\u00b7 ' + this.bsPoseActor().label.toUpperCase(),\n"
          "      bsPoseCards: this.state.activeTool === 'Sprite' ? this.bsPoseCards() : [],\n"
          "      bsPoseActorSelect: this.state.activeTool === 'Sprite' ? this.bsPoseActorSelect() : null,\n"
          "      bsPoseHint: this.bsPoseHint(),")

    # --- POSES panel: wrap the sprite card and the panel in one row in the viewport. ---
    patch('<sc-if value="{{ showSprite }}" hint-placeholder-val="{{ true }}">\n          <div style="padding:12px;background:#0b0e1a;border:1px solid #5b2a7d',
          '<sc-if value="{{ showSprite }}" hint-placeholder-val="{{ true }}">\n'
          '          <div style="display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;justify-content:center;max-width:100%;max-height:100%;min-width:0">\n'
          '          <div style="padding:12px;background:#0b0e1a;border:1px solid #5b2a7d')
    patch('          </div>\n        </sc-if>\n        <sc-if value="{{ showTiles }}"',
          '          </div>\n' + POSES_PANEL + '          </div>\n        </sc-if>\n        <sc-if value="{{ showTiles }}"')

    # --- Enemies and bosses: pose picking replaces the old MOVE/ATTACK/DAMAGED swap. ---
    patch("    if (el && this.enemyBaseSprIdx(en) >= 0 && (en.sprAtk != null || en.sprHurt != null)) {\n"
          "      const want = t < (en.hurtUntil || 0) ? 'hurt' : (t < (en.atkUntil || 0) ? 'atk' : 'move');\n"
          "      if (en._sprState !== want) {\n"
          "        en._sprState = want;\n"
          "        const u = this.enemySprURL(en, want), img = el.firstElementChild;\n"
          "        if (u && img) img.style.backgroundImage = 'url(' + u + ')';\n"
          "      }\n"
          "    }\n",
          "    if (el && this.enemyBaseSprIdx(en) >= 0) this.bsEnemyPose(en, el, t);\n")
    # Flip to face left while a SIDE or PROFILE pose shows.
    patch("if (el) el.style.transform = 'translate(' + en.px + 'px,' + en.py + 'px)';",
          "if (el) el.style.transform = 'translate(' + en.px + 'px,' + en.py + 'px)' + (en._bsMirror ? ' scaleX(-1)' : '');")
    # Spawned enemies (three spawn paths) and bosses carry their blueprint's poses.
    if app.count("sprShot: bp.spriteShot") != 3:
        raise ValueError("Expected three enemy spawn hooks.")
    app = app.replace("sprShot: bp.spriteShot", "sprShot: bp.spriteShot, poses: bp.poses || null")
    patch("sprite: (b.sprite == null ? null : b.sprite),", "sprite: (b.sprite == null ? null : b.sprite), poses: b.poses || null,")
    # An enemy or boss with poses but no DOWN sprite draws its first pose instead of the default shape.
    patch("const pick = [en.sprite, en.sprAtk, en.sprHurt].filter(v => v != null && v >= 0);",
          "const pick = [en.sprite, en.sprAtk, en.sprHurt].concat(en.poses ? [en.poses.side, en.poses.profile, en.poses.up] : []).filter(v => v != null && v >= 0);")
    patch("en.boss ? this.actorSpriteGlyph(en.sprite, 32", "en.boss ? this.actorSpriteGlyph(this.enemyBaseSprIdx(en), 32")
    # Death: play the DEATH pose first when there is one.
    patch("if (el) el.style.display = 'none';\n      if (en.boss) {",
          "if (el && !this.bsPlayDeath(en, el)) el.style.display = 'none';\n      if (en.boss) {")

    # --- NPCs and pet. ---
    patch("np.sprite, 30, this.npcBody(30, np.color)", "this.bsNpcSprite(np), 30, this.npcBody(30, np.color)")
    patch("        const spP = this.state.sprites[this.state.petSprite];",
          "        const pIdxP = this.bsPetIdx(t);\n        const spP = this.state.sprites[pIdxP];")
    patch("if (fP !== this._animQF) { this._animQF = fP; const uP = this.spriteDataURL(this.state.petSprite, fP);",
          "if (fP !== this._animQF || pIdxP !== this._animQI) { this._animQF = fP; this._animQI = pIdxP; const uP = this.spriteDataURL(pIdxP, fP);")

    # --- Hero: in top-down rooms keep the last walking direction when standing still. ---
    patch("const idxA = (pose && hpz[pose] != null && this.state.sprites[hpz[pose]]) ? hpz[pose] : this.state.playerSprite;",
          "if (!sideMode && !morphed && !flash) {\n"
          "          if (Math.abs(ddx) > 0.01 || Math.abs(ddy) > 0.01) this._bsTopPose = pose || 'down';\n"
          "          else if (!pose && this._bsTopPose && this._bsTopPose !== 'down') pose = this._bsTopPose;\n"
          "        }\n"
          "        const idxA = (pose && hpz[pose] != null && this.state.sprites[hpz[pose]]) ? hpz[pose] : this.state.playerSprite;")

    # --- Saving: pet poses live at the top level like heroPoses. ---
    patch("'heroPoses',", "'heroPoses','petPoses',")
    patch("heroPoses: this.state.heroPoses || null,", "heroPoses: this.state.heroPoses || null,\n      petPoses: this.state.petPoses || null,")
    patch("if (d.heroPoses && typeof d.heroPoses === 'object') next.heroPoses = d.heroPoses;",
          "if (d.heroPoses && typeof d.heroPoses === 'object') next.heroPoses = d.heroPoses;\n"
          "            if (d.petPoses && typeof d.petPoses === 'object') next.petPoses = d.petPoses;")

    # --- Deleting a sprite shifts every pose and the enemy/boss art that wasn't shifted before. ---
    patch(".filter(([k, v]) => v != null)) : s.heroPoses };",
          ".filter(([k, v]) => v != null)) : s.heroPoses, ...this.bsRemapPoses(s, remapN) };")

    # --- Self-test checks, just before the summary line. ---
    patch("      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';",
          SELF_TEST + "      const tail = skipped ? ' \u00b7 ' + skipped + ' skipped' : '';")

    # --- Version inside the app, and the WHAT'S NEW entry. ---
    patch('<meta name="bloomstudio-engine" content="' + OLD_ENGINE + '">',
          '<meta name="bloomstudio-engine" content="' + NEW_ENGINE + '">')
    patch('window.ENGINE = window.ENGINE || "' + OLD_ENGINE + '";',
          'window.ENGINE = window.ENGINE || "' + NEW_ENGINE + '";')
    patch("window.ENGINE) || '" + OLD_ENGINE + "';", "window.ENGINE) || '" + NEW_ENGINE + "';")
    patch(r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.14'",
          WHATS_NEW + r"        { title: 'WHAT\u2019S NEW \u00b7 v2.10.14'")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("engine", type=Path, help="BloomStudio build 122 bundle (spiralside bloomstudio/index.html)")
    parser.add_argument("--output", type=Path, required=True, help="Where to write the build 123 bundle")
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
